"""Gmail reclaim scanner — Linux lane, metadata-only scan + plan.

Mirrors drive_dedupe.py: scan / plan only, dry-run always, per-tranche
Fred tap before anything moves, trash recoverable, never permanent
delete. This module has NO trash/delete/modify code path by design.

Metadata only: message id/thread, sizeEstimate, labelIds, internalDate,
From/To headers, and attachment part metadata (filename, mimeType,
size, hash when an export provides one). Snippets and bodies are
dropped in normalise() and never read, stored or reported.

Input: Gmail API messages.get format=metadata export JSON (list, or
{"messages": [...]}), optionally with a labels.list export to resolve
label ids to names. Attachment part metadata appears when the export
carries payload parts (e.g. Thunderbird/mbox-derived); plain metadata
exports have none, and large-message tranches fall back to
sizeEstimate, stated honestly in the report.

Tranches (docs/GOOGLE-MAIL-RECLAIM.md):
1. large_attachments  >=5MB, archive attachments to Dell dedupe store
                      hash-verified, then trash message (30-day window)
2. self_sent_duplicates  same attachment (name+size, hash when present)
                      in 2+ messages incl. a self-sent copy; keep earliest
3. category_sweep     Social/Promotions/Updates/Forums older than 1y
4. trash_spam         already in Trash/Spam; emptying is Fred-tap only

Exclusions: show/legal labels (FST, BABYSHARK, PARTNER, TASKED,
MEDIAPR, MARKETING) and starred mail never enter automatic tranches.
Binder audiences are tagged per message and reported separately,
never merged into one tranche pick.
"""
from __future__ import annotations
import argparse, collections, datetime, email.utils, json, pathlib, re, sys

MIN_BYTES_DEFAULT = 5_000_000  # 5MB large-attachment floor
CATEGORY_LABELS = {"CATEGORY_SOCIAL", "CATEGORY_PROMOTIONS",
                   "CATEGORY_UPDATES", "CATEGORY_FORUMS"}
EXCLUDE_LABELS_DEFAULT = {"FST", "BABYSHARK", "PARTNER", "TASKED",
                          "MEDIAPR", "MARKETING"}
AUDIENCE_LABELS = {"FST": "fst", "BABYSHARK": "baby-shark-live"}
OWN_ADDRESSES_DEFAULT = ("hello@agentdigital.com.au",)


def _headers(msg: dict) -> dict:
    payload = msg.get("payload") or {}
    return {h.get("name", "").lower(): h.get("value", "")
            for h in payload.get("headers") or []}


def _attachments(payload: dict) -> list[dict]:
    """Attachment part metadata only; body.data is never touched."""
    out = []
    for part in (payload or {}).get("parts") or []:
        body = part.get("body") or {}
        if part.get("filename"):
            out.append({
                "filename": part["filename"],
                "mimeType": part.get("mimeType"),
                "size": int(body.get("size") or part.get("size") or 0),
                "hash": part.get("hash") or part.get("md5") or part.get("sha256"),
            })
        out.extend(_attachments(part))
    return out


def _address(value: str) -> str:
    return (email.utils.parseaddr(value or "")[1] or "").lower()


