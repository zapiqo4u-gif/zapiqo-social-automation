"""Poster-style animated reel (~19 s, music + SFX, no voice) about one Zapiqo service.

Scenes: 1 hook (big kinetic words) -> 2 service mockup that builds itself (website / app / WhatsApp bot / chatbot /
automation flow, drawn by us) -> 3 three benefits -> 4 end card (logo, WhatsApp number, website, button).
Old scene fades out BEFORE the new one comes in (no overlapping text)."""
import html, os, random, re, shutil
from adstudio import common as C, audio as A, qa
from scripts.poster_src import MOCK, CSS_MOCK

E = html.escape
ROOT = os.path.dirname(os.path.abspath(__file__))
PA = os.path.join(ROOT, "assets", "poster")

SERVICE_OF = {"Website development": "website", "Mobile app development (Android & iOS)": "app",
              "AI WhatsApp chatbot": "whatsapp_bot", "All-in-one: Website + Mobile App + AI Automation": "website",
              "Business automation": "automation", "Online store / e-commerce website": "website",
              "Website AI chatbot": "chatbot", "Payment gateway + online booking": "app"}
VIS_DOC = {
    "website": '{"domain":"shortbusinessname.in","brand":"business name","hero":"5-8 word hero line","button":"2-3 words","features":["3 x 2-3 words"]}',
    "app": '{"app_name":"","greeting":"short","tiles":["4 x 1-3 words"],"screen2":"2-3 words","list":["3 x 2-3 words"],"button":"2-3 words"}',
    "whatsapp_bot": '{"business":"business name","chat":[{"from":"customer","text":""},{"from":"bot","text":""},{"from":"customer","text":""},{"from":"bot","text":""}]}',
    "chatbot": '{"domain":"","business":"","bot_name":"","chat":[{"from":"visitor","text":""},{"from":"bot","text":""},{"from":"visitor","text":""}]}',
    "automation": '{"title":"4-6 words","steps":["trigger","step","step","result (4 items, max 7 words each)"],"result":"one honest benefit line, no invented numbers"}',
}
THEMES = [("#0b1840", "#16a34a", "#22c55e"), ("#0f1b3d", "#12a150", "#3ddc84"), ("#11183a", "#0e9f6e", "#34d399"),
          ("#0a1a33", "#15803d", "#4ade80")]


def content(plan, log):
    c = C.jload(os.path.join(ROOT, "data", "clients", "zapiqo", "client.json"), {})
    svc = SERVICE_OF.get(plan["topic"], "website")
    lname, native = C.LANGS[plan["lang"]][0], C.LANGS[plan["lang"]][1]
    prompt = f"""You design short animated poster reels for Zapiqo (websites, Android/iOS apps, AI automation; Bangalore,
serves India + worldwide). Write the texts for ONE reel. Language of every on-screen text: {lname} ({native}); Hindi in
Devanagari, Kannada in Kannada script; brand/tech words (Website, App, AI, WhatsApp, Google, UPI) may stay Latin.
Service: {plan['topic']} - {plan['topic_detail']}. Example business: {plan['example']}.
Rules: short punchy words (it is read in 2-3 seconds per scene), a real pain of this business type, honest benefits,
no prices, no invented numbers/clients/results, never "DM". Mockup texts are realistic for a {plan['example']}.
Return JSON:
{{"hook1":"2-4 words","hook2":"2-5 words, the pain/punch","accent":"one word from hook2 to highlight",
"tag":"2-3 word service label","headline":"5-9 words: what Zapiqo gives",
"visual":{VIS_DOC[svc]},
"benefits_title":"2-4 words","benefits":["3 benefits, max 6 words each"],
"slogan":"4-7 words promise","button":"2-3 words e.g. WhatsApp now",
"thumb1":"2-4 words","thumb2":"2-4 words"}}"""
    s = C.gemini_json(prompt, log, temperature=0.95)
    s["service"] = svc
    s["benefits"] = [str(x) for x in (s.get("benefits") or [])][:3]
    for k in ("hook1", "hook2", "tag", "headline", "slogan", "button", "benefits_title", "thumb1", "thumb2"):
        s[k] = re.sub(r"(?i)\bDM\b", "WhatsApp", str(s.get(k, ""))).strip()
    return s, c


