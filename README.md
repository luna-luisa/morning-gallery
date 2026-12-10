# Morning Gallery content

Questions, artworks and weekly news for the Morning Gallery art quiz. The app on Hostinger reads these files directly, so changes here go live within a few minutes.

- `content/topics.json`: topics, introductions and questions (each question has a level 1 to 5: Visitor, Regular, Enthusiast, Connoisseur, Curator)
- `content/works.json`: artworks and where their images load from
- `content/news.json`: this week's art news questions (refreshed every morning, rolling 7 days)
- `content/places.json`: photos of museums and galleries. When all four answer options match a name or alias here, the app shows them as pictures.
- `content/cleared.json`: flagged questions that were checked and are fine again. Any player's flag hides a question for everyone straight away; listing its key here with a later date brings it back. Never delete or reorder hand-written questions in topics.json: their keys are their position, so replace a bad one in place instead.
- `index.html` and `manifest.json`: the page itself and its home-screen settings (Luna uploads these to Hostinger; `config.js` with the database settings lives only on Hostinger)
- `app/`: the app's code, styles, fonts and icons (the site on Hostinger loads these, so design changes here also go live without re-uploading)
- `proposals/`: weekly suggestions waiting for Luna's approval

Nothing personal is stored here. Profiles, progress and feedback live in Supabase.

- Questions may have "correct": N (N > 1): the first N options are all right, and players pick all that apply.

- index.html asks GitHub for the newest commit on main and loads `app/app.js` and `app/style.css` for exactly that commit from jsDelivr, so app changes pushed to main go live within minutes with no uploading. Only changes to `index.html`, `manifest.json` or `app/icons/` need a one-off upload to Hostinger.

## How the app should feel (Luna's rules, apply to every change)

