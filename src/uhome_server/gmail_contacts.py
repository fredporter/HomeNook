"""Gmail conversation -> contact mapping + centralised contact records.

Extension of gmail_reclaim.py (Fred, 2026-12-24): reclaim is not just
bytes. Old conversations are mapped to contacts, summarised into
nuggets, and contact records centralised by topic/binder/all — then,
and only then, a thread becomes reclaim-eligible.

Pipeline (each stage dry-run until Fred taps the tranche):
1. map      threads -> participants/org/domain/labels/binder-topic,
            first/last, counts, bytes. Metadata first; bodies are
            never needed for mapping.
2. summarise per contact/topic via Apple Intelligence on the iMac
            SnackMachine bridge (POST /op/summarise, tailnet Serve 8490,
            bearer from Secret Store namespace
            snackbar/snackbar/bridge/token, injected as
            SNACKBAR_BRIDGE_TOKEN by the caller). Fail-closed: no
            bridge, no summary, no cloud fallback. Nuggets are
            markdown frontmatter v2, personal:true, thread ids
            referenced — bodies never copied wholesale.
3. centralise Google Contacts-first (fredporterpr@gmail.com,
            dedupe by email, create/update only, never delete), then
            pull into Vault (Dell ~/Vaults/User canonical): one record
            per contact, views per binder CONTACTS.md, per topic, and
            one Fred-only all-contacts index. Sync, never duplicate:
            views are rendered from the single record set; binder
            audiences never merge in binder views.
4. reclaim  a thread is eligible only when summarised + contact
            centralised + attachments archived hash-verified.
            Trash recoverable, per-tranche Fred tap, show/legal
            exclusions from gmail_reclaim still apply.

This module is plan/render only: no Google Contacts writes, no Gmail
modify/trash/delete code path. Executors are separate, tapped steps.
"""
from __future__ import annotations
import argparse, collections, datetime, email.utils, hashlib, json
import os, pathlib, re, sys, urllib.request

from .gmail_reclaim import EXCLUDE_LABELS_DEFAULT, exclusion

BINDERS = ("fst", "baby-shark-live", "barrel-well", "agdm-trust",
           "agent-digital-blog", "aussie-rock-musical")
LABEL_BINDER = {
    "FST": "fst", "BABYSHARK": "baby-shark-live",
    "BARRELWELL": "barrel-well", "BARREL-WELL": "barrel-well",
    "ECHO": "barrel-well", "AGDM": "agdm-trust",
    "BLOG": "agent-digital-blog", "MUSICAL": "aussie-rock-musical",
}
# Conservative subject/domain hints, used only when no label decides.
TOPIC_HINTS = [
    ("baby-shark-live", ("baby shark", "babyshark")),
    ("fst", ("grindr", "fitzroy", "dolly", "abba cirque")),
    ("barrel-well", ("barrel well", "echo nation", "ajana")),
    ("agdm-trust", ("agdm",)),
    ("aussie-rock-musical", ("aussie rock",)),
    ("agent-digital-blog", ("agent digital blog",)),
]
OWN_ADDRESSES_DEFAULT = ("fredporterpr@gmail.com",)
BRIDGE_URL_DEFAULT = "https://agentdigital.tailc7bdeb.ts.net:8490"


def _headers(msg: dict) -> dict:
    payload = msg.get("payload") or {}
    return {h.get("name", "").lower(): h.get("value", "")
            for h in payload.get("headers") or []}


def _people(value: str) -> list[dict]:
    return [{"name": name.strip(), "email": addr.lower()}
            for name, addr in email.utils.getaddresses([value or ""])
            if addr]


def normalise_meta(messages: list[dict], label_names: dict | None = None,
                   own_addresses=OWN_ADDRESSES_DEFAULT) -> list[dict]:
    """Metadata export -> records with participants/subject. No bodies."""
    label_names = label_names or {}
    own = {a.lower() for a in own_addresses}
    out = []
    for m in messages:
        h = _headers(m)
        labels = [label_names.get(l, l) for l in m.get("labelIds") or []]
        ts = m.get("internalDate")
        date = (datetime.datetime.fromtimestamp(
            int(ts) / 1000, datetime.timezone.utc).date().isoformat()
            if ts else (m.get("date") or None))
        frm = _people(h.get("from", "")) or (
            [{"name": "", "email": (m.get("from") or "").lower()}]
            if m.get("from") else [])
        people = frm + _people(h.get("to", "")) + _people(h.get("cc", ""))
        seen, participants = set(), []
        for p in people:
            if p["email"] and p["email"] not in seen:
                seen.add(p["email"]); participants.append(p)
        out.append({
            "id": m.get("id"), "threadId": m.get("threadId") or m.get("id"),
            "size": int(m.get("sizeEstimate") or m.get("size") or 0),
            "labels": labels or list(m.get("labels") or []),
            "date": date, "subject": h.get("subject") or m.get("subject") or "",
            "participants": participants,
            "external": [p for p in participants if p["email"] not in own],
            "self_sent": "SENT" in labels,
        })
    return out


