from dataclasses import dataclass
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import httpx
import re

BASE = "https://www.3gpp.org"

@dataclass(frozen=True)
class Source:
    group: str
    url: str

SOURCES = [
    Source("RAN1", f"{BASE}/dynareport?code=Meetings-R1.htm"),
    Source("RAN2", f"{BASE}/dynareport?code=Meetings-R2.htm"),
    Source("RAN3", f"{BASE}/dynareport?code=Meetings-R3.htm"),
]

async def fetch(source: Source) -> str:
    async with httpx.AsyncClient(timeout=90, follow_redirects=True, headers={"User-Agent":"3GPP-Explorer/0.3"}) as client:
        r = await client.get(source.url)
        r.raise_for_status()
        return r.text

def clean(value):
    return re.sub(r"\s+", " ", value or "").strip() or None

def abs_url(href):
    return urljoin(BASE + "/", href) if href else None

def classify_link(label, href):
    s=(label+" "+(href or "")).lower()
    if "full document list" in s or "tdoclist.aspx" in s: return "portal_url"
    if "/ftp/" in s or "ftp" in s: return "ftp_url"
    if "invitation" in s: return "invitation_url"
    if "agenda" in s: return "agenda_url"
    if "report" in s: return "report_url"
    if "participant" in s: return "participants_url"
    if "file" in s: return "files_url"
    if "ical" in s or "calendar" in s or href and href.lower().endswith(".ics"): return "ical_url"
    return None

def parse(source: Source, html: str):
    soup=BeautifulSoup(html,"lxml")
    meetings=[]
    for tr in soup.find_all("tr"):
        cells=tr.find_all(["td","th"])
        if len(cells)<6: continue
        texts=[clean(c.get_text(" ",strip=True)) for c in cells]
        # The Dynareport table has: Meeting, Title, Town, Start, End, Report, First/Last TDoc, ...
        meeting_text=texts[0]
        if not meeting_text or not re.match(r"^[A-Za-z0-9]+[-_]", meeting_text): continue
        if meeting_text.lower()=="meeting": continue
        links=[(clean(a.get_text(" ",strip=True)) or "", abs_url(a.get("href"))) for a in tr.find_all("a")]
        rec={"working_group":source.group,"meeting_number":meeting_text,"title":texts[1] if len(texts)>1 else None,"town":texts[2] if len(texts)>2 else None,"start_date":texts[3] if len(texts)>3 else None,"end_date":texts[4] if len(texts)>4 else None,"first_tdoc":None,"last_tdoc":None,"source_url":source.url}
        # Extract all links using their semantic labels / URLs.
        for label,href in links:
            kind=classify_link(label,href)
            if kind: rec[kind]=href
            m=re.search(r"([Rr][123]-\d+[A-Za-z0-9-]*)\s*[-–—]\s*([Rr][123]-\d+[A-Za-z0-9-]*)",label)
            if m:
                rec["first_tdoc"],rec["last_tdoc"]=m.group(1),m.group(2)
        # Some pages expose the range as cell text rather than anchor text.
        if not rec["first_tdoc"]:
            m=re.search(r"([Rr][123]-\d+[A-Za-z0-9-]*)\s*[-–—]\s*([Rr][123]-\d+[A-Za-z0-9-]*)", " ".join(texts))
            if m: rec["first_tdoc"],rec["last_tdoc"]=m.group(1),m.group(2)
        details=next((href for label,href in links if meeting_text.lower() in label.lower()),None)
        rec["details_url"]=details
        rec["id"]=f"{source.group}:{meeting_text}"
        meetings.append(rec)
    return meetings
