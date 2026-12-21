"""Zapiqo Social Automation - makes Zapiqo reels and posts them to the Facebook Page + Instagram by itself.

Runs on GitHub Actions (laptop and Claude Code can be off). Commands:
  python zs.py make [story|poster|auto]   make ONE reel, check it, put it in stock (GitHub release "stock")
  python zs.py stock                      top the stock up (STOCK_TARGET reels of each kind), max MAKE_PER_RUN per run
  python zs.py publish [story|poster]     post the oldest reel of that kind (FB reel + IG reel + FB/IG story)
  python zs.py local [story|poster]       make one reel into ./output/preview only (no stock, no posting) - for previews
Settings come from environment variables (GitHub secrets / .env): see README.md.
"""
import datetime, glob, json, os, random, re, shutil, subprocess, sys, time, traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from adstudio import common as C, pipeline as P   # noqa: E402

STATE = os.path.join(ROOT, "state")
OUT = os.path.join(ROOT, "output")
os.makedirs(STATE, exist_ok=True); os.makedirs(OUT, exist_ok=True)


def _load_env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8-sig"):
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("\r"))
_load_env()
E = lambda k, d="": (os.environ.get(k) or d).strip()


def log(msg):
    print(time.strftime("%H:%M:%S ") + str(msg), flush=True)


def jl(name, default):
    return C.jload(os.path.join(STATE, name), default)


def js(name, obj):
    C.jsave(os.path.join(STATE, name), obj)


# ---------------------------------------------------------------- what to make next
TOPICS = [
    ("Website development", "a professional, fast, mobile-friendly website that brings customers from Google"),
    ("Mobile app development (Android & iOS)", "the business's own Android + iOS app: orders, bookings, offers, loyalty"),
    ("AI WhatsApp chatbot", "AI on WhatsApp that replies to every customer in seconds, 24x7, takes orders and bookings"),
    ("All-in-one: Website + Mobile App + AI Automation", "one package: website + mobile app + AI automation working together"),
    ("Business automation", "repetitive work (follow-ups, reminders, invoices, reports) done automatically"),
    ("Online store / e-commerce website", "sell products online with cart, payments and delivery tracking"),
    ("Website AI chatbot", "a chat assistant on the website that answers visitors and captures leads day and night"),
    ("Payment gateway + online booking", "customers book and pay online (UPI/cards) without phone calls"),
]


# owner 2026-12-12: no English; 14 reels a week = Hindi 3, Kannada 2, 1 each of 9 more Indian languages
LANG_CYCLE = ["hi", "kn", "ta", "te", "hi", "ml", "or", "mr", "kn", "bn", "gu", "hi", "pa", "mwr"]
KINDS = ("story",)   # owner 2026-12-12: business-story reels in both daily slots (poster_reel.py kept, unused)


def next_plan(kind):
    """language from LANG_CYCLE; business: the 5 priority ones first, then all common Indian businesses
    (priority ones come back twice as often); topic + business never repeat back to back."""
    rot = jl("rotation.json", {"n": 0, "topics": [], "examples": [], "langs": []})
    n = rot["n"]
    lang = E("FORCE_LANG") or LANG_CYCLE[n % len(LANG_CYCLE)]
    recent_t = rot["topics"][-5:]
    t = min(TOPICS, key=lambda x: (x[0] in recent_t, rot["topics"].count(x[0]), random.random()))
    skipped = [e for e, k in rot.get("failed", {}).items() if k >= 2]   # failed twice: don't let it block the queue
    done_pri = [e for e in C.PRIORITY_BUSINESSES if e in rot.get("examples_all", rot["examples"]) or e in skipped]
    if len(done_pri) < len(C.PRIORITY_BUSINESSES):
        ex = [e for e in C.PRIORITY_BUSINESSES if e not in done_pri][0]
    else:
        recent_e = rot["examples"][-10:]
        pool = [e for e in C.EXAMPLE_BUSINESSES + C.PRIORITY_BUSINESSES if e not in recent_e] or C.EXAMPLE_BUSINESSES
        ex = random.choice(pool)
    ex = E("FORCE_BUSINESS") or ex
    return {"kind": kind, "lang": lang, "topic": t[0], "topic_detail": t[1], "example": ex}


