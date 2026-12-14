"""Small copies of the pictures that have to load fast, kept in Supabase storage (bucket "thumbs").

Only these, not all ~2,000: everyone's Wall picture, everything anyone loved in Swipe, the comparison cards, topic thumbnails, and a
weekly rotation of 24 Swipe deck pictures for the stack on Topics. Each is shrunk to 480px on its
longest side. Writes content/thumbs.json (original address -> small copy), which the app uses
first, falling back to the museum's own picture if ours fails.

Needs SUPABASE_SERVICE_KEY (GitHub secret). The project address is read from the live config.js.
"""
import datetime, hashlib, io, json, os, re, sys, time
import requests
from PIL import Image

KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
if not KEY:
    print("No SUPABASE_SERVICE_KEY: skipping"); sys.exit(0)
# the project address and public key come from the live config.js; if Hostinger can't be reached,
# fall back to the address already in thumbs.json and skip reading players' pictures this time (14 Dec 2026)
cfg = ""
for attempt in range(3):
    try: cfg = requests.get("https://teal-alligator-442575.hostingersite.com/morning-gallery/config.js", timeout=30).text; break
    except Exception as e: print("config.js not reachable:", str(e)[:80]); __import__("time").sleep(10)
m = re.search(r"https://[a-z0-9]+\.supabase\.co", cfg)
if not m:
    try: m = re.search(r"https://[a-z0-9]+\.supabase\.co", json.load(open("content/thumbs.json")).get("base", ""))
    except Exception: m = None
if not m:
    print("Couldn't find the Supabase address in config.js: skipping"); sys.exit(0)
URL = m.group(0)
H = {"apikey": KEY, "Authorization": f"Bearer {KEY}"}
S = requests.Session(); S.headers["User-Agent"] = "MorningGallery/1.0 (private quiz; picture copies)"

# the bucket, made public if it isn't there yet
if requests.get(f"{URL}/storage/v1/bucket/thumbs", headers=H, timeout=30).status_code != 200:
    r = requests.post(f"{URL}/storage/v1/bucket", headers=H, json={"id": "thumbs", "name": "thumbs", "public": True}, timeout=30)
    print("bucket:", r.status_code)

works = {w["id"]: w for w in json.load(open("content/works.json"))["works"]}
deck = json.load(open("content/discover.json")).get("items", [])
try: arch = {w["id"]: w for w in json.load(open("content/discover-archive.json")).get("items", [])}
except Exception: arch = {}
anyw = {**arch, **{w["id"]: w for w in deck}, **works}
topics = json.load(open("content/topics.json"))["topics"]
cmp = json.load(open("content/compare.json")).get("items", [])

want, loved = [], []
# everyone's Wall picture
# read the way the app does, with the public key from config.js (the service key isn't allowed to read the table)
ak = re.search(r"SUPABASE_ANON_KEY\W+([A-Za-z0-9._-]{20,})", cfg)
RH = {"apikey": ak.group(1), "Authorization": f"Bearer {ak.group(1)}"} if ak else H
try: rows = requests.get(f"{URL}/rest/v1/kv", params={"select": "id,data", "id": "like.progress:*"}, headers=RH, timeout=60).json() if ak else []
except Exception as e: rows = []; print("couldn't read players' pictures:", str(e)[:80])
if not rows:  # keep last time's copies of players' pictures rather than dropping them
    try: want += list(json.load(open("content/thumbs.json")).get("map", {}).keys())
    except Exception: pass
for r in rows if isinstance(rows, list) else []:
    d = r.get("data") or {}
    if isinstance(d, str):
        try: d = json.loads(d)
        except Exception: d = {}
    w = anyw.get(d.get("pic")) or d.get("picW")
    if w and w.get("img"): want.append(w["img"])
    # everything they loved (the Loved list shows them as small squares)
    for x in (d.get("taste") or [])[-150:]:
        lw = anyw.get(x.get("id") if isinstance(x, dict) else x)
        if lw and lw.get("img", "").startswith("https:"): loved.append(lw["img"])