STYLE = """%%FONTS%%
@font-face{font-family:J;src:url('assets/poster/PlusJakartaSans.ttf');font-weight:200 800}
*{margin:0;padding:0;box-sizing:border-box}html,body{width:1080px;height:1920px;overflow:hidden;background:%%BG%%}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:J,%%F%%;color:#fff}
#bg{position:absolute;inset:0;background:radial-gradient(circle at 30% 20%,%%ACC%%55,transparent 45%),radial-gradient(circle at 80% 85%,%%ACC2%%44,transparent 40%),%%BG%%}
.orb{position:absolute;border-radius:50%;filter:blur(2px);opacity:.18;background:%%ACC2%%}
.sc{position:absolute;inset:0;opacity:0}
.lg{position:absolute;left:60px;top:110px;height:64px;background:#fff;border-radius:18px;padding:12px 20px;box-sizing:content-box}
.h1w{position:absolute;left:70px;right:70px;top:720px}.nw{white-space:nowrap}
.hk{font:800 118px J,%%F%%;line-height:1.12;letter-spacing:-2px}
.hk span{display:inline-block}
.acc{color:#0b1840;background:%%ACC2%%;padding:0 18px 8px;border-radius:22px;display:inline-block}
.sub0{margin-top:40px;font:700 44px J,%%F%%;color:#c7d2f0}
.pill{position:absolute;left:70px;top:250px;font:700 34px J,%%F%%;padding:12px 26px;border-radius:40px;background:%%ACC%%33;color:%%ACC2%%;border:2px solid %%ACC2%%66}
.hd{position:absolute;left:70px;right:70px;top:340px;font:800 72px J,%%F%%;line-height:1.1;letter-spacing:-1px}
.vis{position:absolute;left:0;right:0;top:640px;height:900px;display:flex;align-items:center;justify-content:center}
.mk{display:flex;gap:34px;align-items:center;justify-content:center;transform-origin:50% 50%}
.bt{position:absolute;left:70px;right:70px;top:420px;font:800 84px J,%%F%%;line-height:1.1}
.bl{position:absolute;left:70px;right:70px;top:700px;display:flex;flex-direction:column;gap:36px}
.b{display:flex;align-items:center;gap:30px;background:rgba(255,255,255,.08);border:2px solid rgba(255,255,255,.14);border-radius:34px;padding:34px 36px;font:700 50px J,%%F%%;line-height:1.2}
.ck{flex:none;width:84px;height:84px;border-radius:50%;background:%%ACC2%%;color:#0b1840;display:grid;place-items:center}.ck svg{width:52px;height:52px}
.end{position:absolute;left:70px;right:70px;top:380px;display:flex;flex-direction:column;align-items:center;gap:46px;text-align:center}
.elg{height:140px;background:#fff;border-radius:34px;padding:26px 40px;box-sizing:content-box}
.esl{font:800 70px J,%%F%%;line-height:1.15}
.ct{display:flex;align-items:center;gap:22px;font:800 64px ZPop;background:#fff;color:#0b1840;border-radius:30px;padding:22px 36px}
.ct svg{width:70px;height:70px}.ct{white-space:nowrap}.ct.cwa svg{color:#25d366}.ct.web{font-size:56px;background:rgba(255,255,255,.1);color:#fff}.ct.web svg{color:%%ACC2%%}
.btn2{font:800 56px J,%%F%%;background:%%ACC2%%;color:#0b1840;border-radius:60px;padding:24px 60px;display:flex;gap:18px;align-items:center}.btn2 svg{width:60px;height:60px}
%%MOCKCSS%%
.vis .msg{font-size:30px;padding:16px 20px}.vis .wa{height:auto;min-height:420px;padding-bottom:20px}.vis .wbody .msg{font-size:22px}
"""


