"""Project orchestration for both modes. Each project lives in data/projects/<id>/project.json."""
import datetime, html, json, os, shutil, time, traceback
from . import common as C, audio, story, qa

E = html.escape

def pdir(pid):
    return os.path.join(C.PROJECTS, pid)

def load(pid):
    return C.jload(os.path.join(pdir(pid), "project.json"), {})

def save(p):
    p["updated"] = time.time()
    C.jsave(os.path.join(pdir(p["id"]), "project.json"), p)

def client_of(p):
    c = C.jload(os.path.join(C.CLIENTS, p["client"], "client.json"), {})
    lp = os.path.join(C.CLIENTS, p["client"], "logo.png")
    c["logo_path"] = lp if os.path.exists(lp) else None
    ip = os.path.join(C.CLIENTS, p["client"], "influencer.png")
    c["influencer_path"] = ip if os.path.exists(ip) else None
    return c

def new_project(client_slug, mode, langs, brief, seconds=60, voice="Kore", style="neon", gender="female",
                topic="", example=""):
    pid = datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + mode
    os.makedirs(pdir(pid), exist_ok=True)
    p = {"id": pid, "client": client_slug, "mode": mode, "langs": langs, "brief": brief, "seconds": seconds,
         "voice": voice, "gender": gender, "topic": topic, "example": example, "style": style, "stage": "new", "log": [], "outputs": {}, "created": time.time()}
    save(p)
    return p

def logger(p):
    def log(msg):
        q = load(p["id"]); q.setdefault("log", []).append(time.strftime("%H:%M:%S ") + str(msg)); q["log"] = q["log"][-300:]
        save(q); print(msg, flush=True)
    return log

def set_stage(pid, stage, **kw):
    q = load(pid); q["stage"] = stage; q.update(kw); save(q)

def outdir(p, client):
    d = os.path.join(C.OUTROOT, client.get("name", p["client"]), p["id"])
    os.makedirs(d, exist_ok=True)
    return d

# ======================= STORY =======================
def story_script(pid):
    p = load(pid); log = logger(p); c = client_of(p)
    set_stage(pid, "writing")
    try:
        first = p["langs"][0]
        s0 = story.write_script(c, p["brief"], first, p["seconds"], log, p.get("topic", ""), p.get("example", ""))
        C.jsave(os.path.join(pdir(pid), f"script_{first}.json"), s0)
        for L in p["langs"][1:]:
            log(f"Translating story to {C.LANGS[L][0]}…")
            C.jsave(os.path.join(pdir(pid), f"script_{L}.json"), story.translate_script(s0, L, log))
        set_stage(pid, "script_ready")
        log("Script ready — read it, edit if you like, then press Make video.")
    except Exception as e:
        log("ERROR: " + str(e)); set_stage(pid, "error")

def ensure_voice(p, L, sc, log):
    """voice-over for one language (re-made only when narration or voice changed) -> cleaned, paced timing"""
    pid = p["id"]
    tf = os.path.join(pdir(pid), f"timing_{L}.json"); vf = os.path.join(pdir(pid), f"voice_{L}.wav")
    v = p.get("voice", "Kore")
    key = json.dumps([x["narration"] for x in sc["scenes"]] + [v, C.VOICE_TEMPO.get(v, 1.0)], ensure_ascii=False)
    vmeta = os.path.join(pdir(pid), f"voice_{L}.json")
    old = C.jload(vmeta, {}) or {}
    same_voice = os.path.exists(vf) and old.get("for") == key
    narr = [x["narration"] for x in sc["scenes"]]
    if same_voice and os.path.exists(tf):
        timing = C.jload(tf)
    else:
        revoiced = False
        if (not same_voice and os.path.exists(vf) and os.path.exists(tf) and old.get("narr")
                and old.get("voice") == v):   # only some lines changed: keep the approved take, re-make those lines
            try:
                revoiced = story.revoice_changed(pdir(pid), L, sc, v, old["narr"], C.jload(tf), log)
            except Exception as e:
                log(f"[{L}] partial re-voice failed ({e}) — making the whole voice-over again")
        if not same_voice and not revoiced:
            log(f"[{L}] making the voice-over ({v})…")
        story.make_voice(pdir(pid), L, sc, v, log, align_only=same_voice or revoiced)
        C.jsave(vmeta, {"for": key, "narr": narr, "voice": v}); timing = C.jload(tf)
    try:
        return story.padded_voice(pdir(pid), L, sc, timing, log)
    except story.CrackleError as e:   # step 3: a fresh take from the TTS, then check again
        log(f"[{L}] {e} — making a fresh voice-over take…")
        story.make_voice(pdir(pid), L, sc, v, log)
        C.jsave(vmeta, {"for": key, "narr": narr, "voice": v})
        try:
            return story.padded_voice(pdir(pid), L, sc, C.jload(tf), log)
        except story.CrackleError as e2:
            raise RuntimeError(f"{e2} even after a fresh take — video NOT made. Try another voice or tomorrow's TTS quota.")

