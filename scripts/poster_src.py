"""LinkedIn posters (1080x1350 PNG, 4:5 = biggest size in the feed), a different design for every service.

Layouts:
  spotlight + website      -> browser + phone mockup of a business site
  spotlight + app          -> two phone screens of a business app
  spotlight + whatsapp_bot -> WhatsApp chat between a customer and the bot
  spotlight + chatbot      -> website with a chat widget answering a visitor
  spotlight + automation   -> workflow: trigger -> steps -> result
  tips                     -> numbered tips card (any service)
Usage (preview): python poster.py  -> data/posters/sample_*.png
Font: Plus Jakarta Sans (SIL Open Font License). Logo: Zapiqo's own. Everything else is drawn with HTML/CSS.
"""
import base64, html, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "output"
ASSETS = ROOT / "assets" / "poster"
THEMES = {
    "light": {"bg": "linear-gradient(160deg,#ffffff 0%,#f1f5ff 55%,#e9fbef 100%)", "ink": "#0f1b3d", "sub": "#43507a",
              "accent": "#12a150", "pill_bg": "#e7f7ee", "panel": "#0f1b3d", "bar": "#0f1b3d", "bar_ink": "#ffffff"},
    "navy": {"bg": "linear-gradient(160deg,#0f1b3d 0%,#16295c 60%,#0d4a3a 100%)", "ink": "#ffffff", "sub": "#c7d2f0",
             "accent": "#3ddc84", "pill_bg": "rgba(61,220,132,.15)", "panel": "rgba(255,255,255,.07)", "bar": "#3ddc84",
             "bar_ink": "#0f1b3d"},
    "green": {"bg": "linear-gradient(160deg,#0e7a3e 0%,#12a150 55%,#5fd38d 100%)", "ink": "#ffffff", "sub": "#e6fff0",
              "accent": "#0f1b3d", "pill_bg": "rgba(255,255,255,.2)", "panel": "rgba(15,27,61,.18)", "bar": "#0f1b3d",
              "bar_ink": "#ffffff"},
    "sand": {"bg": "linear-gradient(160deg,#fff8ef 0%,#fff1e0 60%,#ffe6cc 100%)", "ink": "#2a1a0e", "sub": "#6b4f3a",
             "accent": "#e8590c", "pill_bg": "#ffe3cc", "panel": "#2a1a0e", "bar": "#2a1a0e", "bar_ink": "#ffffff"},
}
SERVICE_THEME = {"website": "light", "app": "navy", "whatsapp_bot": "green", "chatbot": "sand", "automation": "navy"}
e = lambda s: html.escape(str(s))


def _b64(p):
    return base64.b64encode(p.read_bytes()).decode()


def _lines(items, n):
    return [str(x) for x in (items or [])][:n]


# ---------- service mockups (all drawn, nothing copied) ----------
def v_website(v, t):
    cards = "".join(f'<div class="wc"><div class="wdot"></div>{e(x)}</div>' for x in _lines(v.get("features"), 3))
    return f"""<div class="browser"><div class="bbar"><i></i><i></i><i></i><div class="url">{e(v.get('domain', 'yourbusiness.com'))}</div></div>
<div class="bbody"><div class="nav"><b>{e(v.get('brand', 'Your Business'))}</b><span>Services</span><span>About</span><span>Contact</span></div>
<div class="hero"><div class="h1">{e(v.get('hero', 'Quality service, booked in seconds'))}</div>
<div class="btn">{e(v.get('button', 'Book now'))}</div></div><div class="wcards">{cards}</div></div></div>
<div class="phone mini"><div class="pscreen"><div class="pnav">{e(v.get('brand', 'Your Business'))}</div>
<div class="ph1">{e(v.get('hero', 'Quality service, booked in seconds'))}</div><div class="btn sm">{e(v.get('button', 'Book now'))}</div>
<div class="sk"></div><div class="sk s2"></div><div class="sk"></div></div></div>"""


def v_app(v, t):
    tiles = "".join(f'<div class="tile"><div class="ti"></div>{e(x)}</div>' for x in _lines(v.get("tiles"), 4))
    items = "".join(f'<div class="row"><div class="ri"></div><div><b>{e(x)}</b><div class="sk s3"></div></div></div>'
                    for x in _lines(v.get("list"), 3))
    return f"""<div class="phone"><div class="pscreen"><div class="apphead"><b>{e(v.get('app_name', 'My Store'))}</b>
<span>{e(v.get('greeting', 'Welcome back!'))}</span></div><div class="tiles">{tiles}</div></div></div>
<div class="phone"><div class="pscreen"><div class="apphead alt"><b>{e(v.get('screen2', 'Your orders'))}</b></div>{items}
<div class="btn wide">{e(v.get('button', 'Order again'))}</div></div></div>"""


