"""Read-only public app probe; no credentials or changes to the app."""
import re
import urllib.request
from urllib.parse import urljoin
BASE="https://biblecontest-app.web.app/app/"
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"BibleTranslations-InventoryVerifier/1.0"}),timeout=30) as r:
        return r.read(100_000_001)
html=fetch(BASE).decode("utf-8")
scripts=re.findall(r'<script\b[^>]*\bsrc=["\']([^"\']+)',html,re.I)
print("Script paths:",scripts)
for path in scripts:
    url=urljoin(BASE,path)
    if not url.startswith(BASE):
        continue
    data=fetch(url)
    text=data.decode("utf-8",errors="replace")
    print("Script",path,"bytes",len(data),"chapter mentions",text.count("allChapters/"))
    m=re.search(r"allChapters/[^\"']+\.txt",text)
    if m:
        print("Chapter mapping example:",text[max(0,m.start()-50):m.end()+100])
        hashed=re.search(r"[0-9a-f]{20}\.txt",text)
        if hashed:
            print("Asset export example:",text[max(0,hashed.start()-100):hashed.end()+40])
