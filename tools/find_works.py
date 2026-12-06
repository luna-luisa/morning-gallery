"""Find candidate works for named artists, to give topics more than one famous picture.

Looks in the Met and the Cleveland Museum of Art (open access, public domain) and in Tate's
collection data (modern works, shown from Tate's own site). Every picture is downloaded once to
check it loads and to measure it. Writes tools/candidates.json for Claude to choose from;
nothing goes into the app until it's added to content/works.json by hand.

Usage: python tools/find_works.py "Hannah Höch" "Kurt Schwitters" ...  (or ARTISTS="a|b|c")
"""
import csv, io, json, os, sys, time, unicodedata
import requests
from PIL import Image

S = requests.Session(); S.headers["User-Agent"] = "MorningGallery/1.0 (private quiz; picture check)"
PER = 10  # candidates per artist

def norm(s): return "".join(c for c in unicodedata.normalize("NFKD", s or "").lower() if c.isalnum() or c == " ").strip()

def measure(url):
    try:
        r = S.get(url, timeout=30)
        if r.status_code != 200 or len(r.content) < 5000: return None
        im = Image.open(io.BytesIO(r.content)); w, h = im.size
        return round(h / w, 3) if w >= 300 and h >= 300 else None
    except Exception:
        return None

def met(name):
    out = []
    try:
        ids = S.get("https://collectionapi.metmuseum.org/public/collection/v1/search", params={"artistOrCulture": "true", "hasImages": "true", "q": name}, timeout=30).json().get("objectIDs") or []
    except Exception:
        return out
    for i in ids[:40]:
        try: o = S.get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{i}", timeout=30).json()
        except Exception: continue
        if not o.get("isPublicDomain") or norm(name).split()[-1] not in norm(o.get("artistDisplayName")): continue
        img = o.get("primaryImageSmall") or o.get("primaryImage")
        if not img: continue
        out.append({"artist": o.get("artistDisplayName"), "title": o.get("title"), "year": o.get("objectBeginDate"), "date": o.get("objectDate"),
                    "medium": o.get("medium"), "kind": o.get("classification"), "img": img, "page": o.get("objectURL"), "place": "The Met, New York", "credit": "The Met (public domain)"})
        time.sleep(0.15)
    return out

def cleveland(name):
    try:
        d = S.get("https://openaccess-api.clevelandart.org/api/artworks/", params={"q": name, "has_image": 1, "cc0": 1, "limit": 40}, timeout=30).json().get("data", [])
    except Exception:
        return []
    out = []
    for o in d:
        who = " ".join(c.get("description", "") for c in o.get("creators", []))
        if norm(name).split()[-1] not in norm(who): continue
        img = (((o.get("images") or {}).get("web")) or {}).get("url")
        if not img: continue
        out.append({"artist": name, "title": o.get("title"), "year": o.get("creation_date_earliest"), "date": o.get("creation_date"), "medium": o.get("technique"),
                    "kind": o.get("type"), "img": img, "page": o.get("url"), "place": "Cleveland Museum of Art", "credit": "Cleveland Museum of Art (CC0)"})
    return out

TATE = None
def tate(name):
    global TATE
    if TATE is None:
        txt = S.get("https://raw.githubusercontent.com/tategallery/collection/master/artwork_data.csv", timeout=120).content.decode("utf-8-sig")
        TATE = list(csv.DictReader(io.StringIO(txt)))
    last, first = norm(name).split()[-1], norm(name).split()[0]
    out = []
    for r in TATE:
        a = norm(r["artist"])
        if not (a.startswith(last) and first in a) or not r["thumbnailUrl"]: continue
        if not any(m in (r["medium"] or "").lower() for m in ("oil", "acrylic", "paint", "bronze", "plaster", "wood", "collage", "mixed", "steel", "glass", "photograph")): continue
        base = r["thumbnailUrl"].replace("http://www.tate.org.uk", "https://media.tate.org.uk").rsplit("_", 1)[0]
        out.append({"artist": name, "title": r["title"], "year": int(r["year"]) if r["year"].isdigit() else None, "date": r["dateText"], "medium": r["medium"], "kind": "Tate",
                    "img": base + "_10.jpg", "alt": [base + "_8.jpg"], "page": r["url"].replace("http://", "https://"), "place": "Tate, London", "credit": "Tate"})
    return out[:25]

names = sys.argv[1:] or [a for a in os.environ.get("ARTISTS", "").split("|") if a.strip()]
res = {}
for n in names:
    cands = met(n) + cleveland(n) + tate(n)
    keep = []
    for c in cands:
        if len(keep) >= PER: break
        if any(norm(c["title"]) == norm(k["title"]) for k in keep): continue
        for u in [c["img"]] + c.pop("alt", []):
            hw = measure(u)
            if hw: c["img"], c["hw"] = u, hw; keep.append(c); break
    res[n] = keep
    print(n, len(cands), "found,", len(keep), "kept", flush=True)
json.dump(res, open("tools/candidates.json", "w"), ensure_ascii=False, indent=1)