def _chat(msgs, wa):
    out = ""
    for m in (msgs or [])[:5]:
        me = str(m.get("from", "")).lower() in ("customer", "visitor", "user")
        cls = "out" if me else "in"
        out += f'<div class="msg {cls}">{e(m.get("text", ""))}</div>'
    return out


def v_whatsapp_bot(v, t):
    return f"""<div class="wa"><div class="wahead"><div class="av">{e((v.get('business', 'B') or 'B')[0])}</div>
<div><b>{e(v.get('business', 'Your Business'))}</b><span>online · replies instantly</span></div></div>
<div class="wabody">{_chat(v.get('chat'), True)}</div></div>"""


def v_chatbot(v, t):
    return f"""<div class="browser wide2"><div class="bbar"><i></i><i></i><i></i><div class="url">{e(v.get('domain', 'yourbusiness.com'))}</div></div>
<div class="bbody cb"><div class="nav"><b>{e(v.get('business', 'Your Business'))}</b><span>Services</span><span>Contact</span></div>
<div class="sk big"></div><div class="sk"></div><div class="sk s2"></div><div class="sk"></div>
<div class="widget"><div class="whead">{e(v.get('bot_name', 'Ask us anything'))}<span>● online</span></div>
<div class="wbody">{_chat(v.get('chat'), False)}</div></div></div></div>"""


def v_automation(v, t):
    steps = _lines(v.get("steps"), 4)
    nodes = ""
    for k, s in enumerate(steps):
        kind = "TRIGGER" if k == 0 else ("RESULT" if k == len(steps) - 1 else f"STEP {k}")
        nodes += f'<div class="node"><div class="nk">{kind}</div><div class="nt">{e(s)}</div></div>'
        if k < len(steps) - 1:
            nodes += '<div class="arrow"></div>'
    saved = v.get("result", "")
    return f"""<div class="flow"><div class="ftitle">{e(v.get('title', 'Runs on its own, every day'))}</div>{nodes}
{f'<div class="saved">{e(saved)}</div>' if saved else ''}</div>"""


MOCK = {"website": v_website, "app": v_app, "whatsapp_bot": v_whatsapp_bot, "chatbot": v_chatbot,
        "automation": v_automation}

