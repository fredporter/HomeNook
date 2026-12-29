"""Notifications/alerts -> daily log feed. Linux lane, dry-run pilot.

Fred, 2026-12-24: notifications and alerts cleaned and summarised in
daily log feeds. Ingest Gmail Notifications label + Promotions /
Social / Updates / Forums categories (WordPress/Smart Plugin,
FeedbackLink, Flicket/Promotix, billing/security alerts ride those
labels), dedupe by sender + subject pattern, classify severity
(urgent/action/info/noise) and binder/topic, render ONE markdown
daily-log entry per day (personal: true, fail-closed) plus a
FeedMaster feed record (feedmachine/notifications_feed.py).

Summary: Apple Intelligence bridge first (iMac SnackMachine bridge,
POST /op/summarise, token from Linux age secret store), fail-closed:
bridge unreachable/unauthorised -> deterministic extractive summary,
stated honestly in the entry; never a cloud fallback.

Clean: a notification summarised into the daily log becomes
clean-eligible (archive/trash PLAN per tranche, Fred tap,
recoverable). Never clean urgent or unread-action items. This
module has NO archive/trash/modify code path by design (mirrors
gmail_reclaim.py, whose exclusions/audiences it reuses).

Work-notification hold (until Jan 2027): log silently, no chat
reports; the daily entry is the record.
"""
from __future__ import annotations
import argparse, collections, datetime, email.utils, hashlib, json
import pathlib, re, sys, urllib.request, urllib.error

try:  # package import (tests) and plain-module import (CLI) both work
    from .gmail_reclaim import audience, exclusion
except ImportError:  # pragma: no cover
    from gmail_reclaim import audience, exclusion

NOTIFICATION_LABELS = {"Notifications", "CATEGORY_PROMOTIONS",
                       "CATEGORY_SOCIAL", "CATEGORY_UPDATES",
                       "CATEGORY_FORUMS"}
SEVERITIES = ("urgent", "action", "info", "noise")
BRIDGE_BASE_DEFAULT = "https://freddy-imac.tailc7bdeb.ts.net:8490"
DAILY_LOG_DIR_DEFAULT = "~/Vaults/User/shared/daily-log"

# Source patterns: (source, sender/subject regex)
SOURCE_PATTERNS = [
    ("wordpress", r"wordpress|smart plugin|wpmu|plugin.*(update|vulnerab)"),
    ("feedbacklink", r"feedbacklink"),
    ("flicket", r"flicket"),
    ("promotix", r"promotix"),
    ("billing", r"invoice|payment (failed|declined|due)|billing|receipt|"
                r"subscription|renewal|overdue|balance"),
    ("security", r"security alert|sign[- ]in|password|verification code|"
                 r"suspicious|2-step|two-factor|new device"),
]
URGENT_RE = re.compile(
    r"security alert|suspicious|password (reset|changed)|payment "
    r"(failed|declined)|overdue|urgent|action required|verify your|"
    r"account (suspended|locked)|fatal error|site (down|unreachable)|"
    r"vulnerab", re.I)
ACTION_RE = re.compile(
    r"invoice|payment due|renew|expires|expiring|update available|"
    r"please (review|confirm|update)|reminder|guest list|daily update|"
    r"box office|sales report", re.I)
NOISE_CATEGORIES = {"CATEGORY_PROMOTIONS", "CATEGORY_SOCIAL"}
TOPIC_PATTERNS = [
    ("fst", r"\bfst\b|fitzroy|grindr|dolly"),
    ("baby-shark-live", r"baby shark"),
    ("barrel-well", r"barrel well|echo nation"),
    ("agent-digital", r"agent digital|wordpress|wpmu|hosting"),
]


def _headers(msg: dict) -> dict:
    payload = msg.get("payload") or {}
    return {h.get("name", "").lower(): h.get("value", "")
            for h in payload.get("headers") or []}