def normalise(messages: list[dict], label_names: dict | None = None,
              own_addresses=OWN_ADDRESSES_DEFAULT) -> list[dict]:
    """API metadata export -> common records. Snippet/body dropped."""
    label_names = label_names or {}
    own = {a.lower() for a in own_addresses}
    out = []
    for m in messages:
        if "sizeEstimate" not in m and "labelIds" not in m and "payload" not in m:
            # Already-flat export record (Thunderbird/mbox-derived).
            labels = list(m.get("labels") or [])
            frm = _address(m.get("from") or "")
            out.append({
                "id": m.get("id"), "threadId": m.get("threadId"),
                "size": int(m.get("size") or 0), "labels": labels,
                "date": m.get("date"), "from": frm,
                "self_sent": bool(m.get("self_sent")) or frm in own,
                "attachments": m.get("attachments") or [],
            })
            continue
        headers = _headers(m)
        frm = _address(headers.get("from", ""))
        labels = [label_names.get(l, l) for l in m.get("labelIds") or []]
        ts = m.get("internalDate")
        date = (datetime.datetime.fromtimestamp(int(ts) / 1000, datetime.timezone.utc)
                .date().isoformat()) if ts else None
        out.append({
            "id": m.get("id"), "threadId": m.get("threadId"),
            "size": int(m.get("sizeEstimate") or 0), "labels": labels,
            "date": date, "from": frm,
            "self_sent": "SENT" in labels or frm in own,
            "attachments": _attachments(m.get("payload") or {}),
        })
    return out


def exclusion(msg: dict, exclude_labels=EXCLUDE_LABELS_DEFAULT) -> str | None:
    hit = sorted(set(msg["labels"]) & set(exclude_labels))
    if hit:
        return f"show/legal label {hit[0]}"
    if "STARRED" in msg["labels"]:
        return "starred"
    return None


def audience(msg: dict) -> str:
    for label, name in AUDIENCE_LABELS.items():
        if label in msg["labels"]:
            return name
    return "other"


def _age_days(msg: dict, today: datetime.date) -> int | None:
    if not msg.get("date"):
        return None
    return (today - datetime.date.fromisoformat(msg["date"][:10])).days


def tranche_large(messages, min_bytes=MIN_BYTES_DEFAULT, **kw):
    picked = [m for m in messages
              if m["size"] >= min_bytes and not exclusion(m, **kw)
              and "TRASH" not in m["labels"] and "SPAM" not in m["labels"]]
    picked.sort(key=lambda m: -m["size"])
    return picked


def tranche_self_sent_duplicates(messages, **kw):
    """Attachment groups spanning 2+ messages incl. a self-sent copy.

    Key is hash when an export provides one, else filename+size
    (labelled as such; hash-verify at archive time before any trash).
    Canonical = earliest message; redundant = the rest.
    """
    groups: dict[tuple, list] = collections.defaultdict(list)
    for m in messages:
        if exclusion(m, **kw):
            continue
        for a in m["attachments"]:
            key = (a["hash"],) if a.get("hash") else (a["filename"].lower(), a["size"])
            groups[key].append((m, a))
    result = []
    for key, copies in groups.items():
        msgs = {id(m): m for m, _ in copies}
        if len(msgs) < 2 or not any(m["self_sent"] for m in msgs.values()):
            continue
        ordered = sorted(msgs.values(), key=lambda m: (m.get("date") or "", m["id"] or ""))
        att_size = copies[0][1]["size"]
        result.append({
            "key": str(key), "filename": copies[0][1]["filename"],
            "attachment_size": att_size, "copies": len(ordered),
            "canonical_id": ordered[0]["id"],
            "redundant_ids": [m["id"] for m in ordered[1:]],
            "reclaimable_bytes": att_size * (len(ordered) - 1),
            "key_is_hash": bool(copies[0][1].get("hash")),
        })
    result.sort(key=lambda g: -g["reclaimable_bytes"])
    return result


def tranche_category(messages, older_days=365, today=None, **kw):
    today = today or datetime.date.today()
    picked = [m for m in messages
              if set(m["labels"]) & CATEGORY_LABELS and not exclusion(m, **kw)
              and "IMPORTANT" not in m["labels"]
              and (_age_days(m, today) or 0) > older_days]
    picked.sort(key=lambda m: -m["size"])
    return picked


def tranche_trash_spam(messages):
    return [m for m in messages if {"TRASH", "SPAM"} & set(m["labels"])]