def skip_plan(plan):
    """A reel failed: the next try moves on to the next language (2026-12-12..16 all 19 tries repeated the same one)."""
    rot = jl("rotation.json", {"n": 0, "topics": [], "examples": [], "langs": []})
    rot["n"] += 1
    f = rot.setdefault("failed", {}); f[plan["example"]] = f.get(plan["example"], 0) + 1
    js("rotation.json", rot)


def commit_plan(plan):
    rot = jl("rotation.json", {"n": 0, "topics": [], "examples": [], "langs": []})
    rot["n"] += 1
    for k, v in (("topics", plan["topic"]), ("examples", plan["example"]), ("langs", plan["lang"])):
        rot[k] = (rot[k] + [v])[-40:]
    rot.get("failed", {}).pop(plan["example"], None)
    rot["examples_all"] = (rot.get("examples_all", []) + [plan["example"]])[-300:]
    js("rotation.json", rot)


# ---------------------------------------------------------------- SEO caption
FIXED_TAGS = ["#Zapiqo", "#SmallBusiness", "#India"]
# Google shows linked Instagram/Facebook posts on the Business Profile: every caption states service + place in plain text
SERVICE_LINE = "💻 Software Development & IT Support: Websites | Mobile Apps | AI Automation | Free demo + fixed quote"
LOCATION_LINE = "📍 Hirandahalli, Bengaluru 560049 | All India & worldwide"
LANG_TAGS = {"hi": ["#Hindi", "#BharatBusiness"], "kn": ["#Kannada", "#Bengaluru", "#Karnataka"],
             "ta": ["#Tamil", "#Chennai", "#TamilNadu"], "te": ["#Telugu", "#Hyderabad", "#Andhra"],
             "ml": ["#Malayalam", "#Kerala", "#Kochi"], "or": ["#Odia", "#Odisha", "#Bhubaneswar"],
             "mwr": ["#Marwari", "#Rajasthan", "#Jodhpur"], "mr": ["#Marathi", "#Maharashtra", "#Pune"],
             "bn": ["#Bengali", "#Kolkata", "#WestBengal"], "gu": ["#Gujarati", "#Gujarat", "#Ahmedabad"],
             "pa": ["#Punjabi", "#Punjab", "#Ludhiana"], "bho": ["#Bhojpuri", "#Bihar", "#Patna"]}


def seo_pack(plan, script_title, script_text):
    """caption written like a social-media manager: scroll-stopping hook, keywords people search, clear CTA."""
    c = P.client_of({"client": "zapiqo"})
    past = [x.get("hook", "") for x in jl("posted.json", [])][-8:]
    lname = C.LANGS[plan["lang"]][0]
    prompt = f"""You are the senior social-media manager of Zapiqo, a Bangalore company that builds websites, Android/iOS
mobile apps and AI automation (WhatsApp chatbots etc.) for businesses in India and worldwide. Write the Facebook +
Instagram caption for today's reel.
Reel language: {lname}. Reel title: {script_title}
Service in this reel: {plan['topic']} - {plan['topic_detail']}
Example business shown: {plan['example']}
What the reel says: {script_text[:1500]}
Rules:
- "hook": first line, max 90 characters, makes the right business owner stop scrolling (a pain or a curiosity line),
  in {lname}, in its own native script (Hindi/Marwari/Marathi in Devanagari; English words may stay Latin). Must be different from these recent hooks: {past}
- "body": 2-3 short lines in {lname}: the problem, how Zapiqo solves it, one benefit. Sound like a real person, warm,
  no AI cliches ("unlock", "elevate", "game-changer", "in today's digital world"), no prices, no invented numbers,
  results or clients, never "DM".
- "keywords": one line of 4-6 search phrases a {plan['example']} owner in the region of this language types, separated
  by " | ", mixing English and {lname} (e.g. "WhatsApp chatbot for bakery | bakery website | ...").
- "hashtags": 7 hashtags without spaces: 3 about the service, 2 about the example business type, 2 broad discovery
  ones (e.g. #BusinessGrowth). English only. Do not repeat {FIXED_TAGS}.
- "title": short Facebook reel title (max 70 characters) in {lname}.
Return JSON {{"hook":"","body":"","keywords":"","hashtags":[],"title":""}}"""
    try:
        s = C.gemini_json(prompt, log, temperature=0.95)
    except Exception as e:
        log(f"caption AI failed ({e}) - using the template caption")
        s = {}
    hook = (s.get("hook") or script_title).strip()
    body = (s.get("body") or "").strip()
    body = re.sub(r"(?i)\bDM\b", "WhatsApp", body)
    tags = []
    for h in FIXED_TAGS + LANG_TAGS.get(plan["lang"], []) + list(s.get("hashtags") or []):
        h = "#" + re.sub(r"[^\w]", "", str(h).lstrip("#"))
        if len(h) > 2 and h.lower() not in [x.lower() for x in tags]:
            tags.append(h)
    tags = tags[:14]
    cta = "📲 " + C.CTA_WHATSAPP.get(plan["lang"], "WhatsApp")
    caption = "\n".join(x for x in [
        hook, "", body, "",
        f"{cta}: +91 {c.get('phone', '')}",
        f"🌐 {c.get('website', '')}",
        SERVICE_LINE, LOCATION_LINE,
        "", (s.get("keywords") or "").strip(),
        "", " ".join(tags)] if x is not None).strip()
    caption = re.sub(r"\n{3,}", "\n\n", caption)
    return {"hook": hook, "caption": caption[:2150], "title": (s.get("title") or script_title)[:90], "hashtags": tags}