CSS_MOCK = """
.visual{{flex:1;margin-top:40px;border-radius:40px;background:{panel};position:relative;overflow:hidden;
display:flex;align-items:center;justify-content:center;gap:34px;padding:40px}}
.mk{{display:flex;gap:34px;align-items:center;justify-content:center}}
.browser{{width:700px;height:470px;background:#fff;border-radius:22px;box-shadow:0 30px 70px rgba(0,0,0,.28);overflow:hidden;color:#0f1b3d}}
.browser.wide2{{width:880px}}
.bbar{{height:46px;background:#eef1f7;display:flex;align-items:center;gap:9px;padding:0 18px}}
.bbar i{{width:13px;height:13px;border-radius:50%;background:#ff6b6b}}.bbar i:nth-child(2){{background:#ffc94d}}.bbar i:nth-child(3){{background:#3ddc84}}
.url{{margin-left:14px;flex:1;height:28px;border-radius:14px;background:#fff;font-size:17px;color:#6b7590;display:flex;align-items:center;padding-left:16px}}
.bbody{{padding:22px 30px;position:relative;height:424px}}
.nav{{display:flex;gap:26px;align-items:center;font-size:18px;color:#6b7590}}.nav b{{color:#0f1b3d;font-size:22px;margin-right:auto}}
.hero{{margin-top:34px;background:linear-gradient(120deg,#0f1b3d,#16295c);border-radius:18px;padding:30px;color:#fff}}
.h1{{font-size:34px;font-weight:800;line-height:1.15;max-width:520px}}
.btn{{display:inline-block;margin-top:18px;background:{accent_btn};color:#fff;font-weight:700;font-size:19px;padding:10px 22px;border-radius:12px}}
.btn.sm{{font-size:13px;padding:6px 12px;margin-top:10px}}.btn.wide{{display:block;text-align:center;margin:16px 14px 0}}
.wcards{{display:flex;gap:14px;margin-top:22px}}.wc{{flex:1;background:#f3f6fb;border-radius:14px;padding:14px;font-size:16px;font-weight:700}}
.wdot{{width:26px;height:26px;border-radius:8px;background:{accent_btn};opacity:.85;margin-bottom:10px}}
.phone{{width:290px;height:560px;background:#0b1226;border-radius:46px;padding:14px;box-shadow:0 30px 70px rgba(0,0,0,.35)}}
.phone.mini{{width:200px;height:400px;border-radius:34px;padding:10px}}
.pscreen{{width:100%;height:100%;background:#fff;border-radius:34px;overflow:hidden;color:#0f1b3d}}.mini .pscreen{{border-radius:26px;padding:16px}}
.pnav{{font-weight:800;font-size:15px}}.ph1{{margin-top:14px;font-size:19px;font-weight:800;line-height:1.15}}
.sk{{height:12px;border-radius:6px;background:#e9edf5;margin-top:12px}}.sk.s2{{width:70%}}.sk.s3{{width:120px;margin-top:8px}}.sk.big{{height:90px;margin-top:22px;border-radius:14px;width:58%}}
.apphead{{background:linear-gradient(130deg,{accent_btn},#0f1b3d);color:#fff;padding:40px 22px 26px}}.apphead b{{display:block;font-size:26px}}
.apphead span{{font-size:16px;opacity:.85}}.apphead.alt{{padding:40px 22px 20px}}
.tiles{{display:grid;grid-template-columns:1fr 1fr;gap:12px;padding:18px}}
.tile{{background:#f3f6fb;border-radius:16px;padding:16px 12px;font-size:15px;font-weight:700;height:112px}}
.ti{{width:34px;height:34px;border-radius:10px;background:{accent_btn};margin-bottom:12px;opacity:.85}}
.row{{display:flex;gap:12px;align-items:center;padding:14px 18px;border-bottom:1px solid #eef1f7;font-size:16px}}
.ri{{width:46px;height:46px;border-radius:12px;background:#e9edf5;flex:none}}
.wa{{width:660px;height:500px;background:#efe7dc;border-radius:30px;overflow:hidden;box-shadow:0 30px 70px rgba(0,0,0,.3)}}
.wahead{{background:#0b6b4f;color:#fff;display:flex;gap:16px;align-items:center;padding:18px 24px}}
.wahead b{{display:block;font-size:22px}}.wahead span{{font-size:15px;opacity:.85}}
.av{{width:50px;height:50px;border-radius:50%;background:#3ddc84;color:#0b3b2c;font-weight:800;font-size:24px;display:flex;align-items:center;justify-content:center}}
.wabody,.wbody{{padding:20px;display:flex;flex-direction:column;gap:12px}}
.msg{{max-width:78%;font-size:20px;line-height:1.32;padding:12px 16px;border-radius:16px;color:#14202b;box-shadow:0 1px 1px rgba(0,0,0,.08)}}
.msg.in{{background:#fff;align-self:flex-start;border-top-left-radius:4px}}.msg.out{{background:#d9fdd3;align-self:flex-end;border-top-right-radius:4px}}
.cb .widget{{position:absolute;right:24px;bottom:20px;width:400px;background:#fff;border-radius:20px;box-shadow:0 20px 50px rgba(15,27,61,.3);overflow:hidden}}
.whead{{background:{accent_btn};color:#fff;font-weight:700;font-size:18px;padding:14px 18px;display:flex;justify-content:space-between}}
.whead span{{font-size:13px;opacity:.9}}.wbody{{padding:14px;gap:9px}}.wbody .msg{{font-size:15px;padding:9px 12px}}
.wbody .msg.in{{background:#f1f3f8}}.wbody .msg.out{{background:{accent_btn};color:#fff}}
.flow{{width:100%;display:flex;flex-direction:column;align-items:center;gap:0}}
.ftitle{{font-size:24px;font-weight:700;color:{sub};margin-bottom:16px}}
.node{{width:640px;background:#fff;color:#0f1b3d;border-radius:20px;padding:16px 24px;box-shadow:0 16px 40px rgba(0,0,0,.22);display:flex;gap:20px;align-items:center}}
.nk{{font-size:14px;font-weight:800;letter-spacing:1.2px;color:#fff;background:{accent_btn};border-radius:10px;padding:6px 10px;flex:none}}
.nt{{font-size:24px;font-weight:700}}
.arrow{{width:4px;height:34px;background:{accent_btn};position:relative}}.arrow:after{{content:"";position:absolute;left:-8px;bottom:-4px;border:10px solid transparent;border-top-color:{accent_btn}}}
.saved{{margin-top:22px;font-size:24px;font-weight:800;color:{accent}}}
.tips{{flex:1;margin-top:40px;display:flex;flex-direction:column;gap:20px;justify-content:center}}
.tip{{display:flex;gap:26px;align-items:center;background:{panel};border-radius:28px;padding:26px 30px}}
.num{{font-size:54px;font-weight:800;color:{accent};width:64px;flex:none;text-align:center}}
.tt{{font-size:38px;font-weight:700;line-height:1.25}}
.light .tip,.sand .tip{{background:#fff;box-shadow:0 10px 30px rgba(15,27,61,.08)}}
"""