def build(plan, s, c, d):
    font = C.LANGS[plan["lang"]][3]
    bg, acc, acc2 = random.choice(THEMES)
    T = {"s1": (0.0, 3.4), "s2": (3.4, 11.6), "s3": (11.6, 15.4), "s4": (15.4, 19.4)}
    total = 19.4
    h2 = E(s["hook2"])
    if s.get("accent") and s["accent"] in s["hook2"]:
        h2 = re.sub(re.escape(E(s["accent"])) + r"(\S*)", lambda m: f'<span class="nw"><span class="acc">{E(s["accent"])}</span>{m.group(1)}</span>', h2, count=1)
    words1 = "".join(f'<span class="w1">{E(w)}&nbsp;</span>' for w in s["hook1"].split())
    mock = MOCK[s["service"]](s.get("visual") or {}, None)
    scale = {"website": 1.2, "app": 1.3, "whatsapp_bot": 1.45, "chatbot": 1.05, "automation": 1.35}[s["service"]]
    ckic = C.icon("check") if "check" in C.ICONS else C.icon("star")
    bens = "".join(f'<div class="b">' f'<div class="ck">{ckic}</div><div>{E(b)}</div></div>' for b in s["benefits"])
    phone = c.get("phone", ""); site = c.get("website", "")
    orbs = "".join(f'<i class="orb" style="left:{(k * 311) % 1000}px;top:{(k * 487) % 1800}px;width:{60 + k * 23 % 140}px;height:{60 + k * 23 % 140}px"></i>' for k in range(9))
    scenes = f"""
<div id="s1" class="sc" style="opacity:1"><img class="lg" src="assets/poster/zapiqo_logo_full.png">
 <div class="h1w"><div class="hk">{words1}</div><div class="hk" id="h2">{h2}</div></div></div>
<div id="s2" class="sc"><img class="lg" src="assets/poster/zapiqo_logo_full.png"><div class="pill" id="pill">{E(s['tag'])}</div>
 <div class="hd" id="hd">{E(s['headline'])}</div><div class="vis"><div class="mk" id="mk" style="transform:scale({scale})">{mock}</div></div></div>
<div id="s3" class="sc"><img class="lg" src="assets/poster/zapiqo_logo_full.png"><div class="bt" id="bt">{E(s['benefits_title'])}</div><div class="bl">{bens}</div></div>
<div id="s4" class="sc"><div class="end"><img class="elg" id="elg" src="assets/poster/zapiqo_logo_full.png">
 <div class="esl" id="esl">{E(s['slogan'])}</div>
 <div class="ct cwa" id="cwa">{C.icon('whatsapp')}<span>+91 {E(phone)}</span></div>
 <div class="ct web" id="cweb">{C.icon('globe')}<span>{E(site)}</span></div>
 <div class="btn2" id="btn2">{C.icon('whatsapp', text='whatsapp')}<span>{E(s['button'])}</span></div></div></div>"""
    js, sfx = [], []
    a = js.append
    # scene 1
    a("tl.from('.w1',{y:80,opacity:0,duration:.5,stagger:.14,ease:'back.out(1.7)'},0.05);")
    a("tl.from('#h2',{y:90,opacity:0,scale:.92,duration:.6,ease:'back.out(1.6)'},0.9);")
    a("tl.from('.acc',{scale:0,duration:.45,ease:'back.out(2)'},1.35);")
    a("tl.to('#s1',{opacity:0,y:-40,duration:.35},3.05);")
    sfx += [(0.05, "whoosh"), (0.9, "pop"), (1.35, "pop")]
    # scene 2: the mockup builds itself
    t0 = T["s2"][0]
    a(f"tl.set('#s2',{{opacity:1}},{t0});")
    a(f"tl.from('#pill',{{x:-60,opacity:0,duration:.4}},{t0 + .05});tl.from('#hd',{{y:50,opacity:0,duration:.5}},{t0 + .25});")
    a(f"tl.from('#mk',{{scale:{scale * .7:.2f},opacity:0,duration:.7,ease:'back.out(1.4)'}},{t0 + .6});")
    parts = {"website": ".bbody .nav,.hero,.wc,.phone.mini", "app": ".apphead,.tile,.row,.btn.wide",
             "whatsapp_bot": ".msg", "chatbot": ".bbody .nav,.sk.big,.widget,.msg", "automation": ".ftitle,.node,.arrow,.saved"}[s["service"]]
    n_items = {"website": 7, "app": 9, "whatsapp_bot": 4, "chatbot": 6, "automation": 8}[s["service"]]
    step = min(.75, 5.2 / max(1, n_items))
    a(f"tl.from('#mk {parts.replace(',', ',#mk ')}',{{y:40,opacity:0,duration:.4,stagger:{step:.2f},ease:'power2.out'}},{t0 + 1.4});")
    sfx += [(t0, "whoosh"), (t0 + .6, "pop")] + [(t0 + 1.4 + k * step, "pop" if s["service"] != "whatsapp_bot" else "notif")
                                                 for k in range(min(n_items, 5))]
    a(f"tl.to('#mk',{{scale:{scale * 1.04:.2f},duration:{T['s2'][1] - t0 - 1.6:.2f},ease:'none'}},{t0 + 1.3});")
    a(f"tl.to('#s2',{{opacity:0,y:-40,duration:.35}},{T['s2'][1] - .4});")
    # scene 3: benefits
    t0 = T["s3"][0]
    a(f"tl.set('#s3',{{opacity:1}},{t0});tl.from('#bt',{{y:50,opacity:0,duration:.45}},{t0 + .05});")
    a(f"tl.from('.b',{{x:160,opacity:0,duration:.5,stagger:.55,ease:'back.out(1.4)'}},{t0 + .5});")
    a(f"tl.from('.ck',{{scale:0,duration:.35,stagger:.55,ease:'back.out(2.2)'}},{t0 + .75});")
    sfx += [(t0, "whoosh")] + [(t0 + .75 + k * .55, "tick") for k in range(3)]
    a(f"tl.to('#s3',{{opacity:0,y:-40,duration:.35}},{T['s3'][1] - .4});")
    # scene 4: end card (soft whoosh only - no impact on end cards)
    t0 = T["s4"][0]
    a(f"tl.set('#s4',{{opacity:1}},{t0});tl.from('#elg',{{scale:.6,opacity:0,duration:.6,ease:'back.out(1.6)'}},{t0 + .05});")
    a(f"tl.from('#esl',{{y:40,opacity:0,duration:.45}},{t0 + .5});tl.from('#cwa',{{x:-120,opacity:0,duration:.45}},{t0 + .9});")
    a(f"tl.from('#cweb',{{x:120,opacity:0,duration:.45}},{t0 + 1.2});tl.from('#btn2',{{scale:.5,opacity:0,duration:.5,ease:'back.out(2)'}},{t0 + 1.6});")
    a(f"tl.to('#btn2',{{scale:1.06,duration:.45,yoyo:true,repeat:3,ease:'sine.inOut'}},{t0 + 2.2});")
    a("tl.to('.orb',{y:'-=120',duration:%s,ease:'none'},0);" % total)
    sfx += [(t0, "whoosh"), (t0 + 1.6, "pop")]
    mockcss = CSS_MOCK.format(panel="transparent", accent=acc2, accent_btn=acc, sub="#c7d2f0")
    style = (STYLE.replace("%%FONTS%%", C.fonts_css()).replace("%%F%%", f"{font},ZPop,sans-serif").replace("%%BG%%", bg)
             .replace("%%ACC%%", acc).replace("%%ACC2%%", acc2).replace("%%MOCKCSS%%", mockcss))
    page = f"""<!doctype html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>{style}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
<div id="bg"></div>{orbs}{scenes}</div>
<script>const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = tl; tl.seek(0);</script></body></html>"""
    hf = os.path.join(d, "hf"); os.makedirs(hf, exist_ok=True)
    C.copy_assets(os.path.join(hf, "assets"))
    if not os.path.exists(os.path.join(hf, "assets", "poster")):
        shutil.copytree(PA, os.path.join(hf, "assets", "poster"))
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(page)
    return hf, total, sfx