def plan_tranche(picked: list[dict], max_bytes: int = 2_000_000_000) -> dict:
    """Largest-first pick under a byte cap, single audience only.

    Binder audiences never merge: if the pick would span audiences,
    only the largest audience's messages are planned and the rest are
    reported as held for their own tranche. Plan only.
    """
    by_audience: dict[str, list] = collections.defaultdict(list)
    for m in picked:
        by_audience[audience(m)].append(m)
    name, msgs = max(by_audience.items(),
                     key=lambda kv: sum(m["size"] for m in kv[1]),
                     default=("other", []))
    chosen, total = [], 0
    for m in msgs:
        if total + m["size"] > max_bytes and chosen:
            continue
        chosen.append(m)
        total += m["size"]
    return {"audience": name, "messages": len(chosen),
            "reclaimable_bytes": total, "dry_run": True,
            "delete_policy": "never-permanent",
            "held_other_audiences": {k: len(v) for k, v in by_audience.items() if k != name},
            "message_ids": [m["id"] for m in chosen]}


def report(messages: list[dict], min_bytes=MIN_BYTES_DEFAULT,
           older_days=365, today=None) -> dict:
    today = today or datetime.date.today()
    large = tranche_large(messages, min_bytes)
    dupes = tranche_self_sent_duplicates(messages)
    category = tranche_category(messages, older_days, today)
    trash = tranche_trash_spam(messages)
    excluded = [m for m in messages if exclusion(m)]
    senders = collections.Counter(m["from"].split("@")[-1] for m in large if m["from"])
    def summ(msgs):
        return {"messages": len(msgs), "bytes": sum(m["size"] for m in msgs),
                "by_audience": dict(collections.Counter(audience(m) for m in msgs))}
    return {
        "kind": "gmail-reclaim-scan",
        "stamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "messages_scanned": len(messages),
        "scanned_bytes": sum(m["size"] for m in messages),
        "metadata_only": True, "dry_run": True,
        "delete_policy": "never-permanent",
        "attachment_metadata_present": any(m["attachments"] for m in messages),
        "excluded": summ(excluded),
        "tranches": {
            "large_attachments": {**summ(large),
                "action": "archive attachments to Dell dedupe store hash-verified, then trash message (30-day recoverable) + receipt",
                "top_sender_domains": senders.most_common(10),
                "plan": plan_tranche(large)},
            "self_sent_duplicates": {
                "groups": len(dupes),
                "reclaimable_bytes": sum(g["reclaimable_bytes"] for g in dupes),
                "action": "keep earliest copy, trash redundant messages after hash-verify + receipt",
                "top_groups": dupes[:20]},
            "category_sweep": {**summ(category),
                "action": "trash category mail older than threshold + receipt",
                "plan": plan_tranche(category)},
            "trash_spam": {**summ(trash),
                "action": "emptying is permanent: Fred tap only, never automated"},
        },
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--from-json", required=True,
                    help="Gmail metadata export JSON (list or {messages:[...]})")
    ap.add_argument("--labels-json", help="labels.list export to resolve label names")
    ap.add_argument("--own-address", action="append", default=list(OWN_ADDRESSES_DEFAULT))
    ap.add_argument("--min-mb", type=float, default=5)
    ap.add_argument("--older-days", type=int, default=365)
    ap.add_argument("--receipts",
                    default=str(pathlib.Path.home() / "Vaults/User/shared/receipts"))
    a = ap.parse_args(argv)
    data = json.loads(pathlib.Path(a.from_json).read_text())
    raw = data.get("messages", data) if isinstance(data, dict) else data
    label_names = {}
    if a.labels_json:
        labels = json.loads(pathlib.Path(a.labels_json).read_text())
        label_names = {l["id"]: l["name"] for l in labels.get("labels", labels)}
    messages = normalise(raw, label_names, a.own_address)
    rep = report(messages, int(a.min_mb * 1_000_000), a.older_days)
    receipts = pathlib.Path(a.receipts)
    receipts.mkdir(parents=True, exist_ok=True)
    (receipts / f"{rep['stamp']}-gmail-reclaim-scan.json").write_text(
        json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