def story_voice(pid):
    """Step before the video: make every language's voice-over so the owner can listen first."""
    p = load(pid); log = logger(p)
    set_stage(pid, "voicing")
    try:
        prev = {}
        for L in p["langs"]:
            sc = C.jload(os.path.join(pdir(pid), f"script_{L}.json"))
            if not sc or not sc.get("scenes"):
                raise RuntimeError(f"[{L}] script not ready — write the script first")
            ensure_voice(p, L, sc, log)
            mp3 = os.path.join(pdir(pid), f"voice_{L}_preview.mp3")
            C.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(pdir(pid), f"voice_{L}_paced.wav"), "-b:a", "192k", mp3])
            prev[L] = mp3
        set_stage(pid, "voice_ready", voice_previews=prev)
        log("Voice-over ready — listen to it. If it sounds right, press 'Make video'.")
    except Exception as e:
        log("ERROR: " + str(e)); log(traceback.format_exc()[-600:]); set_stage(pid, "error")

def story_make(pid):
    p = load(pid); log = logger(p); c = client_of(p)
    set_stage(pid, "making")
    try:
        od = outdir(p, c); outs = {}
        for L in p["langs"]:
            sc = C.jload(os.path.join(pdir(pid), f"script_{L}.json"))
            if not sc or not sc.get("scenes"):
                raise RuntimeError(f"[{L}] script not ready — write the script first")
            timing = ensure_voice(p, L, sc, log)
            log(f"[{L}] building animation…")
            hf, total, sfx, b0 = story.build(pdir(pid), c, L, sc, timing, log)
            vid = os.path.join(pdir(pid), f"vid_{L}.mp4"); C.hf_render(hf, vid, log)
            mixw = os.path.join(pdir(pid), f"mix_{L}.wav")
            lu = audio.mix(os.path.join(pdir(pid), f"voice_{L}_paced.wav"), C.settings().get("music_story", "placeit_world"),
                           total, b0, sfx, mixw, music_vol=0.22, log=log)
            fin = os.path.join(pdir(pid), f"{L}.mp4"); C.mux(vid, mixw, fin)
            th = story_thumb(pdir(pid), c, L, sc)
            vpaced = os.path.join(pdir(pid), f"voice_{L}_paced.wav")
            rep = qa.report(fin, vpaced, [x["narration"] for x in sc["scenes"]], L, hf, os.path.join(pdir(pid), f"qa_{L}"), log)
            outs[L] = {"video": fin, "thumb": th, "loudness": lu, "qa": rep,
                       **stems(pdir(pid), L, vpaced, C.settings().get("music_story", "placeit_world"), total, 0.22)}
            log(f"[{L}] done: {total:.1f}s, loudness {lu[0]} LUFS")
        set_stage(pid, "preview", outputs=outs)
        log("Preview ready — watch it, then press Approve to deliver.")
    except Exception as e:
        log("ERROR: " + str(e)); log(traceback.format_exc()[-800:]); set_stage(pid, "error")