- Always ask: how can this be as intuitive, fun and straightforward as possible? Keep wording minimal.
- The "Stretch" label on questions above your level stays (Luna likes it: it makes you feel smart).
- Never explain the app's mechanics on screen (how levels, scoring, review rounds or progress are worked out). The only levelling text is "You're not far from becoming a <next level>." when someone is close.
- Question screen: answers sit just above the Check button and nothing moves when the answer appears. No "Pick N" line or tag on pick-several questions; the button counts down instead.
- Levelling up only happens in the round summary, never mid-round: the question screens keep the same level all the way through. (Preview on Luna's profile only, 25 Nov 2026.)
- Timelines zoom in to the pictures on them. Open-ended movements (marked `fade`) only run about 12 years past the last picture, so dots stay far enough apart to tap; dots from nearly the same year fan out. (Preview on Luna's profile only, 25 Nov 2026.)
- Order questions use the topic's first intro picture when no work is tagged with the movement itself, so every row has a picture.
- Every topic intro has 3 cards, each with its own picture that matches the card (never repeated, never missing). Card 1 says who or what the topic is and what the art is like, so a complete newcomer gets a feel for it; "In the news" comes second.
- Everyone gets the searchable Topics page (sections by kind, What's on). Trial feature, shown only to the admin profile for now: "Swipe to discover" (upright works only, using each work's "hw" = height ÷ width; give new works an "hw" value). Requests from failed searches and from liked artists without their own topic arrive in the weekly feedback as kind "content": treat them as suggestions for new topics, especially artist topics.


## How the pieces depend on each other (read before changing anything shared)
On 7 Dec a speed change (loading the Swipe archive later) made pictures drop out on the Monday screen, which nobody had touched. Before changing any shared piece below, list every place that uses it (grep), check each one, and add a smoke check for any that could break.
- **Works lookup.** `W[id]` holds quiz works (works.json). `WD(id)` holds Swipe works: this week's deck (discover.json) plus every older one (discover-archive.json, ~700KB, loads in the background). Profile pictures, loved works and picks are often older Swipe works, so anything that draws them must `await withArchive()` first, or be redrawn by `archiveArrived()`. Users: Wall, Monday screen, header picture, picture chooser, Loved list, picks, Swipe end screen, Topics "new to play" line.
- **Pictures.** All loading goes through `getPic` (a queue with retries) via `loadImg`, `loadSm` (small) and `loadBig` (question size). Which address to show: `own()` and `bigc()` (our copies in Supabase, from content/thumbs.json), `sm()` (museum thumbnail), `fastSrc()` (whatever this phone already has), `tsrc()`, `bigSrc()`. `hydrate()` fills background pictures and falls back to the museum's picture. Changing any of these affects every picture in the app.
- **What others see of you.** Your progress is saved whole, but the Wall keeps only `wallEntry()` for other players. Anything the Wall or Monday screen needs about someone else (points, picture, `picW`, `picOld`, frame, stats) must be in `wallEntry()`.
- **Last week's pictures.** The Monday screens show the picture each player had last week: changing your picture stores the old one in `picOld` (the first change each week), and `lastPicSt()` picks it. Everything about the current week uses the current picture.
- **Time.** The Wall week runs on London time (`weekKey`, `lastWeekKey`); daily things (tickets, Today, streaks) run on the phone's clock (`today()`).
- **Which topics are where.** `scopeContent()` hides "preview" topics from everyone but Luna. `open_()` keeps "sensitive" topics out of Today, the coffee round and quick fire. `CONFUSE` and `looksLike` stop unfair picture questions.
- **Files the Actions write that the app reads.** The daily picture check writes imagecheck.json (broken pictures are left out of Swipe), trim.json (crops), discover.json and discover-archive.json (Swipe deck), thumbs.json (our copies). A bug there shows up in the app the next morning.
- **Loading the app.** index.html takes the newest commit from GitHub and caches it for 10 minutes, then loads app.js, style.css and content from jsDelivr at that commit.

## Looking at new pictures by eye (weekly task, 7 Dec 2026)
- The picture check only proves a picture loads. Someone has to look at what it shows, and Luna doesn't have time, so the weekly task does it, cheaply: one look at one image.
- Each Sunday: attach the private repo luna-luisa/morning-gallery-sheets (read access) and clone it with --depth 1. Its sheet-NN.jpg files show every works.json picture, 36 per sheet, sorted by id, leaving out ids listed in content/imagecheck.json "broken". Crop out only the works added since last Sunday (git log on content/works.json) into one image with PIL and look at it once.
- Works added today aren't on the sheets yet (they're rebuilt nightly): look at them next Sunday.
- Drop or replace any picture that shows the wrong work, a faint sketch, two works in one image, a frame or thick border, or a person instead of the work. Say in the summary how many you looked at and what you dropped.
- Never copy the sheets into this public repo.

## Before every push: the smoke test (7 Dec 2026)
- Run `python3 tools/smoke.py` before pushing anything that changes app/ or content/. All checks must pass; if one fails, fix it or don't push. It takes about 3 minutes, runs on a throwaway copy with no live data, and needs Playwright (`pip install playwright --break-system-packages && playwright install chromium`).
- It walks through what has been tested and signed off: profile, Today and tickets, a full coffee round using a ticket, quick fire, no topic prefix in topic rounds, the Swipe stack with our own copies, the Loved list (archived works too), the two-week Reminder, sensitive topics, the Monday screen and Wall with everyone's pictures and names, Swipe, and no script errors.
- When a feature goes live for everyone, or a shared piece changes (see "How the pieces depend on each other"), add a check for it in the same push. On 7 Dec the Monday screen showed initials instead of pictures after a speed change; the Monday check now catches that.

## Level-up lessons (weekly task)
Each topic can have `lessons` in content/topics.json: `{"2":[cards],"3":[cards],...}`, keyed by level (2 Regular, 3 onwards). Cards have the same shape as intro cards (`title`, `text`, `art`, an existing works.json id). A lesson is shown once, at the start of the next round on that topic after someone levels up, and can be reopened from the topic page.
- Each week, check progress for topics where players have reached a level with no lesson yet, and write that lesson first (3 cards, going a little deeper than the intro, with historical context). Then fill in the most-played topics.
- Two independent fact checks before publishing, as for everything else.
- Questions you write can carry `notes`: `{"<wrong option>":"one short line about it"}`, shown when a player picks that option.
- Swipe deck: add upright works (`hw` ≥ 1.24, height ÷ width), especially modern ones, with `hw` set.

## Opening pictures
The opening card and the welcome screen use the hand-picked `SPLASH` list in app/app.js. Every picture must look good inside the arch: upright, filling it, with no frames, borders or blank margins showing. Check each new one by eye in the arch shape before adding it.

## Article links
Players tap through to the source on their phones, so every link players see ("source" on news, "url" on What's on, "page" on pictures) must be free to read, with no paywall, sign-up wall, newsletter pop-up or heavy adverts. Use, in order: the organisation's own page (museum, gallery, auction house press release or lot page, fair or Biennale), then the Guardian or BBC News, then Hyperallergic or Artnet News as backups (free articles only, never Artnet News Pro). Never link The Art Newspaper, ARTnews, finestresullarte, The National, FT, NYT, The Times, Telegraph, Substack or other newsletters, blogs, listings sites or aggregators. Facts can still be checked against any reliable source (The Art Newspaper is excellent for that); only the link players see must meet this rule. If no allowed page exists, leave the link out.

## Why a picked picture is wrong
Movement and group topics carry `era` (display name), `from`/`to` (rounded years, checked against Tate's art terms) and `look` (what the movement is known for). When a player picks the wrong picture, the app tags it with its movement and explains, using these fields, whether it was painted before or after the asked movement and what its own movement is known for. Every work that overlaps in time with another movement should have a hand-written `why` in works.json, shown under a wrong pick. It must make sense in that context: one visible clue in the painting and what it marks of its own movement, shaped "<visible clue>: <what it marks of its movement>.", 10 to 20 words, for example "Flat ornament fills the background around the figure: the decorative signature of Vienna 1900." No stories, biography or trivia unless the fact is itself the clue; do not name the movement it might be confused with. Other interesting facts about a painting go in `note`, which the answer screen does not show. Two independent checks, as always. New topics need `era`, `from`, `to` and `look` too, all checked.

## Time-bound intro cards
An intro card about something current must not go stale. The "In the news" card only shows while its topic is featured (and has a story from the last 10 days). Any other card that mentions a show, a date or something "on now" needs an `until` date (YYYY-MM-DD); the app hides it after that day. Keep evergreen cards timeless.

## Publishing rule (Luna, 24 Nov 2026)
- New app features and design changes: mock-up on the design canvas first, then Luna's profile only (topic or item flagged "preview", or an isAdmin() check), then everyone once she is happy.
- New content (topics, questions, comparisons, news): straight to everyone once the fact checks pass and every picture is confirmed to load.

## What's new (Luna, 24 Nov 2026: avoid fatigue)
- The What's new sheet pops up whenever `content/whatsnew.json` gets a new `id`, so change the id only for big-picture things people would be sorry to miss: a new feature, or new artist topics. Not more than once a day.
- One item, two at most. One short line each.
- Never repeat something already announced. Extra comparisons, What's on, fixes and picture swaps are not announced.
- When nothing qualifies, leave the file alone.

## Picture check (GitHub, daily)
A GitHub job (.github/workflows/check-images.yml, tools/check_images.py) opens every picture in works.json each morning and whenever works.json changes, and writes content/imagecheck.json: "broken" lists works whose picture won't load (with the reason), "hw" gives each picture's real height/width. It costs no Claude credits. Scheduled tasks: read content/imagecheck.json first; replace or remove every work listed under "broken" (repoint any card or question that used it), and correct "hw" in works.json where it differs by more than 0.1. After adding works, the check runs by itself within minutes of the push; look at imagecheck.json again before finishing.
Contact sheets: the same job puts small labelled thumbnails of every picture in the private repo luna-luisa/morning-gallery-sheets (replaced each run; never in this public repo or on the website). Attach it with add_repo (read access) and clone it, then look at them. For any picture whose square crop would show a frame, mount, wall or border, set "zoom" (for example 1.08 for a thin frame, 1.3 to 1.8 for a wall view) and "focus" (CSS background-position, for example "50% 50%"); for tall portraits whose face is not near the top, set "focus" to where the face is.

## The Wall (launched to everyone 24 Nov 2026)
- Points are counted quietly for everyone from 24 Nov 2026 (`state.pts`, `state.ptsAll`). Launched to everyone on 24 Nov 2026 with a clean start: points only count from SEASON in app.js (Luna's request, so nobody starts ahead). Luna plays like everyone else: no admin extras on the Wall.
- Rules: coffee round 10, mistake fixed for good 5, another day in a row 3, Swipe round 2. Added for everyone on 25 Nov 2026: 1 point for every 2 extra questions (topic rounds, quick fire, endless; not the coffee round or Spot the difference), Spot the difference 5 the first time on a comparison and 2 each repeat, 5 for each level gained. First picture from a free starter Swipe; change it after a top-3 week or 100 more points; last week's winner chooses a frame.

## Swipe picks and new artists
At the end of a Swipe round players can pick artists to learn more about. The Sunday weekly task reads the picks (only the picks) and adds at most 3 new artist topics a week across picks and feedback, the most-picked first. The topic's `name` must match the picked name exactly; the app then shows that pick as ready to play.

## Margins and mounts
The nightly picture check (tools/trim_deck.py) finds paper margins, mounts and pencil notes on every picture in discover.json and works.json and saves a `crop` box, cached in content/trim.json. New pictures are picked up the night after they're added. Don't write `crop` by hand; a hand-set `zoom` on a work always wins.

## Points bill (live for everyone since 25 Nov 2026)
- Every round summary shows a bill of the points from that round, line by line, with a total and this week's points. Lines: coffee round 10, topic round 5, quick fire round 5, Spot the difference 5 first time then 2, level up 5, mistake fixed for good 5, another day in a row 3.
- On this profile quick fire is a round of 10 questions and the old "1 point for every 2 extra questions" no longer applies. This is now live for everyone, together with levelling in the summary, timeline zoom, the smoother sheet and the new Today screen below. The quick fire summary has one button, "Another quick fire round", plus "Back to today".
- Today screen after the coffee round (live for everyone): "Something new" and "Go deeper" are both blue, because both are topics. Below them is a pink Quick fire card, "A round of 10 random questions", which replaces the "or play any topic" link. The quick fire progress bar at the top fills pink, in tenths.

## Loved list and starter end (live for everyone since 25 Nov 2026)
- One list, "Everything you loved", replaces the separate "Your picks" screen on this profile: the Swipe card on Topics always links to it, rows are ordered ready to play, then Requested, then Learn more, and the status reads Play, Requested (was "Coming soon") or Learn more. First visit only, the top row slides left once to show Remove.
- Starter picture screen: with one like it is already selected, with "Use as my picture", "Show me more first" available whenever there are fewer than 10 likes, "Choose later" at the top, and a line saying other likes are saved in Everything you loved.
- No weekly limit on "Learn more" requests for now (Luna's call): the more requests, the better the sense of which topics are popular. Review at the end of the week.

## Score history (kept quietly, no screen uses it yet)
- Each player's saved progress keeps `pts` (this week: `k` = Monday date, `n` = points), `ptsPrev` (last week only), `ptsAll` (running total since 24 Nov 2026) and, from 25 Nov 2026, `ptsHist`: a list of `{k, n}` for every finished week, added when the player first scores in a later week. Last week's winner is still worked out from `ptsPrev`; past winners could be worked out from every player's `ptsHist` if we build a hall of fame or seasons. Nothing is shown from it yet.

## Questions in mixed rounds
- Luna treats part 1 of the coffee round as a topic round and part 2 as a quick fire. In quick fire and in part 2 of the coffee round, a plain text question that doesn't already name its topic gets the topic in front of it. Never in topic rounds, part 1 of the coffee round or Spot the difference ("Pre-Raphaelites: which was NOT a founding member?"). Topic rounds and picture questions are left as written. When writing questions, name the subject in the question itself where you can.
- After a Spot the difference round the summary lists every topic in the comparison, each with its level.

## Pictures: one loading queue (5 Dec 2026)
- Every picture loads through one queue in app.js (`getPic`): at most 3 at a time from Wikimedia (it refuses bursts) and 5 from other museums, up to three tries, and a failure is never remembered for the whole session. Pictures drawn as backgrounds (thumbnails, the Swipe stack, comparison cards, the Wall) show a soft tile until loaded, then fade in; if one fails, the full-size copy and then `data-alts` are tried (comparison cards pass other pictures from the same side).
- Pictures that loaded are remembered on the phone (`mg:good`). The Swipe stack on Topics uses those first, so it shows at once and still changes each visit, and quietly warms 6 new ones for next time.
- Hosting our own copies of the pictures would be faster still, but many are in copyright, so it needs Luna's decision first.

## Small rules (5 Dec 2026)
- The topic name is put in front of plain questions in mixed rounds, but never on order questions.
- Round summaries have no "Back to today" button (the tab bar does that).
- New picture: your current picture comes first, already chosen; "Keep this one" doesn't use up the change.
- The Swipe card says "new to play" (no number) only when a loved artist has a topic you haven't started.

## Writing questions and news (from player feedback, 5 Dec 2026)
- A news headline or line must name the artist or the work ("Titian self-portrait…", not "Self-portrait…").
- The picture shown with a question or news item must be the work the question is about. If there is no picture of that exact work, show none: a different work by the same artist (the Titian story showed Venus of Urbino) or an unrelated one (McQueen's Year 3 showed Portrait as an Escapologist) confuses people. For hand-written questions set `"reveal": "none"` to stop the app picking one.
- Wrong answers must be clearly wrong. A work that looks like another movement without belonging to it gets `"looksLike": ["<topic id>"]` in works.json (Bacon's Three Studies: Surrealism), and is then never used as a wrong answer for that topic.
- Order questions only use movements that started at least 20 years apart (`orderFair` in app.js).
- Quick fire: no two questions of the same kind on one topic in a round, never the same topic twice running, and about a third from today's topic.
- Afrofuturism (5 Dec 2026): now has its own works by Ellen Gallagher and Larry Achiampong, plus three questions about them. When adding more, prefer artists other than Wangechi Mutu.

## The new week, the Wall and levels (live for everyone since 5 Dec 2026)
- Monday screens: on the first visit of a new week (`state.weekSeen`), last week's winner sees "You won the week" (choose a frame, choose a new picture), 2nd and 3rd see "You came second/third" with the top 3 (choose a new picture), everyone else sees "A new week" with the top 3 and their own place. Nothing shows if nobody played last week. On Luna's profile the Wall has "Preview the Monday screens".
- The Wall folds everyone on 0 this week into one line ("4 haven't played yet this week"); one tap shows everyone.
- Topic rows have a thin line under the level dots that fills towards the next level (70% questions right, 30% days played).
- Easy-to-confuse works (so far: Bacon's Three Studies for Surrealism, Fuseli's Nightmare for Surrealism, Turner's Rain, Steam and Speed, Norham Castle and Snow Storm for Impressionism): works with `looksLike` stay in as answer options on Luna's profile, and the answer panel explains them from the work's `confuse` text ("Easy to mix up" when you fall for it, "Well spotted" when you don't), with a small picture of the work. Write `confuse` so it names the artist in its first words (it is shown on its own). Only use this where art history clearly says the work is not part of the movement; where it genuinely is (Abstract Expressionism is abstract art), add the pair to CONFUSE instead so it's never a wrong answer. Live for everyone since 5 Dec 2026.
- Monday screens (updated): the winner and the top 3 both see the top 3 hung on a lit wall (each drops in on its hook, 3rd, 2nd, then the winner), with sticker-style 1st/2nd/3rd tags (blue, pink, black), a pink "You" sticker on your own picture, and a cool, faint light behind them. "A new week" (not in the top 3) shows last week's top 3 smaller and calm, with your own place in a blue row underneath, so it never looks like you won. In the preview you're placed into the podium so you can see your sticker. Winner frames now include Baroque gold, Museum green, Neon, Pop and Mondrian.
- Time zones (5 Dec 2026): the Wall's week (`weekKey`, `lastWeekKey`, "days left") runs on London time for everyone, so a player in Sydney or New York is always in the same week as everyone else. Daily things (coffee round, streak, and the planned daily tickets) follow each phone's own clock, so they refill at the player's own midnight.

## Tickets and the Monday flow (live for everyone since 5 Dec 2026)
- Tickets: three a day on the phone's own clock (`state.tix`). Every round (coffee, topic, quick fire, Spot the difference) uses one and earns full points; with none left a round earns 1. A round with no mistakes that used a ticket adds "Clean sweep" +3. Three ticket stubs sit top right on Today; tapping them, or finishing the first coffee round, shows "Play as much as you like". Cards on Today show what they're worth (+5, or +1 when the tickets are gone). Playing is never blocked.
- Monday flow: on the first open of a new week (London time) the Monday screen comes before Today. "Later" or closing keeps the prize: one quiet line at the top of the Wall with a place sticker ("You won last week. Choose a frame or a new picture.", as text links) and a small close (×) that keeps things as they are and a pink dot on the Wall tab until it's used or the week ends.
- Ties (Luna's profile first, 5 Dec 2026): equal points share a place on the Wall ("You're joint first", both shown as 1). Last week's places work the same way: everyone tied for first wears a frame, and everyone placed 1st to 3rd (shared places included) can choose a new picture. The Monday podium shows three pictures.
- Monday screen: 2nd and 3rd get "Later" too. The Wall card has "Keep my picture" (or "Keep it as it is" for the winner) to close it. In the Monday preview, "Later" shows the Wall card and the tab dot.
- Tickets are outlined with a perforation (not filled black); used ones fade to a dashed outline. They line up with the MORNING line of the logo.
- Your picture's options (Luna's profile first): "New picture" and "Frame" sit as small links under your points on the Wall whenever you're allowed them, so closing the prize line never hides them. They replace the two buttons at the bottom of the Wall.

## Live for everyone, 5 Dec 2026 evening
- Monday screens, the waiting prize line, New picture and Frame links, the Wall folding players on 0, the level line, tickets with clean sweep, joint places and easy-to-confuse callouts. Only "Preview the Monday screens" stays on Luna's profile. On the first open after this went live, the current week counts as seen, so everyone's first Monday screen comes on Monday 7 December.
- Starter round: two free rounds in all (one reroll). After that, "Choose your picture" on the Wall picks from Everything you loved.
- What's new announced tickets and Monday winners (id 2026-12-05-tickets).

## Pictures stay put (5 Dec 2026)
- The Swipe deck is rebuilt every Monday, and players' chosen pictures and loved works pointed at deck works, so they vanished when a work left the deck (lu lost her Bronzino). Works that leave the deck now go into content/discover-archive.json (tools/build_discover.py does it each rebuild, and the archive was backfilled from the deck's git history). The app looks there too, and keeps a copy of the chosen picture in the player's own data (`picW`).
- Changing your picture: only after a top-3 week (the "100 more points" rule is gone, Luna's call).
- Tickets: coffee, topic, quick fire and Spot the difference rounds use one; Swipe rounds never do.

## Showing an artist's range (6 Dec 2026)
- The app remembers which works each player has seen in the last 14 days (`state.seenArt`). Picture questions, wrong options, answer pictures and question choice all prefer works not seen recently, so one famous work (Fountain) doesn't come back every time. This only helps where a topic has enough works: aim for at least 8 per movement (4+ artists) and 6 per artist topic.
- More works per movement (6 Dec 2026): 26 works added to Dada, Fauvism, Abstract Expressionism, Rococo, Vienna 1900, the YBAs and Bloomsbury, chosen with tools/find_works.py (run "Find works for artists" in Actions with names separated by |; it checks Cleveland, the Met and Tate's collection data, measures each picture and writes tools/candidates.json). After adding works, look at them on the contact sheets in the private sheets repo (alphabetical by id) before calling it done: a faint sketch or two paintings in one image should be dropped. Next: artist topics up to 6 works each, after Luna's go-ahead.

## Our own small copies (6 Dec 2026)
- Only pictures that must load fast get a copy: everyone's Wall picture, everything anyone loved in Swipe (last 150 each), comparison cards, topic thumbnails, and 24 Swipe deck pictures that change each Monday. 480px, JPEG.
- Made by tools/make_thumbs.py in the daily picture check. Stored in the Supabase storage bucket "thumbs" (public; the script creates it if missing). Needs the SUPABASE_SERVICE_KEY secret; the project address is read from the live config.js.
- Question pictures: every work in content/works.json also gets a 1000px copy ("big" in thumbs.json), so a busy museum can't slow a round. The app falls back to the museum's picture.
- content/thumbs.json maps each original address to its copy. The app uses the copy first and falls back to the museum's picture if the copy fails.
- The picture check only confirms pictures load and measures them. It does not judge what they show: Claude looks at new works on the contact sheets in the private sheets repo before calling them done.

- When a question is about a work we have no free picture of, the reveal can show another work, but the explanation must say so in one short line, so the picture never looks like the work the question named.

## Back after a while (6 Dec 2026, live for everyone)
- If you last played a topic 14 days ago or more, it starts with its introduction again, labelled "Reminder", with Skip in place of Close. On Today the card says "A quick reminder, then N questions." Same from the Topics list.
- The Swipe stack on Topics shows works that have our own small copy first (already loaded ones first of all), and the first 8 copies are loaded quietly when the deck loads.

## 9 Dec 2026
- Topic rounds: at most one picture-set question ("Which of these are by...", odd one out) per round, and no two questions sharing two or more pictures (`topicSet`).
- A broken picture in Spot the difference is swapped for another work by the same artist or topic (`alive()`).
- What's on and the "where do you live" question are switched off (`NEARBY = false`). The daily task should skip What's on until it's back.
- Every quiz picture gets a small copy too (make_thumbs.py, about 9 MB, approved 9 Dec), so answer tiles load from our storage.
- Everything you loved: one row per artist (the latest love), and an artist whose topic you've played leaves the list.
- Picture crops: the nightly check only trims edges that look like paper or a mount (nearly grey). A coloured edge is part of the painting and is never cropped (9 Dec, after Nicola Tyson's Swimmer lost its sides).
- A framed picture is shown whole, in its own shape (`fxFit`), not cut to the usual 4:5 box.
- Frames (live for everyone, 9 Dec 2026): only last week's winner picks a frame, from the eight extravagant frames in app/frames (`FX`, `.fx-*` in style.css). No frame until they choose one (`fxOf`, `champFrame`); a chosen frame stays. The old flat frames are gone. Luna's preview links (Monday screens, Try the new frames) are removed.

## Who the app shows (Luna, 9 Dec 2026)
- Diversity matters a lot to Luna. Across news, topics, questions and the Swipe deck, make sure everyone is fairly included: women, men, trans and non-binary artists, and artists from every part of the world, not mostly Western male painters. Aim for fair inclusion, not quotas or over-representing any group.
- Modern and contemporary art, including work still in copyright, must be strongly represented: use the museums' own images (Tate, gallery and auction-house pages), as before.
- Anything that adds storage, new paid services or large one-off jobs needs Luna's approval first.

## Picture shapes (Luna, 10 Dec 2026)
- Very long or wide works don't show well. Answer tiles are about 4:5, so a work only goes into a picture tile if its height/width is between 0.6 and 1.9 (`tileOK`). A work outside 0.35 to 2.6 (a long scroll, a frieze, a panorama) is left out of the quiz altogether (`extreme`).
- When adding works (weekly task, find-works, new topics), prefer upright or near-square pictures, and never use one outside 0.35 to 2.6. Intro cards need a work that reads well at phone width: nothing wider than about 2:1.