print(f"{len(rows) if isinstance(rows, list) else rows} progress rows, {len(want)} Wall pictures, {len(loved)} loved ({len(set(loved))} different)")
want += loved
# every quiz picture as a small copy too: answer tiles show them small, and a busy museum shouldn't leave a tile empty (approved by Luna, 9 Dec 2026, about 9 MB)
want += [w["img"] for w in works.values() if w.get("img", "").startswith("https:")]
# comparison cards
for c in cmp:
    for card in c.get("cards", []):
        if works.get(card.get("art")): want.append(works[card["art"]]["img"])
# topic thumbnails (as the app picks them)
for tid, t in topics.items():
    a = ((t.get("intro") or [{}])[0] or {}).get("art")
    w = works.get(a) or next((x for x in works.values() if x.get("topic") == tid and x.get("img")), None)
    if w: want.append(w["img"])
# this week's Swipe stack rotation: 24 deck pictures, changing each Monday
wk = datetime.date.today().isocalendar()
ok = [w for w in deck if w.get("img", "").startswith("https:") and "artic.edu" not in w["img"]]
peek = sorted(ok, key=lambda w: hashlib.sha1(f"{wk[0]}-{wk[1]}-{w['id']}".encode()).hexdigest())[:24]
want += [w["img"] for w in peek]

try: old = json.load(open("content/thumbs.json")).get("map", {})
except Exception: old = {}
mp, made, failed = {}, 0, 0
for u in dict.fromkeys(want):
    name = hashlib.sha1(u.encode()).hexdigest()[:20] + ".jpg"
    if old.get(u) == name: mp[u] = name; continue
    try:
        r = S.get(u, timeout=40); r.raise_for_status()
        im = Image.open(io.BytesIO(r.content)).convert("RGB"); im.thumbnail((480, 480))
        b = io.BytesIO(); im.save(b, "JPEG", quality=80, optimize=True)
        up = requests.post(f"{URL}/storage/v1/object/thumbs/{name}", headers={**H, "Content-Type": "image/jpeg", "x-upsert": "true", "Cache-Control": "max-age=31536000"}, data=b.getvalue(), timeout=60)
        if up.status_code in (200, 201): mp[u] = name; made += 1
        else: failed += 1; print("upload", up.status_code, up.text[:120])
    except Exception as e:
        failed += 1; print("skip", u[:80], e)
# question pictures: every work in the quiz gets a 1000px copy, so a busy museum (Wikimedia above all) can't slow a round down
try: oldb = json.load(open("content/thumbs.json")).get("big", {})
except Exception: oldb = {}
big, bmade, bfail = {}, 0, 0
for w in works.values():
    u = w.get("img", "")
    if not u.startswith("https:"): continue
    name = hashlib.sha1(u.encode()).hexdigest()[:20] + "-b.jpg"
    if oldb.get(u) == name: big[u] = name; continue
    for attempt in range(3):
        try:
            r = S.get(u, timeout=40)
            if r.status_code == 429: time.sleep(10 * (attempt + 1)); continue
            r.raise_for_status()
            im = Image.open(io.BytesIO(r.content)).convert("RGB"); im.thumbnail((1000, 1000))
            b = io.BytesIO(); im.save(b, "JPEG", quality=82, optimize=True)
            up = requests.post(f"{URL}/storage/v1/object/thumbs/{name}", headers={**H, "Content-Type": "image/jpeg", "x-upsert": "true", "Cache-Control": "max-age=31536000"}, data=b.getvalue(), timeout=60)
            if up.status_code in (200, 201): big[u] = name; bmade += 1
            else: bfail += 1
            break
        except Exception as e:
            if attempt == 2: bfail += 1; print("big skip", w["id"], str(e)[:80])
            time.sleep(2)
    time.sleep(0.3)
print(f"{len(big)} question copies ({bmade} new, {bfail} failed)")
json.dump({"base": f"{URL}/storage/v1/object/public/thumbs/", "map": mp, "peek": [w["id"] for w in peek], "big": big},
          open("content/thumbs.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(f"{len(mp)} copies ({made} new, {failed} failed)")