def classify(msg: dict) -> str:
    """Binder/topic for a message: label first, hint second, general."""
    for label in msg["labels"]:
        if label.upper() in LABEL_BINDER:
            return LABEL_BINDER[label.upper()]
    subject = msg["subject"].lower()
    for binder, hints in TOPIC_HINTS:
        if any(h in subject for h in hints):
            return binder
    return "general"


def map_threads(messages: list[dict]) -> list[dict]:
    threads: dict[str, dict] = {}
    for m in messages:
        t = threads.setdefault(m["threadId"], {
            "threadId": m["threadId"], "messages": 0, "bytes": 0,
            "first": None, "last": None, "subjects": [],
            "labels": set(), "binders": collections.Counter(),
            "participants": {}})
        t["messages"] += 1; t["bytes"] += m["size"]
        t["labels"].update(m["labels"])
        t["binders"][classify(m)] += 1
        if m["subject"] and m["subject"] not in t["subjects"]:
            t["subjects"].append(m["subject"])
        for d in (m["date"],):
            if d:
                t["first"] = min(t["first"] or d, d)
                t["last"] = max(t["last"] or d, d)
        for p in m["external"]:
            cur = t["participants"].setdefault(
                p["email"], {"email": p["email"], "name": p["name"],
                             "domain": p["email"].split("@")[-1]})
            if p["name"] and not cur["name"]:
                cur["name"] = p["name"]
    out = []
    for t in threads.values():
        binder = t["binders"].most_common(1)[0][0]
        out.append({**t, "labels": sorted(t["labels"]),
                    "binders": dict(t["binders"]), "binder": binder,
                    "participants": sorted(t["participants"].values(),
                                           key=lambda p: p["email"]),
                    "excluded": exclusion({"labels": sorted(t["labels"])})})
    out.sort(key=lambda t: (t["last"] or "", t["threadId"] or ""))
    return out


def contact_records(threads: list[dict]) -> list[dict]:
    """One record per contact email, aggregated across threads."""
    recs: dict[str, dict] = {}
    for t in threads:
        for p in t["participants"]:
            r = recs.setdefault(p["email"], {
                "email": p["email"], "name": p["name"],
                "domain": p["domain"], "org": p["domain"],
                "binders": collections.Counter(), "topics": set(),
                "threads": [], "messages": 0, "bytes": 0,
                "first": None, "last": None, "labels": set()})
            if p["name"] and not r["name"]:
                r["name"] = p["name"]
            r["binders"][t["binder"]] += 1
            r["topics"].add(t["binder"])
            r["threads"].append(t["threadId"])
            r["messages"] += t["messages"]; r["bytes"] += t["bytes"]
            r["labels"].update(t["labels"])
            for d in (t["first"], t["last"]):
                if d:
                    r["first"] = min(r["first"] or d, d)
                    r["last"] = max(r["last"] or d, d)
    out = []
    for r in recs.values():
        uid = "contact-" + hashlib.sha256(
            r["email"].encode()).hexdigest()[:12]
        out.append({**r, "uid": uid, "binders": dict(r["binders"]),
                    "topics": sorted(r["topics"]),
                    "labels": sorted(r["labels"]),
                    "threads": sorted(set(r["threads"]))})
    out.sort(key=lambda r: (r["name"].lower() or r["email"], r["email"]))
    return out


def google_contacts_diff(records: list[dict],
                         existing: list[dict]) -> list[dict]:
    """Create/update/noop plan vs Google Contacts export. Never delete.

    existing: People API connections (names/emailAddresses/organizations).
    """
    by_email = {}
    for c in existing:
        for e in c.get("emailAddresses") or []:
            if e.get("value"):
                by_email[e["value"].lower()] = c
    plan = []
    for r in records:
        cur = by_email.get(r["email"])
        if cur is None:
            plan.append({"email": r["email"], "action": "create",
                         "name": r["name"], "org": r["org"],
                         "topics": r["topics"]})
            continue
        names = [n.get("displayName", "") for n in cur.get("names") or []]
        orgs = [o.get("name", "") for o in cur.get("organizations") or []]
        updates = {}
        if r["name"] and r["name"] not in names:
            updates["name"] = r["name"]
        if r["org"] and r["org"] not in orgs:
            updates["org"] = r["org"]
        plan.append({"email": r["email"],
                     "action": "update" if updates else "noop",
                     "resourceName": cur.get("resourceName"),
                     "updates": updates, "topics": r["topics"]})
    return plan