def subject_pattern(subject: str) -> str:
    """Subject with volatile tokens collapsed for dedupe."""
    s = (subject or "").lower()
    s = re.sub(r"\b(re|fwd):\s*", "", s)
    s = re.sub(r"https?://\S+", "<url>", s)
    s = re.sub(r"\b[0-9a-f]{8,}\b", "<id>", s)          # hex ids/codes
    s = re.sub(r"\b\d{1,4}([./-]\d{1,4})+\b", "<date>", s)
    s = re.sub(r"\$?\d[\d,]*(\.\d+)?", "<n>", s)       # numbers/amounts
    s = re.sub(r"\s+", " ", s).strip(" -–—:|")
    return s or "(no subject)"


def classify(rec: dict) -> dict:
    """Add source, severity, topic to a normalised record (in place)."""
    hay = f"{rec['from']} {rec['subject']} {rec['snippet']}".lower()
    rec["source"] = next((name for name, pat in SOURCE_PATTERNS
                          if re.search(pat, hay)), "notification")
    labels = set(rec["labels"])
    if URGENT_RE.search(hay) or rec["source"] == "security" and \
            re.search(r"alert|suspicious|reset|changed", hay):
        severity = "urgent"
    elif ACTION_RE.search(hay) or rec["source"] in (
            "flicket", "promotix", "billing", "wordpress"):
        severity = "action"
    elif labels & NOISE_CATEGORIES and "IMPORTANT" not in labels:
        severity = "noise"
    else:
        severity = "info"
    rec["severity"] = severity
    aud = audience(rec)
    rec["topic"] = aud if aud != "other" else next(
        (name for name, pat in TOPIC_PATTERNS if re.search(pat, hay)),
        "general")
    return rec


def normalise(messages: list[dict], label_names: dict | None = None) -> list[dict]:
    """Gmail metadata export -> notification records.

    Subject + snippet (<=200 chars, short summary only) are kept;
    bodies are never read. Non-notification mail is dropped unless it
    matches a known alert source.
    """
    label_names = label_names or {}
    out = []
    for m in messages:
        headers = _headers(m)
        labels = [label_names.get(l, l) for l in m.get("labelIds") or []]
        frm = (email.utils.parseaddr(headers.get("from", ""))[1] or "").lower()
        ts = m.get("internalDate")
        date = (datetime.datetime.fromtimestamp(
            int(ts) / 1000, datetime.timezone.utc).date().isoformat()
            if ts else (m.get("date") or "")[:10] or None)
        rec = {
            "id": m.get("id"), "threadId": m.get("threadId"),
            "size": int(m.get("sizeEstimate") or m.get("size") or 0),
            "labels": labels, "date": date, "from": frm,
            "subject": headers.get("subject") or m.get("subject") or "(no subject)",
            "snippet": re.sub(r"\s+", " ", m.get("snippet") or "")[:200],
            "unread": "UNREAD" in labels,
        }
        classify(rec)
        if set(labels) & NOTIFICATION_LABELS or rec["source"] != "notification":
            out.append(rec)
    return out


def dedupe(records: list[dict]) -> list[dict]:
    """Collapse sender + subject-pattern repeats; keep newest as head."""
    groups: dict[tuple, list] = collections.defaultdict(list)
    for r in records:
        groups[(r["from"], subject_pattern(r["subject"]))].append(r)
    out = []
    for (frm, pattern), copies in groups.items():
        copies.sort(key=lambda r: (r["date"] or "", r["id"] or ""))
        head = dict(copies[-1])
        head["pattern"] = pattern
        head["count"] = len(copies)
        head["ids"] = [c["id"] for c in copies]
        head["unread_count"] = sum(c["unread"] for c in copies)
        # Worst severity in the group wins.
        head["severity"] = min((c["severity"] for c in copies),
                               key=SEVERITIES.index)
        out.append(head)
    out.sort(key=lambda r: (SEVERITIES.index(r["severity"]), r["from"],
                            r["pattern"]))
    return out


