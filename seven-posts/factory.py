#!/usr/bin/env python3
"""Seven Posts: find photo posts that travelled, turn HTML slides into images, check them, build the review page.

  factory.py hits "sourdough" [--reach 50] [--days 365]   small accounts whose photo posts beat their following
  factory.py hit <slug> --look <out.png>                  the words on every slide of one, and a picture of them all
  factory.py photo <out.jpg> "<prompt>" [--shape 4:5]     one generated photo (needs OPENROUTER_API_KEY)
  factory.py look <out.png> <post folder> [...]           slides on one picture in seconds, while you work
  factory.py render <set folder> [post ...]               slides to PNG, checks, sheet.png, preview.html

Python 3.9+ and Chrome, Edge or Chromium. No packages to install. It never posts anything.
"""
import argparse, base64, html, json, os, re, shutil, subprocess, sys, tempfile, time
import urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

W, H = 1080, 1350          # 4:5, the tallest shape Instagram, LinkedIn and X all show whole
EDGE = 48                  # keep words this far from every edge
SMALL = 30                 # anything smaller can't be read on a phone
LIBRARY = "https://www.ugcformats.com/api/formats"
IMAGE_MODEL = os.environ.get("SEVEN_POSTS_IMAGE_MODEL", "meta/muse-image-2")


def die(message):
    sys.exit(f"seven-posts: {message}")


# ---------------------------------------------------------------- finding hits

def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "seven-posts-skill", "Accept": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=40) as reply:
                return json.load(reply)
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 2:
                die(f"the library answered HTTP {e.code}")
            wait = e.headers.get("Retry-After") or "30"
            wait = min(int(wait), 65) if wait.isdigit() else 30
            print(f"The library asks for a pause. Waiting {wait} seconds.", flush=True)
            time.sleep(wait)
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            die(f"could not reach the library: {e}")


def short(n):
    if n is None:
        return "?"
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}K" if n >= 1e4 else f"{n:,}"


def hits(a):
    query = dict(q=a.query, type="carousel", reach=a.reach, posted=a.days, sort="reach", limit=24)
    if a.language:
        query["language"] = a.language
    found = fetch(LIBRARY + "?" + urllib.parse.urlencode(query))
    print(f"{found['count']} photo posts match \"{a.query}\" at {a.reach}x their followers or more.\n")
    for f in found["formats"][: a.limit]:
        s = f.get("source") or {}
        st, r = s.get("stats") or {}, s.get("rates") or {}
        print(f"{short(f.get('views'))} views from {short(s.get('followers'))} followers"
              f" · {short(st.get('saves'))} saves · {short(st.get('shares'))} shares · {f.get('slideCount') or '?'} slides · {(f.get('publishedAt') or '')[:10]}"
              + (f" · tagged {s['partnerTag']}" if s.get("partnerTag") else ""))
        print(f"  @{s.get('creatorHandle')}: {' '.join((f.get('openingLine') or f.get('title') or '').split())[:140]}")
        print(f"  {s.get('url')}\n  slug: {f['slug']}\n")
    if not found["formats"]:
        print("Nothing. Try a plainer word, a neighbouring topic your buyers care about, or --reach 10.")