def _frontmatter(title: str, binder: str, kind: str, uid: str) -> str:
    today = datetime.date.today().isoformat()
    return ("---\n"
            "personal: true\n"
            f'title: "{title}"\n'
            f"binder: {binder}\n"
            "vault: vault\n"
            f"kind: {kind}\n"
            "status: active\n"
            "access: private\n"
            "owner: fred\n"
            f"updated: {today}\n"
            f"uid: {uid}\n"
            f"tags: [binder/{binder}, kind/{kind}, status/active, "
            "access/private]\n"
            "publish:\n  state: private\n  edition: null\n"
            "---\n\n")


def render_views(records: list[dict]) -> dict[str, str]:
    """Vault views from the single record set. Render only, no writes.

    Keys are paths relative to Dell ~/Vaults/User. Binder views list
    only that binder's contacts (audiences never merged); the
    all-contacts index is Fred-only personal:true.
    """
    def line(r):
        name = r["name"] or r["email"]
        return (f"| {name} | `{r['email']}` | {r['org']} | "
                f"{', '.join(r['topics'])} | {r['messages']} | "
                f"{r['first'] or ''} | {r['last'] or ''} |")
    header = ("| Contact | Email | Org/domain | Topics | Msgs | First "
              "| Last |\n| --- | --- | --- | --- | --- | --- | --- |\n")
    views = {}
    views["shared/contacts/ALL-CONTACTS.md"] = (
        _frontmatter("All contacts (Fred only)", "shared", "contact",
                     "contacts-all")
        + "# All contacts — centralised index\n\n"
        + "One record per contact, rendered views per binder/topic. "
        + "Google Contacts-first; this index is Fred-only.\n\n"
        + header + "\n".join(line(r) for r in records) + "\n")
    for binder in BINDERS + ("general",):
        rows = [r for r in records if binder in r["topics"]]
        if not rows:
            continue
        path = (f"binders/{binder}/CONTACTS-centralised.md"
                if binder in BINDERS else "shared/contacts/general.md")
        views[path] = (
            _frontmatter(f"{binder} contacts (centralised)", binder,
                         "contact", f"contacts-{binder}")
            + f"# {binder} contacts\n\n"
            + "Rendered from the central record set; audience kept "
            + "separate. Do not hand-merge with other binders.\n\n"
            + header + "\n".join(line(r) for r in rows) + "\n")
    return views


def summary_nugget(record: dict, threads: list[dict],
                   summary: str | None) -> str:
    """Per-contact/topic summary nugget. Thread ids referenced only."""
    mine = [t for t in threads if t["threadId"] in record["threads"]]
    binder = record["topics"][0] if record["topics"] else "general"
    body = summary or ("_Summary pending: Apple Intelligence bridge "
                       "unavailable at pilot time (fail-closed, no "
                       "cloud fallback)._")
    refs = "\n".join(
        f"- thread `{t['threadId']}` · {t['first']}–{t['last']} · "
        f"{t['messages']} msgs · {t['binder']} · "
        f"{'; '.join(t['subjects'][:2])}" for t in mine)
    return (_frontmatter(f"{record['name'] or record['email']} — "
                         "conversation summary", binder, "summary",
                         record["uid"] + "-summary")
            + f"# {record['name'] or record['email']}\n\n"
            + f"`{record['email']}` · {record['org']} · topics: "
            + f"{', '.join(record['topics'])}\n\n## Summary\n\n{body}\n\n"
            + f"## Threads referenced\n\n{refs}\n")


def bridge_summarise(text: str, url: str = BRIDGE_URL_DEFAULT,
                     token: str | None = None, timeout: int = 60) -> str:
    """Apple Intelligence via iMac SnackMachine bridge. Fail-closed."""
    token = token if token is not None else os.environ.get(
        "SNACKBAR_BRIDGE_TOKEN", "")
    if not token:
        raise RuntimeError("bridge token absent (SNACKBAR_BRIDGE_TOKEN "
                           "injected from Secret Store); fail-closed")
    req = urllib.request.Request(
        url.rstrip("/") + "/op/summarise",
        data=json.dumps({"text": text}).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read())
    if not payload.get("result"):
        raise RuntimeError(f"bridge summarise failed: {payload}")
    return payload["result"]