def cover(plan, s, d):
    font = C.LANGS[plan["lang"]][3]
    a = C.furl(C.ASSETS)
    logo = C.furl(os.path.join(PA, "zapiqo_logo_full.png"))
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>{C.fonts_css(a + "/fonts")}
@font-face{{font-family:J;src:url('{C.furl(os.path.join(PA, 'PlusJakartaSans.ttf'))}')}}
*{{margin:0;box-sizing:border-box}}body{{width:1080px;height:1920px;overflow:hidden;font-family:J,{font},ZPop;color:#fff;
background:radial-gradient(circle at 30% 25%,#16a34a66,transparent 45%),radial-gradient(circle at 80% 80%,#22c55e44,transparent 40%),#0b1840}}
.lg{{position:absolute;left:0;right:0;margin:auto;top:330px;height:96px;background:#fff;border-radius:24px;padding:16px 30px;box-sizing:content-box}}
.t{{position:absolute;left:60px;right:60px;top:640px;text-align:center}}
.l1{{font:800 120px J,{font},ZPop;line-height:1.1}}
.l2{{display:inline-block;margin-top:30px;font:800 124px J,{font},ZPop;color:#0b1840;background:#ffe34d;padding:10px 40px 22px;border-radius:30px;transform:rotate(-2deg)}}
.tg{{margin-top:60px;font:700 52px J,{font},ZPop;color:#86efac}}
</style></head><body><img class="lg" src="{logo}"><div class="t"><div class="l1">{E(s.get('thumb1') or s['hook1'])}</div>
<div class="l2">{E(s.get('thumb2') or s['hook2'])}</div><div class="tg">{E(s['tag'])}</div></div></body></html>"""
    hp = os.path.join(d, "cover.html"); open(hp, "w", encoding="utf-8").write(page)
    out = os.path.join(d, "cover_raw.png"); C.chrome_shot(hp, out)
    return out


def make(plan, d, log):
    s, c = content(plan, log)
    C.jsave(os.path.join(d, "poster_content.json"), s)
    hf, total, sfx = build(plan, s, c, d)
    vid = os.path.join(d, "vid.mp4"); C.hf_render(hf, vid, log)
    silent = os.path.join(d, "silence.wav")
    C.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{total}", silent])
    mixw = os.path.join(d, "mix.wav")
    music = random.choice([m for m in ("stylz", "placeit_world") if m])
    A.mix(silent, music, total, total - 4, sfx, mixw, music_vol=0.55, log=log)
    fin = os.path.join(d, "poster_final.mp4"); C.mux(vid, mixw, fin)
    rep = qa.report(fin, None, None, plan["lang"], hf, os.path.join(d, "qa"), log)
    bad = [i for i in rep["items"] if not i["ok"] and not i["name"].startswith("Unexpected silences")]
    if bad:
        raise RuntimeError("quality check failed: " + "; ".join(f"{i['name']}={i['info']}" for i in bad))
    cv = cover(plan, s, d)
    import zs
    reel = zs.finish_video(fin, cv, os.path.join(d, "reel.mp4"), plan["lang"])
    shutil.copy(cv, os.path.join(d, "cover.png"))
    title = f"{s['hook1']} {s['hook2']}"
    text = f"{s['headline']}. {'; '.join(s['benefits'])}"
    return title, text, reel, rep