def extractive_summary(groups: list[dict], date: str) -> str:
    counts = collections.Counter(g["severity"] for g in groups)
    total = sum(g["count"] for g in groups)
    parts = [f"{total} notifications ({len(groups)} after dedupe)"]
    for sev in SEVERITIES:
        if counts[sev]:
            parts.append(f"{counts[sev]} {sev}")
    urgent = [g for g in groups if g["severity"] == "urgent"]
    if urgent:
        parts.append("urgent: " + "; ".join(
            f"{g['from']} — {g['subject']}" for g in urgent[:3]))
    return ". ".join(parts) + "."


def bridge_summarise(text: str, base: str = BRIDGE_BASE_DEFAULT,
                     token_loader=None, timeout: int = 60) -> str:
    """Apple Intelligence bridge summarise; raises on any failure.

    Fail-closed: caller falls back to extractive and says so. Token
    comes from the Linux age secret store, never printed/logged.
    """
    if token_loader is None:
        sys.path.insert(0, str(pathlib.Path.home() / "Code/Snackbar"))
        from snackbar.linux_secret_store import load_bridge_token
        token_loader = load_bridge_token
    token = token_loader()
    req = urllib.request.Request(
        f"{base}/op/summarise",
        data=json.dumps({"text": text}).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read())
    result = (body.get("result") or "").strip()
    if not result:
        raise RuntimeError("bridge returned empty summary")
    return result


def summarise(groups: list[dict], date: str, use_bridge: bool = True,
              bridge_fn=bridge_summarise) -> tuple[str, str]:
    """(summary, method). Bridge first, extractive fail-closed."""
    fallback = extractive_summary(groups, date)
    if not use_bridge or not groups:
        return fallback, "extractive"
    lines = [f"Notifications for {date}. Summarise in 2-3 sentences, "
             "urgent items first, name senders, no invented detail:"]
    for g in groups[:60]:
        lines.append(f"- [{g['severity']}/{g['source']}/{g['topic']}] "
                     f"{g['from']}: {g['subject']} (x{g['count']}) "
                     f"{g['snippet']}")
    try:
        return bridge_fn("\n".join(lines)), "apple-intelligence-bridge"
    except Exception as exc:  # fail-closed, honest in the entry
        return fallback, f"extractive (bridge unavailable: {type(exc).__name__})"


def render_daily_log(groups: list[dict], date: str, summary: str,
                     method: str) -> str:
    counts = collections.Counter(g["severity"] for g in groups)
    total = sum(g["count"] for g in groups)
    lines = [
        "---",
        f"title: Daily log — notifications {date}",
        f"date: {date}",
        "kind: daily-log",
        "topic: notifications",
        "personal: true",
        f"summary_method: {method}",
        f"notifications: {total}",
        f"groups: {len(groups)}",
        "---",
        "",
        f"# Daily log — notifications {date}",
        "",
        summary,
        "",
        f"Counts: {total} notifications, {len(groups)} groups — " +
        ", ".join(f"{counts[s]} {s}" for s in SEVERITIES if counts[s]) + ".",
    ]
    for sev in ("urgent", "action", "info"):
        rows = [g for g in groups if g["severity"] == sev]
        if not rows:
            continue
        lines += ["", f"## {sev.capitalize()}"]
        for g in rows:
            lines.append(
                f"- **{g['from']}** ({g['source']}/{g['topic']}"
                f"{f', x{g['count']}' if g['count'] > 1 else ''}"
                f"{', unread' if g['unread_count'] else ''}): "
                f"{g['subject']}"
                + (f" — {g['snippet']}" if g["snippet"] else ""))
    noise = [g for g in groups if g["severity"] == "noise"]
    if noise:  # collapsed: one line per sender
        by_sender: dict[str, list] = collections.defaultdict(list)
        for g in noise:
            by_sender[g["from"]].append(g)
        lines += ["", "## Noise (collapsed)"]
        for frm in sorted(by_sender):
            gs = by_sender[frm]
            lines.append(f"- {frm}: {sum(g['count'] for g in gs)} "
                         f"({len(gs)} subjects)")
    lines.append("")
    return "\n".join(lines)