def build_html(c, theme=None):
    service = c.get("service", "automation")
    fmt = c.get("format", "spotlight")
    theme = theme or SERVICE_THEME.get(service, "light")
    t = THEMES[theme]
    head = e(c["headline"])
    acc = c.get("accent_word", "")
    if acc and acc.lower() in c["headline"].lower():
        i = c["headline"].lower().index(acc.lower())
        head = e(c["headline"][:i]) + f'<span class="acc">{e(c["headline"][i:i + len(acc)])}</span>' + e(c["headline"][i + len(acc):])
    accent_btn = "#12a150" if theme in ("light", "green", "navy") else "#e8590c"
    if fmt == "tips":
        body = '<div class="tips">' + "".join(
            f'<div class="tip"><div class="num">{k + 1}</div><div class="tt">{e(x)}</div></div>'
            for k, x in enumerate(_lines(c.get("tips"), 4))) + "</div>"
        sub = ""
    else:
        scale = {"website": 1.0, "app": 1.04, "whatsapp_bot": 1.18, "chatbot": 1.0, "automation": 1.2}.get(service, 1)
        body = (f'<div class="visual"><div class="mk" style="transform:scale({scale})">'
                f'{MOCK.get(service, v_automation)(c.get("visual", {}), t)}</div></div>')
        sub = f'<p class="sub">{e(c.get("sub", ""))}</p>' if c.get("sub") else ""
    panel = t["panel"] if fmt == "tips" or theme != "light" else "linear-gradient(140deg,#0f1b3d,#16295c)"
    if theme == "sand" and fmt != "tips":
        panel = "linear-gradient(140deg,#2a1a0e,#5a3a22)"
    logo_box = "background:#fff;border-radius:16px;padding:12px 20px;" if theme in ("navy", "green") else ""
    hsize = 84 if len(c["headline"]) < 30 else (74 if len(c["headline"]) < 46 else 64)
    css = CSS_MOCK.format(panel=panel, accent=t["accent"], accent_btn=accent_btn, sub=t["sub"])
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:J;src:url(data:font/ttf;base64,{_b64(ASSETS / 'PlusJakartaSans.ttf')}) format('truetype');font-weight:200 800}}
*{{margin:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;font-family:J,sans-serif;background:{t['bg']};color:{t['ink']};position:relative;overflow:hidden}}
.wrap{{height:1180px;padding:64px 72px 52px;display:flex;flex-direction:column}}
.top{{display:flex;justify-content:space-between;align-items:center}}
.logo{{height:58px;{logo_box}box-sizing:content-box}}
.pill{{padding:12px 24px;border-radius:40px;background:{t['pill_bg']};color:{t['accent']};font-weight:700;font-size:26px}}
h1{{font-size:{hsize}px;line-height:1.06;font-weight:800;letter-spacing:-2px;margin-top:52px}}
.acc{{color:{t['accent']}}}
.sub{{font-size:32px;line-height:1.35;color:{t['sub']};margin-top:22px;font-weight:500}}
{css}
.bar{{position:absolute;left:0;right:0;bottom:0;height:170px;background:{t['bar']};color:{t['bar_ink']};
display:flex;justify-content:space-between;align-items:center;padding:0 72px}}
.cta{{font-size:38px;font-weight:800;max-width:620px;line-height:1.15}}
.site{{font-size:30px;font-weight:600;opacity:.92;text-align:right}}
</style></head><body class="{theme}"><div class="wrap">
<div class="top"><img class="logo" src="data:image/png;base64,{_b64(ASSETS / 'zapiqo_logo_full.png')}"><div class="pill">{e(c['tag'])}</div></div>
<h1>{head}</h1>{sub}{body}</div>
<div class="bar"><div class="cta">{e(c['cta'])}</div><div class="site">{e(c['site'])}</div></div>
</body></html>"""


def render(content, theme, out_path):
    from playwright.sync_api import sync_playwright
    out_path = pathlib.Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        pg.set_content(build_html(content, theme), wait_until="load")
        pg.screenshot(path=str(out_path), full_page=False)
        b.close()
    return out_path


SAMPLES = {
    "website": {"service": "website", "tag": "Business Websites", "headline": "Your website should bring enquiries, not just sit there",
                "accent_word": "bring enquiries", "sub": "Fast, mobile-first sites with booking and WhatsApp built in.",
                "visual": {"domain": "sharmadental.in", "brand": "Sharma Dental", "hero": "Gentle dental care, book in 30 seconds",
                           "button": "Book a visit", "features": ["Online booking", "WhatsApp chat", "Google reviews"]},
                "cta": "Need a website? Let's talk", "site": "www.zapiqo.com"},
    "app": {"service": "app", "tag": "Mobile Apps", "headline": "Your regulars deserve their own app",
            "accent_word": "own app", "sub": "Orders, bookings and loyalty points in one tap.",
            "visual": {"app_name": "FreshMart", "greeting": "Hi Priya, what's for today?",
                       "tiles": ["Order groceries", "My rewards", "Book delivery", "Offers"], "screen2": "Your orders",
                       "list": ["Weekly veggies", "Milk & bread", "Festive box"], "button": "Order again"},
            "cta": "Want an app? Send a DM", "site": "www.zapiqo.com"},
    "whatsapp_bot": {"service": "whatsapp_bot", "tag": "AI WhatsApp Bot", "headline": "Replies at 11 PM, so you don't have to",
                     "accent_word": "11 PM", "sub": "",
                     "visual": {"business": "Glow Salon", "chat": [
                         {"from": "customer", "text": "Hi, is a haircut slot free tomorrow evening?"},
                         {"from": "bot", "text": "Hi! Yes - 5:30 PM and 7 PM are free. Which one suits you?"},
                         {"from": "customer", "text": "7 PM please"},
                         {"from": "bot", "text": "Done! Booked for 7 PM. I'll remind you 2 hours before."}]},
                     "cta": "Want this on your WhatsApp?", "site": "www.zapiqo.com"},
    "chatbot": {"service": "chatbot", "tag": "Website Chatbot", "headline": "Answer every visitor while you sleep",
                "accent_word": "every visitor", "sub": "",
                "visual": {"domain": "urbanstays.com", "business": "Urban Stays", "bot_name": "Urban Stays assistant",
                           "chat": [{"from": "visitor", "text": "Do you have a room for 2 this weekend?"},
                                    {"from": "bot", "text": "Yes! Deluxe room, Sat-Sun. Want me to hold it?"},
                                    {"from": "visitor", "text": "Yes please"}]},
                "cta": "Add a chatbot to your site", "site": "www.zapiqo.com"},
    "automation": {"service": "automation", "tag": "AI Automation", "headline": "Stop copying leads into Excel by hand",
                   "accent_word": "by hand", "sub": "",
                   "visual": {"title": "Runs on its own, every day", "steps": ["New enquiry on your website",
                              "AI sorts it and replies on WhatsApp", "Lead saved to Google Sheet + CRM", "Your team gets a ping"],
                              "result": "About 2 hours saved every day"},
                   "cta": "Automate your busywork", "site": "www.zapiqo.com"},
    "tips": {"service": "website", "format": "tips", "tag": "Website Tips", "headline": "3 signs your website is losing customers",
             "accent_word": "losing customers", "tips": ["It takes more than 3 seconds to open on a phone",
                                                         "There's no way to book or ask a question after hours",
                                                         "Your WhatsApp number is hard to find"],
             "cta": "Want us to check yours? DM", "site": "www.zapiqo.com"},
}

if __name__ == "__main__":
    for name, c in SAMPLES.items():
        print(render(c, None, DATA / "posters" / f"sample_{name}.png"))