# ---------------------------------------------------------------- finishing touches (cover card + handles strip)
def finish_video(src, cover_png, out, lang):
    """0.6 s cover card at the start (so every platform shows a real cover) + Zapiqo handles strip if present."""
    strip = os.path.join(ROOT, "brand", "handles.png")
    has_strip = os.path.exists(strip)
    inputs = ["-loop", "1", "-t", "0.6", "-i", cover_png, "-i", src]
    fc = ("[0:v]scale=1080:1920,setsar=1,fps=30,format=yuv420p[c];[1:v]scale=1080:1920,setsar=1,fps=30,format=yuv420p[m];"
          "[c][m]concat=n=2:v=1:a=0[v0];")
    if has_strip:
        inputs += ["-i", strip]
        fc += "[v0][2:v]overlay=(W-w)/2:H-h-250:enable='gte(t,0.6)'[v];"
    else:
        fc += "[v0]null[v];"
    fc += "anullsrc=r=48000:cl=stereo,atrim=0:0.6[s];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];[s][a1]concat=n=2:v=0:a=1[a]"
    tmp = out + ".tmp.mp4"
    C.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-profile:v", "high",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp], timeout=1800)
    os.replace(tmp, out)
    return out


def preflight(path):
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                                  capture_output=True, text=True).stdout or "{}")
    v = [s for s in o.get("streams", []) if s.get("codec_type") == "video"]
    a = [s for s in o.get("streams", []) if s.get("codec_type") == "audio"]
    d = float(o.get("format", {}).get("duration", 0))
    bad = []
    if not v or v[0].get("width") != 1080 or v[0].get("height") != 1920: bad.append("not 1080x1920")
    if v and v[0].get("pix_fmt") != "yuv420p": bad.append("pix_fmt " + str(v[0].get("pix_fmt")))
    if not a: bad.append("no audio")
    if not 8 <= d <= 89: bad.append(f"length {d:.1f}s (FB reels 3-90 s)")
    lu = C.loudness(path)[0]
    if lu is None or not -16.5 <= lu <= -11.5: bad.append(f"loudness {lu}")
    if bad: raise RuntimeError("preflight: " + ", ".join(bad))
    return d


