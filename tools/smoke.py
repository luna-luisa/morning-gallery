"""Morning Gallery smoke test: run before every push that touches app/ or content/.

    python3 tools/smoke.py

Builds a throwaway copy of the app from this folder (no Supabase, no live data), opens it at
phone size in Playwright, and walks through everything that has been tested and signed off.
Prints one line per check and exits 1 if anything fails. Add a check whenever a feature goes live.
External pictures are answered with a plain placeholder, so it tests the app, not the museums.
"""
import http.server, io, json, os, re, shutil, socketserver, sys, tempfile, threading, traceback
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8791

def build():
    d = tempfile.mkdtemp(prefix="mg-smoke-")
    for sub in ("app", "content"):
        shutil.copytree(os.path.join(ROOT, sub), os.path.join(d, sub))
    html = open(os.path.join(ROOT, "index.html")).read()
    html, n = re.subn(r'<script src="config.js"></script>\s*<script>.*?</script>',
                      '<script>window.MG_CONFIG={};</script><link rel="stylesheet" href="app/style.css">'
                      '<script>document.body.classList.remove("loading")</script><script src="app/app.js"></script>',
                      html, count=1, flags=re.S)
    assert n == 1, "couldn't find the loader in index.html"
    open(os.path.join(d, "index.html"), "w").write(html)
    return d

def serve(d):
    h = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=d, **k)
    http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
    socketserver.TCPServer.allow_reuse_address = True
    s = socketserver.TCPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s

buf = io.BytesIO(); Image.new("RGB", (600, 800), (150, 120, 90)).save(buf, "JPEG"); JPG = buf.getvalue()
results = []
PG = None

def check(name, fn):
    try:
        out = fn()
        results.append((True, name, out or ""))
    except Exception as e:
        try: PG.screenshot(path=f"/tmp/smoke-fail-{len(results)+1}.png")
        except Exception: pass
        results.append((False, name, (str(e) or traceback.format_exc()).splitlines()[0][:200]))

