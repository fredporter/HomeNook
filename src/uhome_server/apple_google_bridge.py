"""Apple <-> Google bridge seed: dry-run transforms only, no account I/O.

Mint Server as missing link: Apple contacts/reminders/docs (via iMac
SnackMachine bridge/Shortcuts or iCloud CalDAV/CardDAV export) normalised to
open shapes (vCard, ICS/VTODO, markdown) on Dell, then mapped to Google
People / Tasks / Drive shapes. Conflict keep-both, personal fail-closed,
receipt per plan. Real writes need Fred per-lane approval + credentials
in SnackMachine Secret Store (snackbar:// references only).
"""
from __future__ import annotations
import hashlib, json, re
from dataclasses import dataclass, field

def _hash(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()[:16]

def parse_vcard(text):
    fields={}
    for line in text.splitlines():
        if ":" not in line: continue
        k,v=line.split(":",1); k=k.split(";")[0].upper()
        fields.setdefault(k,[]).append(v.strip())
    return {"uid":(fields.get("UID") or [""])[0],"name":(fields.get("FN") or [""])[0],
            "emails":fields.get("EMAIL",[]),"phones":fields.get("TEL",[]),
            "org":(fields.get("ORG") or [""])[0],
            "personal": any("personal" in c.lower() for c in fields.get("CATEGORIES",[]))}

def vcard_to_google_people(card):
    if card.get("personal"): return None  # fail-closed
    return {"resourceName":f"people/{card['uid']}" if card.get("uid") else None,
      "names":[{"displayName":card["name"]}] if card.get("name") else [],
      "emailAddresses":[{"value":e} for e in card.get("emails",[])],
      "phoneNumbers":[{"value":p} for p in card.get("phones",[])],
      "organizations":[{"name":card["org"]}] if card.get("org") else [],
      "_source":"apple-vcard","_hash":_hash(card)}

def parse_vtodo(text):
    f={}
    for line in text.splitlines():
        if ":" in line:
            k,v=line.split(":",1); f[k.split(";")[0].upper()]=v.strip()
    return {"uid":f.get("UID",""),"title":f.get("SUMMARY",""),"due":f.get("DUE"),
            "status":f.get("STATUS","NEEDS-ACTION"),"notes":f.get("DESCRIPTION",""),
            "personal":"personal" in f.get("CATEGORIES","").lower()}

def reminder_to_google_task(r):
    if r.get("personal"): return None
    due=None
    if r.get("due"):
        d=re.sub(r"[^0-9]","",r["due"])[:8]
        if len(d)==8: due=f"{d[:4]}-{d[4:6]}-{d[6:]}T00:00:00.000Z"
    return {"id":r.get("uid") or None,"title":r["title"],"notes":r.get("notes",""),
            "due":due,"status":"completed" if r.get("status")=="COMPLETED" else "needsAction",
            "_source":"apple-reminders","_hash":_hash(r)}

def doc_to_drive(markdown, slug):
    if re.search(r"^personal:\s*true",markdown,re.M): return None
    title=(re.search(r"^#\s+(.+)",markdown,re.M) or [None,slug])[1]
    return {"name":f"{slug}.md","mimeType":"text/markdown","title":title,
            "bytes":len(markdown.encode()),"_hash":hashlib.sha256(markdown.encode()).hexdigest()[:16],
            "_source":"vault-markdown"}

@dataclass
class Plan:
    lane:str; create:list=field(default_factory=list); update:list=field(default_factory=list)
    conflicts:list=field(default_factory=list); skipped_personal:int=0; dry_run:bool=True
    def receipt(self):
        return {"lane":self.lane,"dry_run":self.dry_run,"create":len(self.create),
                "update":len(self.update),"conflicts":len(self.conflicts),
                "skipped_personal":self.skipped_personal,
                "plan_hash":_hash([self.create,self.update,self.conflicts])}

def plan_sync(lane, incoming, existing_by_id):
    """incoming: transformed dicts with id/resourceName/name; existing hashes."""
    plan=Plan(lane)
    for item in incoming:
        if item is None: plan.skipped_personal+=1; continue
        key=item.get("id") or item.get("resourceName") or item.get("name")
        old=existing_by_id.get(key)
        if old is None: plan.create.append(item)
        elif old==item.get("_hash"): pass
        else: plan.conflicts.append({"key":key,"keep":"both","incoming":item,"existing_hash":old})
    return plan