# ---------------------------------------------------------------- makers
def make_story(plan, workdir):
    voice = E("STORY_VOICE", "Sadachbia")
    brief = (f"Social media reel for Zapiqo's own page. Show how {plan['topic']} ({plan['topic_detail']}) helps a "
             f"{plan['example']}. Keep it tight for a reel.")
    p = P.new_project("zapiqo", "story", [plan["lang"]], brief, seconds=int(E("STORY_SECONDS", "45")), voice=voice,
                      gender="male", topic=plan["topic"], example=plan["example"])
    pid = p["id"]
    P.story_script(pid)
    if P.load(pid)["stage"] != "script_ready":
        raise RuntimeError("script failed: " + " | ".join(P.load(pid).get("log", [])[-3:]))
    P.story_make(pid)
    q = P.load(pid)
    if q["stage"] != "preview":
        raise RuntimeError("video failed: " + " | ".join(q.get("log", [])[-4:]))
    o = q["outputs"][plan["lang"]]
    if not o["qa"]["ok"]:
        raise RuntimeError("quality check failed: " + "; ".join(f"{i['name']}={i['info']}" for i in o["qa"]["items"] if not i["ok"]))
    sc = C.jload(os.path.join(P.pdir(pid), f"script_{plan['lang']}.json"))
    text = " ".join(x["narration"] for x in sc["scenes"])
    reel = finish_video(o["video"], o["thumb"], os.path.join(workdir, "reel.mp4"), plan["lang"])
    shutil.copy(o["thumb"], os.path.join(workdir, "cover.png"))
    for sh in o["qa"].get("sheets", [])[:2]:
        shutil.copy(sh, os.path.join(workdir, os.path.basename(sh)))
    return sc.get("title", plan["topic"]), text, reel, o["qa"]


def make_poster(plan, workdir):
    import poster_reel
    return poster_reel.make(plan, workdir, log)


def make_one(kind, local=False):
    if kind not in KINDS and kind != "auto":
        kind = KINDS[0]
    if kind == "auto" and len(KINDS) == 1:
        kind = KINDS[0]
    if kind == "auto":
        st = stock_list()
        kind = min(("story", "poster"), key=lambda k: sum(1 for x in st if x["kind"] == k))
    plan = next_plan(kind)
    rid = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).strftime("%Y%m%d-%H%M%S") + "-" + kind + "-" + plan["lang"]
    workdir = os.path.join(OUT, "preview" if local else "work", rid)
    os.makedirs(workdir, exist_ok=True)
    log(f"MAKE {rid}: {plan['topic']} / {plan['example']} / {plan['lang']}")
    try:
        title, text, reel, qa = (make_story if kind == "story" else make_poster)(plan, workdir)
    except Exception:
        if not local:
            skip_plan(plan)
        raise
    dur = preflight(reel)
    seo = seo_pack(plan, title, text)
    meta = {"id": rid, **plan, "duration": round(dur, 1), **seo, "made": time.time(),
            "qa": [i for i in (qa or {}).get("items", [])]}
    C.jsave(os.path.join(workdir, "meta.json"), meta)
    open(os.path.join(workdir, "caption.txt"), "w", encoding="utf-8").write(seo["caption"] + "\n")
    if not local:
        commit_plan(plan)
    log(f"READY {rid}: {dur:.1f}s - {seo['hook']}")
    if not local:
        stock_put(rid, workdir)
    return rid, workdir


# ---------------------------------------------------------------- stock = assets of the GitHub release "stock"
REL = "stock"


def gh(*args, check=True):
    r = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if check and r.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])}: {r.stderr.strip()[:300]}")
    return r.stdout


def stock_ensure():
    if subprocess.run(["gh", "release", "view", REL], capture_output=True).returncode != 0:
        gh("release", "create", REL, "--title", "Reel stock (made ahead, deleted after posting)", "--notes",
           "Automatic: finished reels wait here until they are posted.", "--prerelease")


def stock_list():
    if not E("GITHUB_REPOSITORY"):
        return []
    stock_ensure()
    assets = json.loads(gh("release", "view", REL, "--json", "assets") or "{}").get("assets", [])
    ids = {}
    for a in assets:
        m = re.match(r"(.+?)__(meta\.json|reel\.mp4|cover\.png)$", a["name"])
        if m:
            ids.setdefault(m.group(1), set()).add(m.group(2))
    out = []
    for rid, parts in sorted(ids.items()):
        if {"meta.json", "reel.mp4", "cover.png"} <= parts:
            out.append({"id": rid, "kind": rid.split("-")[2]})
    return out