def clean_plan(groups: list[dict], summarised: bool = True) -> dict:
    """Clean-eligible plan. Plan only; per-tranche Fred tap to execute.

    Eligible: summarised into the daily log, not urgent, not
    unread-action, no show/legal exclusion (gmail_reclaim rules).
    """
    eligible, held = [], []
    for g in groups:
        why = None
        if not summarised:
            why = "not yet summarised into daily log"
        elif g["severity"] == "urgent":
            why = "urgent: never auto-clean"
        elif g["severity"] == "action" and g["unread_count"]:
            why = "unread action: never auto-clean"
        elif exclusion(g):
            why = exclusion(g)
        (held if why else eligible).append(
            {"from": g["from"], "pattern": g["pattern"],
             "severity": g["severity"], "count": g["count"],
             "message_ids": g["ids"], **({"held": why} if why else {})})
    return {
        "kind": "notifications-clean-plan", "dry_run": True,
        "delete_policy": "never-permanent",
        "action": "archive or trash (30-day recoverable) per tranche "
                  "on Fred tap + receipt",
        "eligible_groups": len(eligible),
        "eligible_messages": sum(e["count"] for e in eligible),
        "held_groups": len(held),
        "eligible": eligible, "held": held,
    }


def feed_record(date: str, summary: str, groups: list[dict],
                log_path: str) -> dict:
    """FeedMaster feed record for the daily log entry."""
    counts = collections.Counter(g["severity"] for g in groups)
    return {
        "id": hashlib.sha256(f"daily-log:notifications:{date}".encode()
                             ).hexdigest()[:16],
        "feed": "daily-log:notifications",
        "title": f"Daily log — notifications {date}",
        "link": log_path, "published": date, "summary": summary[:500],
        "binder": "", "tags": "notifications daily-log",
        "counts": {s: counts[s] for s in SEVERITIES},
        "personal": True,
    }


def run(messages, label_names=None, date=None, use_bridge=True,
        bridge_fn=bridge_summarise) -> dict:
    records = normalise(messages, label_names)
    date = date or max((r["date"] for r in records if r["date"]),
                       default=datetime.date.today().isoformat())
    day = [r for r in records if r["date"] == date] or records
    groups = dedupe(day)
    summary, method = summarise(groups, date, use_bridge, bridge_fn)
    log_path = f"{DAILY_LOG_DIR_DEFAULT}/{date}-notifications.md"
    return {
        "date": date, "records": len(records), "day_records": len(day),
        "groups": groups, "summary": summary, "summary_method": method,
        "daily_log_markdown": render_daily_log(groups, date, summary, method),
        "feed_record": feed_record(date, summary, groups, log_path),
        "clean_plan": clean_plan(groups, summarised=True),
        "dry_run": True, "chat_report": False,  # work hold: log silently
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--from-json", required=True,
                    help="Gmail metadata export JSON (list or {messages:[...]})")
    ap.add_argument("--labels-json", help="labels.list export")
    ap.add_argument("--date", help="daily-log date YYYY-MM-DD (default: newest)")
    ap.add_argument("--no-bridge", action="store_true",
                    help="skip Apple Intelligence bridge, extractive only")
    ap.add_argument("--write-log", action="store_true",
                    help="write the daily-log entry (default: print only)")
    ap.add_argument("--log-dir", default=DAILY_LOG_DIR_DEFAULT)
    a = ap.parse_args(argv)
    data = json.loads(pathlib.Path(a.from_json).read_text())
    raw = data.get("messages", data) if isinstance(data, dict) else data
    label_names = {}
    if a.labels_json:
        labels = json.loads(pathlib.Path(a.labels_json).read_text())
        label_names = {l["id"]: l["name"] for l in labels.get("labels", labels)}
    result = run(raw, label_names, a.date, use_bridge=not a.no_bridge)
    if a.write_log:
        log_dir = pathlib.Path(a.log_dir).expanduser()
        log_dir.mkdir(parents=True, exist_ok=True)
        path = log_dir / f"{result['date']}-notifications.md"
        path.write_text(result["daily_log_markdown"])
        result["written"] = str(path)
    result.pop("groups")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