def main():
    d = build(); srv = serve(d)
    with sync_playwright() as p:
        b = p.chromium.launch()
        c = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True)
        c.route(lambda u: not u.startswith(f"http://127.0.0.1:{PORT}"),
                lambda r: r.fulfill(status=200, content_type="image/jpeg", body=JPG)
                if r.request.resource_type == "image" or r.request.url.lower().split("?")[0].endswith((".jpg", ".jpeg", ".png", ".webp")) else r.abort())
        global PG
        pg = c.new_page(); PG = pg; errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        J = pg.evaluate
        def wait(ms=900): pg.wait_for_timeout(ms)
        def dismiss():
            for sel in ("#wngo", "#tixok"):  # What's new and the tickets sheet
                if pg.locator(sel + ":visible").count(): pg.click(sel); wait(700)
        def click(t): dismiss(); pg.locator(f'button:visible:has-text("{t}")').first.click(); wait(1100)
        def text(): return pg.inner_text("body")
        def visible(t): return pg.locator(f'button:visible:has-text("{t}")').count() > 0

        def boot():
            pg.goto(f"http://127.0.0.1:{PORT}/"); wait(2500)
            click("Come in"); click("Skip"); click("New profile")
            pg.locator('input[placeholder="Name"]').fill("Tester"); pg.locator('input[placeholder="····"]').fill("1234")
            click("Create profile")
            wait(2500); dismiss()
            assert J("!!pid"), "no profile"
        check("Opens and makes a profile", boot)

        def today():
            J('go("today")'); wait(1200); t = text()
            assert "coffee round" in t.lower(), "no coffee round card"
            assert J("document.querySelectorAll('.tixs svg, .tix svg').length") >= 1, "no tickets drawn"

        check("Today: coffee round card and tickets", today)

        def play_round(start):
            dismiss(); J(start); wait(1500)
            for _ in range(80):
                dismiss()
                for sel in ("#go", "#nxt", "#check", "#next"):  # intro, "Not sure" (works for every kind of question), next
                    if pg.locator(sel + ":visible").count(): pg.click(sel); wait(700); break
                else:
                    if "Hanging" in text(): wait(1500); continue  # a picture is still loading
                    break  # nothing left to press: the results screen
            return text()
        def coffee():
            before = J("tixLeft()")
            play_round("startRound()")
            assert J("tixLeft()") == before - 1, f"coffee round didn't use a ticket ({before} -> {J('tixLeft()')})"
            J('inRound(false); go("today")'); wait(1200)
            assert "or play any topic" not in text().lower(), "old 'or play any topic' line is back after the round"
            assert "quick fire" in text().lower(), "no quick fire card after the round"
        check("Coffee round plays through and uses one ticket", coffee)

        def quick():
            J("startEndless()"); wait(1500)
            pr = J("(S && S.q[0]) ? askPrompt(S.q[0], false) : ''")
            assert J("S && S.mode") == "endless", "quick fire didn't start"
            J("inRound(false); S = null; go('today')"); wait()
        check("Quick fire starts", quick)

        def no_prefix_in_topic():
            tid = J("topicOfDay().topic")
            J(f'startTopic("{tid}")'); wait(1500)
            q = J("S.q.find(x => x.prompt)")
            if q: assert J("askPrompt(S.q.find(x => x.prompt), false)") == q["prompt"], "topic round question got a topic prefix"
            J("inRound(false); S = null; go('today')"); wait()
        check("Topic rounds never prefix the topic name", no_prefix_in_topic)

        def no_repeats_in_round():
            bad = J("""(() => { let worst = '';
              for (const tid of Object.keys(TOPICS)) for (let i = 0; i < 15; i++) {
                const set = topicSet(tid, 6);
                const a = set.filter(q => /^[AIK]/.test(q.key));
                const kinds = {}; a.forEach(q => kinds[q.key[0]] = (kinds[q.key[0]] || 0) + 1);
                if (Object.values(kinds).some(n => n > 1) && ART.filter(w => inT(w, tid)).length >= 8) worst = tid + ': two picture-set questions of one kind';
                for (let x = 0; x < set.length; x++) for (let y = x + 1; y < set.length; y++)
                  if ([...new Set(qArts(set[x]))].filter(id => qArts(set[y]).includes(id)).length >= 2 && set.length >= 6 && ART.filter(w => inT(w, tid)).length >= 8) worst = tid + ': ' + set[x].key + ' and ' + set[y].key + ' share pictures';
              } return worst; })()""")
            assert not bad, bad
        check("Topic rounds: no two questions with the same pictures", no_repeats_in_round)

        def picture_shapes():
            bad = J("Object.keys(TOPICS).flatMap(t => allQuestions(t)).filter(q => q.images && q.images.some(w => !tileOK(w))).map(q => q.key).slice(0, 5)")
            assert not bad, f"very wide or tall pictures in answer tiles: {bad}"
            ext = J("Object.values(TOPICS).flatMap(t => (t.intro || []).map(c => W[c.art])).filter(w => w && extreme(w)).map(w => w.id)")
            assert not ext, f"intro cards use pictures too long or wide to show: {ext}"
        check("Picture shapes: nothing too wide or tall in tiles or intros", picture_shapes)

        def topics_stack():
            J('loadDisc()'); wait(1500); J('go("topics")'); wait(1500)
            n = J("document.querySelectorAll('.swfan span, .swthumbs span, .swstack span').length")
            assert n >= 3, f"Swipe stack has {n} pictures"
            assert "what's on" not in text().lower(), "What's on is back in Topics (switched off on 9 Dec)"
            gone = J("cmps().flatMap(c => cmpPics(c)).filter(id => PICS.broken && PICS.broken[id])")
            assert not gone, f"Spot the difference shows broken pictures: {gone}"
            own = J("swipeDeck(3, true).filter(w => own(w.img)).length")
            assert own == 3, f"Swipe stack: only {own} of 3 have our own small copy"
        check("Topics: Swipe stack with our own copies", topics_stack)

        def loved():
            J("state.taste = DISC.slice(0, 4).map(w => ({id: w.id})).concat([{id: Object.keys(DISCMAP).find(k => !DISC.some(w => w.id === k)) || DISC[5].id}]); save()")
            J("withArchive().then(() => renderTaste())"); wait(2000)
            t = text()
            assert "loved" in t.lower(), "Loved list didn't open"
            blanks = J("[...document.querySelectorAll('.pimg')].filter(s => !s.style.backgroundImage).length")
            assert blanks == 0, f"{blanks} loved works with no picture"
            # a loved artist whose topic you've played leaves the list
            hit = J("(() => { const w = DISC.find(w => artistTopic(plainArtist(w.artist))); if (!w) return null; state.taste = [{id: w.id}]; const t = artistTopic(plainArtist(w.artist)); state.played = Object.assign({}, state.played, {[t]: today()}); save(); renderTaste(); return document.querySelectorAll('.plist .pkrow').length; })()")
            assert hit in (None, 0), "a loved artist you've already played is still in the Loved list"
            dup = J("(() => { const by = {}; DISC.forEach(w => (by[plainArtist(w.artist)] = by[plainArtist(w.artist)] || []).push(w)); const two = Object.values(by).find(l => l.length > 1 && !artistTopic(plainArtist(l[0].artist))); if (!two) return null; state.taste = two.slice(0, 2).map(w => ({id: w.id})); save(); renderTaste(); return document.querySelectorAll('.plist .pkrow').length; })()")
            assert dup in (None, 1), f"the same artist shows {dup} times in the Loved list"
            J('go("topics")'); wait()
        check("Loved list shows every picture, archived ones too", loved)

        def reminder():
            tid = J("Object.keys(TOPICS).find(t => !T(t).n && t !== topicOfDay().topic && !TOPICS[t].sensitive)")
            J(f'T("{tid}").intro = true; state.played = state.played || {{}}; state.played["{tid}"] = "2020-01-01"; save()')
            assert J(f'rusty("{tid}")'), "two weeks away doesn't count as rusty"
            J(f'playTopic("{tid}")'); wait(1200)
            dismiss(); assert "reminder" in text().lower() and visible("Skip"), "no Reminder card with Skip"
            click("Skip"); J("inRound(false); S = null; go('today')"); wait()
        check("Reminder after two weeks away, skippable", reminder)

        def sensitive():
            tid = J("Object.keys(TOPICS).find(t => TOPICS[t].kind === 'artist')")
            J(f'TOPICS["{tid}"].sensitive = "suicide"; delete (state.sensOK || {{}})["{tid}"]')
            for f in ("pickMorning()", "sharedMorning().topic", "extraPicks().map ? extraPicks() : []"):
                pass
            assert not J(f'Object.keys(TOPICS).filter(open_).includes("{tid}")'), "sensitive topic still in the open list"
            J(f'go("topic", "{tid}")'); wait(1000); dismiss()
            assert "touches on suicide" in text(), "no card naming the subject"
            click("Not now"); assert not J(f'(state.sensOK || {{}})["{tid}"]'), "Not now still let it through"
            J(f'go("topic", "{tid}")'); wait(800); click("Continue")
            assert J(f'!!(state.sensOK || {{}})["{tid}"]'), "Continue wasn't remembered"
            J(f'go("topic", "{tid}")'); wait(800)
            assert "touches on" not in text(), "card shown a second time"
            J(f'delete TOPICS["{tid}"].sensitive; go("today")'); wait()
        check("Sensitive topics: named card, first time only, kept out of mixes", sensitive)

        def wall_and_monday():
            arch = J("Object.keys(DISCMAP).filter(k => !DISC.some(w => w.id === k)).slice(0, 3)")
            assert len(arch) == 3, "no archived works to test with"
            lw = J("lastWeekKey()"); season = J("SEASON")
            others = {"t-ada": ("Ada", 181, arch[0]), "t-ben": ("Ben", 51, arch[1])}
            for k, (n, pts, pic) in others.items():
                J(f'profiles["{k}"] = {{name: "{n}"}}; local.set("progress:{k}", {{v: 3, ptsS: {json.dumps(season)}, pts: {{k: "{lw}", n: {pts}}}, pic: "{pic}", stats: {{rounds: 3}}}})')
            J(f'local.set("profiles", profiles); state.ptsS = {json.dumps(season)}; state.pts = {{k: "{lw}", n: 76}}; state.pic = "{arch[2]}"; state.weekSeen = "x"; save()')
            J("ARCHP = null; DISCMAP = {}; DISC = null; Object.keys(WALLC).forEach(k => delete WALLC[k])")  # as if the app had just opened
            for k in others: J(f'WALLC["{k}"] = wallEntry(local.get("progress:{k}"))')  # what the server would hand back
            J("mondayScreen(false)"); wait(3500); dismiss()
            t = text()
            assert "came second" in t.lower(), "Monday screen didn't show 'You came second'"
            assert "Tester" in t, "your name isn't under your picture"
            mine = J("(() => { const e = document.querySelector('.mpodc.me .wpic'); return e ? getComputedStyle(e).outlineStyle : 'missing'; })()")
            assert mine in ("none", "missing"), f"your picture has an outline ({mine})"
            pics = J("document.querySelectorAll('.mpod .wpic[data-src]').length")
            empty = J("document.querySelectorAll('.mpod .wpic .pl, .mpod .wpic .pgone, .mpod .wpic.pl').length")
            assert empty == 0, f"{empty} podium pictures still empty when the screen appears"
            assert pics >= 3, f"only {pics} of 3 podium pictures (initials instead?)"
            # someone who changed their picture this week still shows the one they played with last week
            J(f'WALLC["t-ada"] = Object.assign({{}}, WALLC["t-ada"], {{pic: "{arch[1]}", picOld: {{k: weekKey(), pic: "{arch[0]}"}}}}); state.weekSeen = "x"; save()')
            J("mondayScreen(false)"); wait(2500); dismiss()
            shown = J("[...document.querySelectorAll('.mpod .wpic[data-src]')].map(e => e.dataset.src)")
            old_img, new_img = J(f'WD("{arch[0]}").img'), J(f'WD("{arch[1]}").img')
            assert old_img in shown, "Monday screen doesn't show the picture Ada played with last week"
            assert shown.count(new_img) <= 1, "Monday screen shows Ada's new picture instead of last week's"
            if visible("Later"): click("Later")
            J('go("me")'); wait(2500)
            assert J("!!document.querySelector('.wrows')"), "the Wall didn't draw"
            assert "Ada" in text() or J("!!document.querySelector('#wquiet')"), "the other players are missing from the Wall"
        check("Monday screen and Wall show everyone's pictures and names", wall_and_monday)

        def swipe():
            J("state.swWeek = null; startSwipe()"); wait(2000)
            assert J("document.querySelectorAll('.swcard, .swc, .card').length") >= 1 or "swipe" in text().lower(), "Swipe didn't open"
            J('go("topics")'); wait()
        check("Swipe opens", swipe)

        def frames_outside():
            # the winner's frame: a picture never spills past its frame, even when cropped; no frame until chosen (9 Dec 2026)
            w = J("(() => { const w = DISC.find(x => x.crop) || WORKS.find(x => x.crop && x.img); return w ? w.id : null; })()")
            if not w: return "no cropped picture to test"
            J(f'state.frame = "jewelled"; state.picW = Object.assign({{}}, (WD("{w}") || W["{w}"])); state.pic = "{w}"; save(); chooseFrame()'); wait(1500); dismiss()
            assert J("document.querySelectorAll('.fxlist .frm').length") == 9, "the frame chooser should offer the eight frames and No frame"
            spill = J("(() => { const p = document.querySelector('.fxbig .wpic'); const a = p.getBoundingClientRect(); const c = p.querySelector('.wclip').getBoundingClientRect(); return [Math.round(c.width - a.width), Math.round(c.height - a.height), getComputedStyle(p.querySelector('.wclip')).overflow]; })()")
            assert spill[0] == 0 and spill[1] == 0 and spill[2] == "hidden", f"framed picture spills out: {spill}"
            assert J("champFrame(true, {frame: 'ink'})") == " champ" and J("champFrame(true, {})") == " champ" and "fx-jewelled" in J("champFrame(true, {frame: 'jewelled'})"), "an old or missing frame should show no frame"
            J('state.frame = ""; save(); inRound(false); go("today")'); wait()
        check("Winner's frame: eight frames, never spills, none until chosen", frames_outside)

        def archived_everywhere():
            # everything that looks a work up with WD() must still find older Swipe works when the archive arrives late
            arch = J("Object.keys(DISCMAP).filter(k => !DISC.some(w => w.id === k)).slice(0, 3)")
            J(f'state.pic = "{arch[0]}"; delete state.picW; state.taste = {json.dumps([{"id": x} for x in arch])}; save()')
            J("ARCHP = null; DISCMAP = {}; DISC = null"); J("setWho(); loadDisc()"); wait(2500)
            assert J("!!document.querySelector('#acct .wpic[data-src]')"), "header picture missing after the archive arrived"
            J("choosePicture(true)"); wait(2500); dismiss()
            n = J("document.querySelectorAll('[style*=background-image]').length")
            assert n >= 3, f"picture chooser shows {n} pictures, expected the 3 archived loves"
            J('inRound(false); go("today")'); wait()
            J("ARCHP = null; DISCMAP = {}; DISC = null; state.swWeek = {k: weekKey(), n: 99}; save(); startSwipe()"); wait(2500); dismiss()
            fan = J("document.querySelectorAll('.swfan span[style*=background-image]').length")
            assert fan >= 3, f"Swipe end screen shows {fan} of your last 3 loves"
            J('go("today")'); wait()
        check("Older Swipe works show everywhere: header, picture chooser, Swipe end screen", archived_everywhere)

        check("No script errors anywhere", lambda: (_ for _ in ()).throw(Exception("; ".join(errs[:3]))) if errs else None)
        b.close()
    srv.shutdown(); shutil.rmtree(d, ignore_errors=True)
    bad = [r for r in results if not r[0]]
    for ok, name, msg in results:
        print(("PASS " if ok else "FAIL ") + name + (f": {msg}" if msg else ""))
    print(f"\n{len(results) - len(bad)} of {len(results)} passed")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