def hit(a):
    f = fetch(f"{LIBRARY}/{urllib.parse.quote(a.slug)}")
    f = f.get("format") or f
    s = f.get("source") or {}
    print(f"{f.get('title')}\n{s.get('url')}\n{short(f.get('views'))} views, {short(s.get('followers'))} followers\nCaption: {s.get('caption')}\n")
    for i, slide in enumerate(s.get("slideText") or [], 1):
        text = slide if isinstance(slide, str) else slide.get("text") if isinstance(slide, dict) else str(slide)
        print(f"Slide {i}: {' / '.join((text or '(no words)').split(chr(10)))}")
    pictures = [x.get("url") if isinstance(x, dict) else x for x in (f.get("media") or {}).get("slides") or []][:12]
    if a.look and pictures:
        out = Path(a.look).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        cols, rows = min(4, len(pictures)), -(-len(pictures) // 4)
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "look.html"
            page.write_text(f"<!doctype html><style>body{{margin:0;padding:12px;background:#777;display:grid;grid-template-columns:repeat({cols},360px);gap:12px}}img{{width:360px;height:480px;object-fit:contain}}</style>"
                            + "".join(f'<img src="{html.escape(u)}">' for u in pictures), encoding="utf-8")
            chrome(page, f"--screenshot={out}", size=(cols * 372 + 12, rows * 492 + 12))
        print(f"\nLook at {out} to see how it was built. Don't reuse the pictures or the words.")


# ---------------------------------------------------------------- photos

def photo(a):
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        die("OPENROUTER_API_KEY is not set. Use your own photos, or a design with no photo. Both are free.")
    out = Path(a.out)
    if out.exists():
        die(f"{out} exists. Pick a new name, so nothing is paid for twice by accident.")
    body = {"model": IMAGE_MODEL, "prompt": a.prompt, "aspect_ratio": a.shape, "output_format": "jpeg", "n": 1}
    request = urllib.request.Request("https://openrouter.ai/api/v1/images", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=180) as reply:
            answer = json.load(reply)
    except urllib.error.HTTPError as e:
        die(f"the image model answered HTTP {e.code}: {e.read().decode(errors='replace').replace(key, '[key]')[:200]}")
    except (urllib.error.URLError, TimeoutError) as e:
        die(f"no answer from the image model ({e}). It may still have been billed: check openrouter.ai/activity before trying again.")
    data = (answer.get("data") or [{}])[0].get("b64_json")
    if not data:
        die("the image model sent no picture")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(base64.b64decode(data))
    cost = (answer.get("usage") or {}).get("cost")
    Path(f"{out}.receipt.json").write_text(json.dumps({"model": IMAGE_MODEL, "prompt": a.prompt, "cost_usd": cost}, indent=1), encoding="utf-8")
    print(f"{out} · " + ("no price came back" if cost is None else f"${cost:.4f}"))


# ---------------------------------------------------------------- rendering

def browser():
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    apps = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium", "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"]
    for root in filter(None, map(os.environ.get, ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"))):
        apps += [rf"{root}\Google\Chrome\Application\chrome.exe", rf"{root}\Microsoft\Edge\Application\msedge.exe"]
    for app in apps:
        if Path(app).exists():
            return app
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        if shutil.which(name):
            return shutil.which(name)
    die("no Chrome, Edge or Chromium found. Install one, or set CHROME to its path.")


def chrome(page, *flags, size=(W, H)):
    """Run the browser once. A screenshot that doesn't arrive is an error, never last time's picture."""
    shot = next((Path(f.split("=", 1)[1]) for f in flags if f.startswith("--screenshot=")), None)
    if shot and shot.exists():
        shot.unlink()
    profile = tempfile.mkdtemp()
    try:
        try:
            done = subprocess.run([browser(), "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars", "--force-device-scale-factor=1",
                                   "--allow-file-access-from-files", f"--user-data-dir={profile}", f"--window-size={size[0]},{size[1]}",
                                   "--virtual-time-budget=9000", *flags, Path(page).resolve().as_uri()], capture_output=True, timeout=90)
        except subprocess.TimeoutExpired:
            die(f"the browser gave no answer on {page}")
        if shot and not (shot.exists() and shot.stat().st_size):
            die(f"the browser made no picture of {page}: {done.stderr.decode('utf-8', 'replace').strip()[-300:]}")
        return done.stdout
    finally:
        shutil.rmtree(profile, ignore_errors=True)   # Windows can still hold a file for a moment


# Runs inside the slide and reports what a reader would trip over. It measures the ink of each word, because
# the line box of a tight headline is much taller than its letters.
MEASURE = r"""
<script>addEventListener('load',()=>document.fonts.ready.then(()=>{
 const W=%d,H=%d,EDGE=%d,SMALL=%d,bad=[],texts=[],pen=document.createElement('canvas').getContext('2d')
 const seen=e=>{for(;e&&e.nodeType===1;e=e.parentElement){const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'||+s.opacity===0)return false}return true}
 const rgb=c=>{const m=(c.match(/[\d.]+/g)||[]).map(Number);return c.startsWith('rgb')?[m[0],m[1],m[2],m[3]===undefined?1:m[3]]:null}
 const lum=c=>{const f=v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4;return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])}
 const inkOf=(n,s)=>{
  pen.font=[s.fontStyle,s.fontWeight,s.fontSize,s.fontFamily].join(' ')
  return [...n.textContent.matchAll(/\S+/g)].map(m=>{
   const r=document.createRange();r.setStart(n,m.index);r.setEnd(n,m.index+m[0].length)
   const b=r.getBoundingClientRect(),t=s.textTransform==='uppercase'?m[0].toUpperCase():s.textTransform==='lowercase'?m[0].toLowerCase():m[0],k=pen.measureText(t)
   const box=k.fontBoundingBoxAscent+k.fontBoundingBoxDescent,scale=box?Math.min(1,b.height/box):1
   return {left:b.left,right:b.right,top:b.top+(k.fontBoundingBoxAscent-k.actualBoundingBoxAscent)*scale,bottom:b.bottom-(k.fontBoundingBoxDescent-k.actualBoundingBoxDescent)*scale}
  }).filter(b=>b.right>b.left&&b.bottom>b.top)}
 // The first solid thing under a word. null when it's a photo, a gradient or see-through: only eyes can judge those.
 const under=(e,b)=>{
  const stack=document.elementsFromPoint(Math.min(W-1,Math.max(0,(b.left+b.right)/2)),Math.min(H-1,Math.max(0,(b.top+b.bottom)/2)))
  const from=stack.indexOf(e);if(from<0)return null
  for(const x of stack.slice(from)){
   if(['IMG','VIDEO','CANVAS'].includes(x.tagName))return null
   const o=getComputedStyle(x)
   if(x instanceof SVGGeometryElement){const c=rgb(o.fill);if(o.fill==='none')continue;return c&&c[3]===1&&+o.fillOpacity===1?c:null}
   if(x instanceof SVGElement&&x!==e&&x.tagName!=='svg')continue
   if(o.backgroundImage!=='none')return null
   const c=rgb(o.backgroundColor);if(c&&c[3]===1)return c;if(c&&c[3]>0)return null}
  return null}
 // Paper laid over paper is a choice, not a collision: skip words with something solid between them.
 const solid=x=>{const o=getComputedStyle(x),c=rgb(o.backgroundColor);return x.tagName==='IMG'||o.backgroundImage!=='none'||(c&&c[3]===1)||(x instanceof SVGGeometryElement&&o.fill!=='none')}
 const between=(p,q,i,j)=>{
  const stack=document.elementsFromPoint((Math.max(i.left,j.left)+Math.min(i.right,j.right))/2,(Math.max(i.top,j.top)+Math.min(i.bottom,j.bottom))/2),a=stack.indexOf(p),b=stack.indexOf(q)
  if(p===q)return false;if(a<0||b<0)return true
  return stack.slice(Math.min(a,b),Math.max(a,b)).some(x=>!x.contains(stack[Math.max(a,b)])&&solid(x))}
 const walk=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n,count=0
 while(n=walk.nextNode()){
  const t=n.textContent.trim(),e=n.parentElement;if(!t||['SCRIPT','STYLE','TITLE'].includes(e.tagName)||!seen(e))continue
  const s=getComputedStyle(e),size=parseFloat(s.fontSize),ink=inkOf(n,s);if(!ink.length)continue
  const b={left:Math.min(...ink.map(i=>i.left)),right:Math.max(...ink.map(i=>i.right)),top:Math.min(...ink.map(i=>i.top)),bottom:Math.max(...ink.map(i=>i.bottom))}
  const name='"'+t.replace(/\s+/g,' ').slice(0,40)+'"',decor=!!e.closest('[data-decor]')
  if(!decor){
   count+=t.split(/\s+/).length
   const over=[['left',EDGE-b.left],['top',EDGE-b.top],['right',b.right-W+EDGE],['bottom',b.bottom-H+EDGE]].filter(o=>o[1]>2)
   if(over.length)bad.push(name+' is too close to the edge or cut off: '+over.map(o=>o[0]+' by '+Math.round(o[1])+'px').join(', '))
   if(size<SMALL)bad.push(name+' is '+Math.round(size)+'px. Under '+SMALL+' is unreadable on a phone')
   for(let p=e;p&&p!==document.body;p=p.parentElement){const o=getComputedStyle(p),q=p.getBoundingClientRect();if(o.overflow!=='visible'&&(b.right>q.right+2||b.bottom>q.bottom+2||b.top<q.top-2||b.left<q.left-2)){bad.push(name+' is clipped by its box');break}}
   const c=rgb(e instanceof SVGElement?s.fill:s.color),bg=under(e,ink[0])
   if(bg&&c&&c[3]===1){const a=lum(c),d=lum(bg),k=(Math.max(a,d)+.05)/(Math.min(a,d)+.05);if(k<3)bad.push(name+' is hard to read: contrast '+k.toFixed(1)+' to 1, aim for 4.5')}
  }
  for(const o of texts)if(!(decor&&o.decor)&&ink.some(i=>o.ink.some(j=>Math.min(i.right,j.right)-Math.max(i.left,j.left)>6&&Math.min(i.bottom,j.bottom)-Math.max(i.top,j.top)>Math.min(size,o.size)*.15&&!between(e,o.e,i,j))))bad.push(name+' sits on top of '+o.name)
  texts.push({e,ink,name,size,decor,s})
 }
 for(const i of document.images)if(!i.naturalWidth)bad.push('photo missing: '+i.getAttribute('src'))
 const top=texts.filter(t=>!t.decor).sort((a,b)=>b.size-a.size)[0],first=top?top.s.fontFamily.split(',')[0].replace(/["']/g,'').trim():''
 const probe=f=>{const s=document.createElement('span');s.textContent='mmmWWWiii&@Qg019';s.style.cssText='position:absolute;font-size:90px;white-space:nowrap;font-weight:'+top.s.fontWeight+';font-style:'+top.s.fontStyle+';font-stretch:'+top.s.fontStretch+';font-family:'+f;document.body.append(s);const w=s.getBoundingClientRect().width;s.remove();return w}
 if(first&&!/^(serif|sans-serif|monospace|system-ui|cursive|ui-|-apple)/.test(first)&&probe('"'+first+'",monospace')!==probe('"'+first+'",serif'))bad.push('the font "'+first+'" did not load')
 const ground=[document.body,document.documentElement].map(x=>getComputedStyle(x).backgroundColor).find(c=>rgb(c)&&rgb(c)[3]>0)||'none'
 const cover=[...document.images].find(i=>{const q=i.getBoundingClientRect();return q.width*q.height>W*H*.5})
 const o=document.createElement('pre');o.id='seven-report';o.textContent=JSON.stringify({bad:[...new Set(bad)],font:first,ground:cover?'photo':ground,photos:[...document.images].map(i=>i.src),words:count});document.body.append(o)
}))</script>
""" % (W, H, EDGE, SMALL)


def numbered(folder):
    return sorted((f for f in Path(folder).glob("*.html") if f.stem.isdigit()), key=lambda f: int(f.stem))


def draw(slide):
    """One slide: a picture of the real file, and a measurement of a copy beside it."""
    png = slide.with_suffix(".png")
    png.unlink(missing_ok=True)
    chrome(slide, f"--screenshot={png.resolve()}")
    if not png.exists():
        die(f"the browser made no picture of {slide}")
    copy = slide.with_name(f".measure-{slide.name}")
    try:
        copy.write_text(slide.read_text(encoding="utf-8") + MEASURE, encoding="utf-8")
        dom = chrome(copy, "--dump-dom").decode("utf-8", "replace")
    finally:
        copy.unlink(missing_ok=True)
    m = re.search(r'<pre id="seven-report">(.*?)</pre>', dom, re.S)
    return slide, json.loads(html.unescape(m[1])) if m else {"bad": ["could not be measured"], "font": "", "ground": "", "photos": [], "words": 0}


def look(a):
    """Slides on one picture in a few seconds, for looking while you work. It checks nothing."""
    rows = []
    for name in a.posts:
        folder = Path(name).resolve()
        found = numbered(folder) if folder.is_dir() else [folder]
        if not found or not found[0].is_file():
            die(f"no slides in {name}")
        rows.append(found)
    w, h, gap = int(W * a.scale), int(H * a.scale), 12
    cells = "".join(f'<iframe src="{html.escape(f.as_uri())}" style="left:{gap + x * (w + gap)}px;top:{gap + y * (h + gap)}px"></iframe>' for y, row in enumerate(rows) for x, f in enumerate(row))
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "look.html"
        page.write_text(f"<!doctype html><style>body{{margin:0;background:#888}}iframe{{position:absolute;border:0;width:{W}px;height:{H}px;transform:scale({a.scale});transform-origin:0 0}}</style>{cells}", encoding="utf-8")
        chrome(page, f"--screenshot={out}", size=(gap + max(map(len, rows)) * (w + gap), gap + len(rows) * (h + gap)))
    print(f"Look at {out}")


def render(a):
    root = Path(a.folder)
    listing = root / "set.json"
    if not listing.exists():
        die(f"{listing} is missing. SKILL.md shows what goes in it.")
    try:
        posts = json.loads(listing.read_text(encoding="utf-8"))
    except ValueError as e:
        die(f"{listing} is not valid JSON: {e}")
    unknown = set(a.posts) - {p["id"] for p in posts}
    if unknown:
        die(f"no such post: {', '.join(sorted(unknown))}")
    slides = {p["id"]: numbered(root / p["id"]) for p in posts}
    empty = [i for i, s in slides.items() if not s]
    if empty:
        die(f"no slides yet for: {', '.join(empty)} (expected 1.html, 2.html ...)")
    looks = root / "looks.json"
    known = json.loads(looks.read_text(encoding="utf-8")) if looks.exists() else {}

    def stale(p):   # never drawn, or edited since
        return p["id"] not in known or any(not s.with_suffix(".png").exists() or s.stat().st_mtime > s.with_suffix(".png").stat().st_mtime for s in slides[p["id"]])
    todo = [s for p in posts for s in slides[p["id"]] if not a.posts or p["id"] in a.posts or stale(p)]
    print(f"Drawing {len(todo)} slides, about two seconds each.", flush=True)
    measured = {}
    with ThreadPoolExecutor(4) as pool:
        for slide, report in pool.map(draw, todo):
            measured[slide] = report
            print(f"  {len(measured)}/{len(todo)}  {slide.parent.name}/{slide.stem}", flush=True)

    problems = []
    for p in posts:
        mine = [measured[s] for s in slides[p["id"]] if s in measured]
        if mine:
            faults = [f"{p['id']}/{s.stem}: {b}" for s in slides[p["id"]] for b in measured[s]["bad"]]
            if mine[0]["words"] > 16:
                faults.append(f"{p['id']}/1: the first slide has {mine[0]['words']} words. Twelve is plenty for a thumb that's moving")
            known[p["id"]] = {"faults": faults, "font": mine[0]["font"], "ground": mine[0]["ground"], "photos": sorted({x for m in mine for x in m["photos"]})}
        problems += known[p["id"]].get("faults", [])
        for field in ("format", "caption", "reader"):
            if not p.get(field):
                problems.append(f"{p['id']}: set.json needs \"{field}\"")
        c = p.get("copies") or {}
        if not p.get("bet") and not (str(c.get("url", "")).startswith("https://") and c.get("views")):
            problems.append(f"{p['id']}: name the hit it copies (url and views), or say why it's a bet")
    if sum(bool(p.get("bet")) for p in posts) > 2:
        problems.append("more than two bets. The rest should copy something that already worked")
    known = {p["id"]: known[p["id"]] for p in posts if p["id"] in known}
    looks.write_text(json.dumps(known, indent=1), encoding="utf-8")
    ids = list(known)
    for i, one in enumerate(ids):
        for two in ids[i + 1:]:
            x, y = known[one], known[two]
            if x["font"] and x["font"] == y["font"]:
                problems.append(f"{one} and {two} share the headline font {x['font']}. They'll look like one post")
            if x["ground"] == y["ground"] and x["ground"] != "photo":
                problems.append(f"{one} and {two} open on the same background colour")
            if set(x["photos"]) & set(y["photos"]):
                problems.append(f"{one} and {two} use the same photo")
    formats = [p.get("format") for p in posts]
    problems += [f"\"{f}\" is used {formats.count(f)} times" for f in sorted({f for f in formats if f and formats.count(f) > 1})]

    sheet(root, posts, slides)
    preview(root, posts, slides)
    paid = {f.resolve() for f in root.rglob("*.receipt.json")}
    for look in known.values():
        for uri in look["photos"]:
            if uri.startswith("file:"):
                paid.add(Path(urllib.request.url2pathname(urllib.parse.urlparse(uri).path) + ".receipt.json").resolve())
    receipts = [json.loads(f.read_text(encoding="utf-8")).get("cost_usd") for f in sorted(paid) if f.exists()]
    print(f"{len(posts)} posts, {sum(map(len, slides.values()))} slides. Photos bought: {len(receipts)}, ${sum(c or 0 for c in receipts):.2f}"
          + (f" ({receipts.count(None)} without a price)" if None in receipts else ""))
    print(f"Look at:  {(root / 'sheet.png').resolve()}\nReview:   {(root / 'preview.html').resolve()}")
    if problems:
        print(f"\n{len(problems)} to fix:")
        for x in problems:
            print(" -", x)
        sys.exit(1)
    print("\nEvery check passed. Checks can't see taste: look at the sheet.")


def sheet(root, posts, slides):
    """Every first slide on one picture. If two could be the same post, one of them has to change."""
    cols, w = 4, 420
    rows = -(-len(posts) // cols)
    cells = "".join(f'<img src="{html.escape(slides[p["id"]][0].with_suffix(".png").relative_to(root).as_posix())}">' for p in posts)
    page = root / ".sheet.html"
    page.write_text(f"<!doctype html><style>body{{margin:0;padding:20px;background:#fff;display:grid;grid-template-columns:repeat({cols},{w}px);gap:20px}}img{{width:{w}px;height:{w * H // W}px;display:block}}</style>{cells}", encoding="utf-8")
    chrome(page, f"--screenshot={(root / 'sheet.png').resolve()}", size=(cols * w + (cols + 1) * 20, rows * (w * H // W) + (rows + 1) * 20))
    page.unlink()


def preview(root, posts, slides):
    e, out = html.escape, []
    for n, p in enumerate(posts, 1):
        c = p.get("copies") or {}
        source = (f'Built like <a href="{e(str(c["url"]))}">this post</a>: {e(short(c.get("views")))} views' + (f' from {e(short(c["followers"]))} followers' if c.get("followers") else "")
                  if str(c.get("url", "")).startswith("https://") else f'A bet: {e(str(p.get("bet", "")))}')
        images = "".join(f'<img src="{e(s.with_suffix(".png").relative_to(root).as_posix())}" alt="Post {n}, slide {i}">' for i, s in enumerate(slides[p["id"]], 1))
        out.append(f'<section><h2><b>{n}</b> {e(p.get("format", ""))}</h2><p class=src>{source}</p><div class=row>{images}</div>'
                   f'<p class=cap>{e(p.get("caption", ""))}</p><button>Copy caption</button></section>')
    (root / "preview.html").write_text("""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Your next posts</title>
<style>body{margin:0;background:#f3f3f1;color:#181818;font:17px/1.5 system-ui,sans-serif}main{max-width:1160px;margin:auto;padding:32px 20px 80px}h1{font-size:34px;letter-spacing:-.02em;margin:0 0 6px}
section{background:#fff;border-radius:16px;padding:22px;margin-top:22px}h2{font-size:20px;margin:0}h2 b{display:inline-block;min-width:30px}.src{margin:2px 0 16px;color:#666;font-size:15px}.src a{color:inherit}
.row{display:flex;gap:12px;overflow-x:auto;scroll-snap-type:x proximity;padding-bottom:8px}.row img{height:400px;border-radius:8px;box-shadow:0 0 0 1px #0002;scroll-snap-align:start}.cap{white-space:pre-wrap;margin:14px 0 12px;max-width:44em}
button{font:inherit;font-size:15px;border:1px solid #ccc;background:#fff;border-radius:8px;padding:6px 14px;cursor:pointer}code{background:#e6e6e2;border-radius:5px;padding:2px 7px}</style>
<main><h1>Your next posts</h1><p>Swipe each one, then answer in the chat in one line. <code>Yes 1, 3, 5. No 2, too salesy. Redo 4, shorter.</code></p>""" + "".join(out) +
        """</main><script>document.querySelectorAll('button').forEach(b=>b.onclick=()=>{const c=b.previousElementSibling;const pick=()=>getSelection().selectAllChildren(c);navigator.clipboard?navigator.clipboard.writeText(c.textContent).then(()=>b.textContent='Copied',pick):pick()})</script>""", encoding="utf-8")


def main():
    for stream in (sys.stdout, sys.stderr):   # Windows pipes choke on emoji otherwise
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="command", required=True)
    c = s.add_parser("hits"); c.add_argument("query"); c.add_argument("--reach", type=int, default=50); c.add_argument("--days", type=int, default=365)
    c.add_argument("--language", default="en"); c.add_argument("--limit", type=int, default=12); c.set_defaults(run=hits)
    c = s.add_parser("hit"); c.add_argument("slug"); c.add_argument("--look"); c.set_defaults(run=hit)
    c = s.add_parser("photo"); c.add_argument("out"); c.add_argument("prompt"); c.add_argument("--shape", default="4:5"); c.set_defaults(run=photo)
    c = s.add_parser("look"); c.add_argument("out"); c.add_argument("posts", nargs="+"); c.add_argument("--scale", type=float, default=0.4); c.set_defaults(run=look)
    c = s.add_parser("render"); c.add_argument("folder"); c.add_argument("posts", nargs="*"); c.set_defaults(run=render)
    a = p.parse_args()
    a.run(a)


if __name__ == "__main__":
    main()