def stems(d, L, voice, music, total, vol):
    """voice-only and music-only MP3s so the owner can check by ear where any sound comes from"""
    v = os.path.join(d, f"stem_voice_{L}.mp3"); m = os.path.join(d, f"stem_music_{L}.mp3")
    C.run(["ffmpeg", "-v", "error", "-y", "-i", voice, "-b:a", "160k", v])
    C.run(["ffmpeg", "-v", "error", "-y", "-i", audio.clean_music(music), "-t", f"{total:.2f}", "-af",
           f"volume={vol},afade=t=in:d=0.4,afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2", "-b:a", "160k", m])
    return {"stem_voice": v, "stem_music": m}

def story_thumb(d, c, L, sc):
    font = C.LANGS[L][3]; acc = c.get("color1") or "#5b5bf0"
    a = C.ASSETS.replace("\\", "/")
    logo = f'<img class="lg" src="{C.furl(c["logo_path"])}">' if c.get("logo_path") else f'<b class="lgt">{E(c.get("name",""))}</b>'
    t = sc.get("thumb", {})
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>{C.fonts_css(C.furl(C.ASSETS) + "/fonts")}
*{{margin:0;padding:0;box-sizing:border-box}}body{{width:1080px;height:1920px;overflow:hidden;font-family:{font},ZPop;
background:radial-gradient(circle at 50% 40%,#1b2560,#0b1236 60%,#070b24);color:#fff;position:relative}}
.lgw{{position:absolute;left:40px;top:300px;background:#fff;border-radius:24px;padding:12px 20px}}.lg{{height:80px;display:block}}.lgt{{font:900 50px ZPop;color:{acc}}}
.rb{{position:absolute;left:330px;top:470px;width:420px;height:483px}}
.t{{position:absolute;left:40px;right:40px;top:1010px;text-align:center}}.l1{{font:900 96px {font},ZPop;line-height:1.2}}
.l2{{display:inline-block;margin-top:14px;font:900 116px {font},ZPop;color:#1d2142;background:#ffe34d;padding:6px 34px 16px;border-radius:24px;transform:rotate(-2deg);box-shadow:0 16px 40px rgba(0,0,0,.4)}}
i{{position:absolute;width:5px;height:5px;border-radius:50%;background:#fff;opacity:.5}}
</style></head><body>{''.join(f'<i style="left:{(k*137)%1080}px;top:{(k*251)%1500}px"></i>' for k in range(50))}
<div class="lgw">{logo}</div>{story.robot("rb", acc)}
<div class="t"><div class="l1">{E(t.get("line1",""))}</div><div class="l2">{E(t.get("line2",""))}</div></div></body></html>"""
    hp = os.path.join(d, f"thumb_{L}.html"); open(hp, "w", encoding="utf-8").write(page)
    out = os.path.join(d, f"{L}_THUMBNAIL.png"); C.chrome_shot(hp, out)
    return out

# ======================= DELIVERY =======================
def deliver(pid):
    p = load(pid); log = logger(p); c = client_of(p)
    od = outdir(p, c)
    for L, o in p.get("outputs", {}).items():
        base = f"{slugname(c)}_{p['mode']}_{L}"
        shutil.copy(o["video"], os.path.join(od, base + ".mp4"))
        if o.get("thumb") and os.path.exists(o["thumb"]):
            shutil.copy(o["thumb"], os.path.join(od, base + "_THUMBNAIL.png"))
        sc = C.jload(os.path.join(pdir(pid), f"script_{L}.json"), {}) or C.jload(os.path.join(pdir(pid), "script.json"), {}) or {}
        cap = sc.get("post_caption") or (sc.get("langs", {}).get(L, {}) or {}).get("caption", "")
        tags = sc.get("hashtags") or (sc.get("langs", {}).get(L, {}) or {}).get("hashtags", [])
        open(os.path.join(od, base + "_CAPTION.txt"), "w", encoding="utf-8").write(
            cap + "\n\n" + " ".join("#" + h.lstrip("#") for h in tags) + "\n")
    shutil.copy(os.path.join(C.ROOT, "CREDITS_TEMPLATE.md"), os.path.join(od, "CREDITS.md"))
    set_stage(pid, "delivered", delivered_to=od)
    log(f"Delivered to {od}")
    return od

def slugname(c):
    return C.slug(c.get("name", "client")).replace("-", "_")

# ======================= INFLUENCER =======================
from . import influencer as INF

def inf_script(pid):
    p = load(pid); log = logger(p); c = client_of(p)
    set_stage(pid, "writing")
    try:
        s = INF.write_script(c, p["brief"], p["langs"], log, p.get("gender", "female"), p.get("topic", ""), p.get("example", ""))
        C.jsave(os.path.join(pdir(pid), "script.json"), s)
        C.jsave(os.path.join(pdir(pid), "prompts.json"), INF.flow_prompts(c, s, p["langs"], p.get("gender", "female")))
        set_stage(pid, "script_ready")
        log("Script + Flow prompts ready. Check the lines, then press 'Start Flow step'.")
    except Exception as e:
        log("ERROR: " + str(e)); set_stage(pid, "error")

def inf_prompts_refresh(pid):
    p = load(pid); c = client_of(p); s = C.jload(os.path.join(pdir(pid), "script.json"))
    C.jsave(os.path.join(pdir(pid), "prompts.json"), INF.flow_prompts(c, s, p["langs"], p.get("gender", "female")))

def inf_flow_start(pid):
    inf_prompts_refresh(pid)
    set_stage(pid, "flow", flow_since=time.time(), clips={}, missing=[f"{l}{i}" for l in load(pid)["langs"] for i in range(1, 5)])
    logger(load(pid))("Flow step started — Ad Studio is watching your Downloads folder for the clips.")

def inf_import(pid):
    p = load(pid)
    if p.get("stage") != "flow":
        return
    log = logger(p); s = C.jload(os.path.join(pdir(pid), "script.json"))
    mp, missing = INF.import_clips(pdir(pid), s, p["langs"], p.get("flow_since", 0), log)
    q = load(pid); q["clips"] = mp; q["missing"] = missing; save(q)
    if not missing:
        set_stage(pid, "clips_ready"); log("All clips received — press 'Make video'.")

def inf_make(pid):
    p = load(pid); log = logger(p); c = client_of(p)
    set_stage(pid, "making")
    try:
        s = C.jload(os.path.join(pdir(pid), "script.json")); outs = {}
        for L in p["langs"]:
            log(f"[{L}] building motion graphics…")
            hf, total, talk, sfx = INF.build(pdir(pid), c, s, L, log)
            vid = os.path.join(pdir(pid), f"vid_{L}.mp4"); C.hf_render(hf, vid, log)
            mixw = os.path.join(pdir(pid), f"mix_{L}.wav")
            lu = audio.mix(os.path.join(pdir(pid), f"voice_{L}.wav"), C.settings().get("music_ad", "stylz"), total, talk, sfx, mixw, 0.30, log=log)
            fin = os.path.join(pdir(pid), f"{L}.mp4"); C.mux(vid, mixw, fin)
            th = INF.thumb(pdir(pid), c, s, L)
            vf = os.path.join(pdir(pid), f"voice_{L}.wav")
            rep = qa.report(fin, vf, s["langs"][L]["lines"], L, hf, os.path.join(pdir(pid), f"qa_{L}"), log)
            outs[L] = {"video": fin, "thumb": th, "loudness": lu, "qa": rep,
                       **stems(pdir(pid), L, vf, C.settings().get("music_ad", "stylz"), total, 0.30)}
            log(f"[{L}] done: {total:.1f}s, loudness {lu[0]} LUFS")
        set_stage(pid, "preview", outputs=outs)
        log("Preview ready — watch it, then press Approve to deliver.")
    except Exception as e:
        log("ERROR: " + str(e)); log(traceback.format_exc()[-800:]); set_stage(pid, "error")