def stock_put(rid, workdir):
    files = []
    for f in ("reel.mp4", "cover.png", "meta.json"):
        dst = os.path.join(workdir, f"{rid}__{f}")
        shutil.copy(os.path.join(workdir, f), dst); files.append(dst)
    stock_ensure()
    gh("release", "upload", REL, *files, "--clobber")
    log(f"stocked {rid}")


def stock_take(rid, dest):
    os.makedirs(dest, exist_ok=True)
    gh("release", "download", REL, "-p", f"{rid}__*", "-D", dest, "--clobber")
    return dest


def stock_drop(rid):
    for f in ("reel.mp4", "cover.png", "meta.json"):
        gh("release", "delete-asset", REL, f"{rid}__{f}", "-y", check=False)


def cmd_stock():
    target = int(E("STOCK_TARGET", "2")); per_run = int(E("MAKE_PER_RUN", "1"))
    made = 0
    for attempt in range(per_run + 2):
        st = stock_list()
        need = {k: target * 2 // len(KINDS) - sum(1 for x in st if x["kind"] == k) for k in KINDS}
        k = max(need, key=need.get)
        if need[k] <= 0 or made >= per_run:
            break
        try:
            make_one(k); made += 1
        except Exception as e:
            log(f"MAKE FAILED ({k}): {e}"); log(traceback.format_exc()[-1500:])
    log(f"stock: {[(x['id']) for x in stock_list()]}")


# ---------------------------------------------------------------- publish
def cmd_publish(kind):
    import publish
    if E("AUTO_POST", "off") != "on" and not E("FORCE_POST"):
        log("AUTO_POST is off - nothing posted"); return
    # the Cloudflare timer starts this at the slot and twice more as backup, and GitHub's own late schedule may start it
    # too: post each kind at most once per IST day (2026-12-22)
    ist = lambda t: (datetime.datetime.fromisoformat(t.rstrip("Z")) + datetime.timedelta(hours=5, minutes=30)).date()
    today = (datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=5, minutes=30)).date()
    if not E("FORCE_POST") and any(x.get("kind") == kind and x.get("at") and ist(x["at"]) == today and (x.get("fb_reel") or x.get("ig_reel"))
                                   for x in jl("posted.json", [])):
        log(f"a {kind} reel already went out today - nothing posted"); return
    st = stock_list()
    pick = [x for x in st if x["kind"] == kind] or st
    if not pick:
        log("stock empty - making a reel now")
        for attempt in range(3):
            try:
                rid, wd = make_one(kind); break
            except Exception as e:
                log(f"MAKE FAILED ({kind}): {e}")
                if attempt == 2: raise
        pick = [{"id": rid, "kind": kind}]
    rid = pick[0]["id"]
    d = stock_take(rid, os.path.join(OUT, "post", rid))
    meta = C.jload(os.path.join(d, f"{rid}__meta.json"))
    reel = os.path.join(d, f"{rid}__reel.mp4"); cover = os.path.join(d, f"{rid}__cover.png")
    preflight(reel)
    res = publish.post_everywhere(reel, cover, meta, log)
    posted = jl("posted.json", [])
    posted.append({"id": rid, "kind": meta["kind"], "lang": meta["lang"], "topic": meta["topic"], "example": meta["example"],
                   "hook": meta["hook"], "at": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z", **res})
    js("posted.json", posted[-400:])
    if res.get("fb_reel") or res.get("ig_reel"):
        stock_drop(rid)          # gone from stock only once it really went out somewhere
    if not (res.get("fb_reel") and res.get("ig_reel")):
        raise SystemExit(f"partly failed: {res}")


if __name__ == "__main__":
    a = sys.argv[1:] or ["stock"]
    if a[0] == "make":
        make_one(a[1] if len(a) > 1 else "auto")
    elif a[0] == "local":
        make_one(a[1] if len(a) > 1 else "story", local=True)
    elif a[0] == "stock":
        cmd_stock()
    elif a[0] == "publish":
        cmd_publish(a[1] if len(a) > 1 else "story")
    else:
        print(__doc__)