def reclaim_eligible(thread: dict, summarised: set, centralised: set,
                     attachments_archived: set) -> dict:
    """Thread reclaim gate: all three proofs + no exclusion."""
    missing = []
    if thread["threadId"] not in summarised:
        missing.append("summary")
    emails = {p["email"] for p in thread["participants"]}
    if not emails <= centralised:
        missing.append("contact-centralised")
    if thread["threadId"] not in attachments_archived:
        missing.append("attachments-archived-hash-verified")
    if thread.get("excluded"):
        missing.append(f"excluded: {thread['excluded']}")
    return {"threadId": thread["threadId"], "eligible": not missing,
            "missing": missing, "bytes": thread["bytes"],
            "binder": thread["binder"],
            "action": ("trash recoverable (30-day) + receipt, "
                       "per-tranche Fred tap" if not missing
                       else "hold")}


def pilot_report(messages, existing_contacts=(), summarise=None) -> dict:
    threads = map_threads(messages)
    records = contact_records(threads)
    diff = google_contacts_diff(records, list(existing_contacts))
    summaries, summarised = {}, set()
    for r in records:
        text = None
        if summarise is not None:
            subjects = "; ".join(
                s for t in threads if t["threadId"] in r["threads"]
                for s in t["subjects"])
            try:
                text = summarise(
                    f"Summarise old email conversations with "
                    f"{r['name'] or r['email']} ({r['org']}), topics "
                    f"{', '.join(r['topics'])}. Subjects: {subjects}")
                summarised.update(r["threads"])
            except Exception as e:  # fail-closed, stated honestly
                text = None
                summaries[r["email"]] = f"pending: {type(e).__name__}"
        if text:
            summaries[r["email"]] = text
    return {
        "kind": "gmail-contact-mapping-pilot",
        "stamp": datetime.datetime.now(
            datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "dry_run": True, "metadata_only": True,
        "google_contacts_writes": 0, "trash_actions": 0,
        "threads": len(threads), "messages": len(messages),
        "contacts": len(records),
        "by_binder": dict(collections.Counter(
            t["binder"] for t in threads)),
        "thread_map": threads,
        "contact_records": records,
        "google_contacts_diff": diff,
        "diff_counts": dict(collections.Counter(
            d["action"] for d in diff)),
        "summaries": summaries,
        "views": sorted(render_views(records)),
        "reclaim_gate": [reclaim_eligible(t, summarised, set(), set())
                         for t in threads],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--from-json", required=True)
    ap.add_argument("--labels-json")
    ap.add_argument("--contacts-json",
                    help="People API connections export (read-only diff)")
    ap.add_argument("--own-address", action="append",
                    default=list(OWN_ADDRESSES_DEFAULT))
    ap.add_argument("--summarise", action="store_true",
                    help="call iMac Apple Intelligence bridge "
                         "(fail-closed without token)")
    ap.add_argument("--out-dir",
                    help="write dry-run plan + rendered views here")
    a = ap.parse_args(argv)
    data = json.loads(pathlib.Path(a.from_json).read_text())
    raw = data.get("messages", data) if isinstance(data, dict) else data
    label_names = {}
    if a.labels_json:
        labels = json.loads(pathlib.Path(a.labels_json).read_text())
        label_names = {l["id"]: l["name"]
                       for l in labels.get("labels", labels)}
    existing = []
    if a.contacts_json:
        cdata = json.loads(pathlib.Path(a.contacts_json).read_text())
        existing = cdata.get("connections", cdata)
    messages = normalise_meta(raw, label_names, a.own_address)
    rep = pilot_report(messages, existing,
                       bridge_summarise if a.summarise else None)
    if a.out_dir:
        out = pathlib.Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
        (out / "pilot-plan.json").write_text(json.dumps(rep, indent=2))
        records = rep["contact_records"]
        for rel, content in render_views(records).items():
            p = out / rel; p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content)
        for r in records:
            p = out / "shared/contacts/summaries" / f"{r['uid']}.md"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(summary_nugget(
                r, rep["thread_map"], rep["summaries"].get(r["email"])
                if not str(rep["summaries"].get(r["email"], "")
                           ).startswith("pending") else None))
    print(json.dumps({k: rep[k] for k in (
        "kind", "dry_run", "threads", "messages", "contacts",
        "by_binder", "diff_counts", "views")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
