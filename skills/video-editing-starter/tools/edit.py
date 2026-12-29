#!/usr/bin/env python3
"""edit: a video from raw footage to a finished file, one step at a time.

  edit doctor                                    is everything installed?
  edit new <project> CLIP [CLIP ...] [--shape 9:16] [--style NAME]
                                                 start a project (a bare name goes in ~/reels). Clips are only read, never changed
  edit listen <project>                          write down every word with its time -> cut.txt, one line per phrase
  edit cut <project>                             make the cut from cut.txt: picture, clean voice, word times
  edit build <project>                           put captions, graphics, sound and music on it
  edit look <project> [1.5,3,8]                  stills of the finished frame -> qa/look.jpg
  edit render <project> [--draft] [--smooth]     the video -> renders/final.mp4 (--smooth: real motion blur, 4 times slower)
  edit verify <project>                          prove it: every word there, loudness, black frames, phone view
  edit deliver <project> [folder]                final file, a small preview and an .srt

  edit study LINK|FILE [--name NAME] [--from S] [--to S] [--crop x,y,w,h]
                                                 take apart a video you like -> ~/reels/studies/NAME
  edit style new NAME [--from STUDY]             start a style of your own -> ~/reels/styles/NAME
  edit style save <project> NAME                 keep a project's style for the next video
  edit styles                                    your styles, and the ready-made ones
  edit fonts                                     the fonts you can name in style.json
  edit compare <project> STUDY [--at 1,3] [--ref-at 1,3]
                                                 your frames under theirs -> qa/compare.jpg

Shapes: 9:16 (Reels, TikTok, Shorts), 16:9 (YouTube), 1:1, 4:5.
"""
import os
os.environ.update(GLOG_minloglevel="3", TF_CPP_MIN_LOG_LEVEL="3")
import glob, json, re, shutil, subprocess as sp, sys
from concurrent.futures import ThreadPoolExecutor

SK = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SHARED = next((p for p in (os.path.join(os.path.dirname(SK), "reels-shared"), os.path.expanduser("~/.claude/skills/reels-shared")) if os.path.isdir(p)), None)
HOME = os.path.expanduser(os.environ.get("REELS_HOME") or "~/reels")
HFV = "0.10.41"
SHAPES = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
RATES = [(24000, 1001), (24, 1), (25, 1), (30000, 1001), (30, 1)]
BT709 = ["-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0"]      # says "normal colour" in the file itself
FILLERS = {"um", "uh", "uhm", "umm", "er", "erm", "hmm", "mm"}
VOICE = ("highpass=f=80:p=2,equalizer=f=220:t=q:w=1:g=-1.5,equalizer=f=3800:t=q:w=0.9:g=2,deesser=i=0.25,"
         "acompressor=threshold=-26dB:ratio=2.6:attack=8:release=140:makeup=2")


# ---------- small helpers ----------
def die(m): sys.exit("STOP: " + m)
def out(*a, **k): return sp.run([str(x) for x in a], capture_output=True, text=True, **k)
def load(p, d=None): return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d
def read(p, d=""): return open(p, encoding="utf-8").read() if os.path.exists(p) else d
def write(p, s): os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True); open(p, "w", encoding="utf-8").write(s)
def save(p, o, **k): write(p, json.dumps(o, ensure_ascii=False, **k) + "\n")


def ff(*a):
    r = sp.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], stderr=sp.PIPE, text=True)
    if r.returncode: die("ffmpeg failed: " + (r.stderr.strip().splitlines() or ["no message"])[-1] + "\n  " + " ".join(map(str, a))[:400])


def lufs(p):
    r = out("ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-").stderr
    i, k = re.findall(r"I:\s+(-?[\d.]+) LUFS", r), re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", r)
    return float(i[-1]) if i else -70.0, float(k[-1]) if k and k[-1] != "-inf" else -99.0


def samples(p, rate=16000, ch=1):
    import numpy as np
    x = np.frombuffer(sp.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", str(ch), "-ar", str(rate), "-"], capture_output=True, check=True).stdout, np.float32)
    return x if ch == 1 else x.reshape(-1, ch)


def probe(p):
    """Size as it is shown (phones store the turn separately), frame rate, length, sound, HDR."""
    j = json.loads(out("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p).stdout or "{}")
    v = next((s for s in j.get("streams", []) if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in j.get("streams", []) if s["codec_type"] == "audio"), None)
    if not v: die(f"{p} has no picture in it, or is not a video")
    w, h = v["width"], v["height"]
    if any(abs(int(d.get("rotation", 0))) in (90, 270) for d in v.get("side_data_list", [])): w, h = h, w
    n, d = map(int, (v.get("avg_frame_rate") if v.get("avg_frame_rate", "0/0") != "0/0" else v["r_frame_rate"]).split("/"))
    return {"w": w, "h": h, "fps": n / max(1, d), "dur": float(j["format"]["duration"]), "audio": int(a["channels"]) if a else 0,
            "hdr": v["color_transfer"] if v.get("color_transfer") in ("arib-std-b67", "smpte2084") else None}


def alen(p): return float(out("ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=duration", "-of", "csv=p=0", p).stdout.strip() or 0) if os.path.exists(p) else 0


def rate(fps):
    """The frame rate to finish in: the clip's own, or half of a 50 or 60."""
    while fps > 31: fps /= 2
    return min(RATES, key=lambda r: abs(r[0] / r[1] - fps))


def hf(*a, cwd=None):
    """One pinned copy of the renderer, found once and then run directly."""
    for i in range(2):
        for p in glob.glob(os.path.expanduser("~/.npm/_npx/*/node_modules/hyperframes/package.json")):
            if load(p).get("version") == HFV:
                return out("node", os.path.join(os.path.dirname(p), "bin", "hyperframes.mjs"), *a, cwd=cwd)
        if i == 0: out("npx", "--yes", f"hyperframes@{HFV}", "--version")
    die(f"the renderer, hyperframes {HFV}, could not be fetched with npx. Check the internet connection and that `node -v` says 22 or higher")


def hdr_lut(kind, o):
    """A colour table that turns HDR (iPhones film in it) into normal colour, so any ffmpeg can do it. The brightness follows what a Mac makes of the same clip, a touch lighter, and highlights roll off."""
    import numpy as np
    n = 65; g = np.linspace(0, 1, n); b, gr, rd = np.meshgrid(g, g, g, indexing="ij"); x = np.stack([rd, gr, b], -1).reshape(-1, 3)      # red changes fastest, as .cube wants
    if kind == "smpte2084":
        m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 32, 3424 / 4096, 2413 / 128, 2392 / 128; e = x ** (1 / m2); L = 10000 * (np.maximum(e - c1, 0) / (c2 - c3 * e)) ** (1 / m1)
    else:
        A, B, C = .17883277, .28466892, .55991073; e = np.where(x <= .5, x * x / 3, (np.exp((x - C) / A) + B) / 12); y = e @ np.array([.2627, .678, .0593]); L = 1000 * e * np.maximum(y, 1e-6)[:, None] ** .2
    L = np.minimum(L, 1000) / 1000 @ np.array([[1.6605, -.5876, -.0728], [-.1246, 1.1329, -.0083], [-.0182, -.1006, 1.1187]]).T
    k = 3.3; m = np.maximum(L.max(1, keepdims=True), 1e-6); L = np.maximum(L * k * (1 + m / k) / (1 + k * m), 0)
    write(o, f"LUT_3D_SIZE {n}\n" + "\n".join("%.5f %.5f %.5f" % tuple(v) for v in np.clip(L, 0, 1) ** (1 / 2.4)) + "\n")


def place(p):
    p = os.path.expanduser(p)
    return p if "/" in p or p in (".", "..") else os.path.join(HOME, p)


def quiet(p):
    """For every 10 ms of a voice: is it quiet, and how loud is it next to normal talking (dB)?"""
    import numpy as np
    x = samples(p); m = len(x) // 160; q = np.ones(m, bool); lv = np.full(m, -99.0)
    for y in (x, np.diff(x, prepend=0) - np.roll(np.diff(x, prepend=0), 1)):          # the whole voice, then only its hiss, so a soft "s" at the end of a word counts as sound
        db = 20 * np.log10(np.sqrt((y[:m * 160].reshape(m, 160) ** 2).mean(1)) + 1e-9); top = np.percentile(db, 95)
        q &= db < max(np.percentile(db, 8) + 6, top - 30); lv = np.maximum(lv, np.convolve(db - top, np.ones(5) / 5, "same"))
    return q, lv


def words_of(s): return re.sub(r"[^\w' ]", "", s.lower().replace("’", "'").replace("-", " ")).split()


def tile(files, o, cols, w, labels=None):
    import cv2, numpy as np
    im = []
    for i, f in enumerate(files):
        x = cv2.imread(f) if isinstance(f, str) else f
        x = cv2.resize(x, (w, round(x.shape[0] * w / x.shape[1])), interpolation=cv2.INTER_AREA)
        if labels:
            x = cv2.copyMakeBorder(x, 24, 0, 0, 4, cv2.BORDER_CONSTANT, value=(20, 20, 20)); cv2.putText(x, labels[i], (5, 17), cv2.FONT_HERSHEY_SIMPLEX, .48, (0, 220, 255), 1, cv2.LINE_AA)
        im.append(x)
    h = max(x.shape[0] for x in im); W = max(x.shape[1] for x in im)
    im = [cv2.copyMakeBorder(x, 0, h - x.shape[0], 0, W - x.shape[1], cv2.BORDER_CONSTANT, value=(20, 20, 20)) for x in im]
    while len(im) % cols: im.append(np.full_like(im[0], 20))
    cv2.imwrite(o, np.vstack([np.hstack(im[i:i + cols]) for i in range(0, len(im), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print("look at", os.path.abspath(o))


_model = {}
def transcribe(p, c):
    """Every word with its start and end, on this computer. Nothing is uploaded."""
    from faster_whisper import WhisperModel
    lang = c.get("language") or "en"; name = c.get("model") or ("small.en" if lang == "en" else "small")
    if name not in _model:
        print(f"listening with {name} (the first time, the model is downloaded once, about 500 MB)" if not glob.glob(os.path.expanduser(f"~/.cache/huggingface/hub/*faster-whisper-{name}")) else f"listening with {name}", flush=True)
        _model[name] = WhisperModel(name, device="cpu", compute_type="int8")
    W = []
    for s in _model[name].transcribe(p, word_timestamps=True, condition_on_previous_text=False, initial_prompt=c.get("names_said") or None, language=None if lang == "auto" else lang)[0]:
        for w in s.words or []:
            x = w.word.strip()
            if W and re.match(r"[,.\-%'’]", x): W[-1][0] += x; W[-1][2] = round(w.end, 3)      # "130" + ",000" is one word
            elif x: W.append([x, round(w.start, 3), round(w.end, 3)])
    return W


def cfg():
    c = load("edit.json") or die("no edit.json here. Start with: edit new")
    c["clips"] = {n: os.path.expanduser(p) for n, p in c["clips"].items()}
    return c


# ---------- doctor ----------
def doctor():
    bad = 0
    def line(ok, name, fix, need=True):
        nonlocal bad
        print(("ok      " if ok else "MISSING " if need else "optional") + "  " + name + ("" if ok else "   ->  " + fix)); bad += need and not ok
    has = shutil.which
    line(has("ffmpeg") and has("ffprobe"), "ffmpeg: cuts, sound, files", "brew install ffmpeg")
    if has("ffmpeg"): v = re.search(r"version n?(\d+)", out("ffmpeg", "-version").stdout); line(not v or int(v[1]) >= 7, "ffmpeg is new enough", "brew upgrade ffmpeg (7 or newer)")
    n = out("node", "-v").stdout.strip() if has("node") else ""
    line(n and int(n[1:].split(".")[0]) >= 22, f"node {n}: runs the renderer", "brew install node (22 or newer)")
    try:
        import cv2, mediapipe, faster_whisper, numpy; ok = True
    except Exception: ok = False
    line(ok, "Python parts: transcript, face, pictures", "run ./install.sh from the video-editing-starter folder")
    line(SHARED, "reels-shared: sounds, music, burns, cutout, phone view", "run ./install.sh from the video-editing-starter folder")
    line(ytdlp(), "yt-dlp: gets a video from a link to study", "run ./install.sh, or save the video yourself and give the file")
    line(has("swiftc"), "Xcode tools: cut a person out, read text in a video you study", "xcode-select --install", sys.platform == "darwin")
    line(glob.glob(os.path.expanduser(f"~/.npm/_npx/*/node_modules/hyperframes")), "hyperframes: the renderer", f"fetched by itself on the first build (npx hyperframes@{HFV})", False)
    line(glob.glob(os.path.expanduser("~/.claude/skills/*/.installed-by-reels-edit")), "the ready-made styles", "run ./install.sh from the video-editing-starter folder", False)
    line(shutil.disk_usage(os.path.expanduser("~")).free > 15e9, "15 GB of free disk", "free some space: footage and renders are big", False)
    print("\n" + ("Ready." if not bad else f"{bad} thing(s) to install first.")); sys.exit(1 if bad else 0)


def ytdlp():
    return next((p for p in (os.path.join(os.path.dirname(sys.executable), "yt-dlp"), shutil.which("yt-dlp")) if p and os.path.exists(p)), None)


# ---------- styles ----------
def style_dir(name):
    for p in (os.path.expanduser(name) if "/" in name else "", os.path.join(HOME, "styles", name), os.path.join(SK, "starter", "styles", name)):
        if p and os.path.exists(os.path.join(p, "style.json")): return p
    die(f"no style called '{name}'. See: edit styles")


def font_places(): return [os.path.join(os.getcwd(), "style/fonts"), f"{SK}/assets/fonts"] + sorted(glob.glob(os.path.join(os.path.dirname(SHARED or SK), "*", "assets", "fonts")))


def styles():
    mine = sorted(glob.glob(os.path.join(HOME, "styles", "*", "style.json")))
    print("Your styles (~/reels/styles), used with --style NAME:" if mine else "You have no styles of your own yet. Make one: edit style new NAME")
    for p in mine: print("  ", os.path.basename(os.path.dirname(p)), "-", load(p).get("about", ""))
    print("Comes with this skill:"); [print("  ", os.path.basename(os.path.dirname(p)), "-", load(p).get("about", "")) for p in sorted(glob.glob(f"{SK}/starter/styles/*/style.json"))]
    ready = sorted(os.path.dirname(p) for p in glob.glob(os.path.join(os.path.dirname(SK), "*", ".installed-by-reels-edit")))
    print("\nReady-made styles. Each is its own skill with its own tools; ask Claude for one by name:"); print("  ", ", ".join(os.path.basename(p) for p in ready if os.path.basename(p) not in ("reels-shared", "motion-toolkit")) or "none installed")


def fonts():
    seen = {}
    for d in font_places():
        for f in sorted(glob.glob(d + "/*")):
            if f.lower().endswith((".ttf", ".otf", ".woff2")): seen.setdefault(os.path.basename(f), f)
    print("Put one of these file names in style.json under fonts. All are open fonts, free to use in videos.\nFor another one, put its file in the style's own fonts folder.\n"); [print("  ", n) for n in sorted(seen, key=str.lower)]


def style(a):
    if len(a) >= 2 and a[0] == "new":
        name, ref = a[1], opt(a, "--from"); d = os.path.join(HOME, "styles", name)
        if not re.fullmatch(r"[\w-]+", name): die("use letters, numbers and dashes in the name")
        if os.path.exists(d): die(f"{d} is already there")
        study = study_dir(ref) if ref else None
        shutil.copytree(f"{SK}/starter/styles/clean-start", d); s = load(d + "/style.json"); s["name"] = name; s["about"] = "one line on how it looks"
        note = ""
        if study:
            p = load(study + "/study.json"); s["learned_from"] = p.get("link") or os.path.basename(study); K = p["captions"]; W, H = p["size"]; k = SHAPES["9:16" if H > W else "16:9"][1] / 1920
            if K.get("present", 0) >= .2 and K.get("line_px"):
                C = s["captions"]; C["size"] = int(round(K["line_px"] * 1.25 * k)); C["y" if H > W else "y_wide"] = round(K["y_any"], 3); C["words"] = max(1, int(K["words"])); C["case"] = "upper" if K["upper"] > .8 else "said"
                C["show"] = "word" if K["reveal"] == "word" else "group"; C["box"] = hexc(K["box_rgb"]) if K.get("boxed") else None
                if K.get("text_rgb"): s["colors"]["ink"] = hexc(K["text_rgb"])
                if K.get("accent_rgb"): s["colors"]["accent"] = hexc(K["accent_rgb"][0])
            s["cuts"]["pause"] = .2 if p["rhythm"]["shot_len"]["median"] < 1.5 else .35
            shutil.copy(study + "/brief.md", d + "/brief.md"); note = f"\nThe numbers it measured are in style.json. They are a first guess: check them against {study}/frames.jpg, then fill in STYLE.md from brief.md."
        save(d + "/style.json", s, indent=1); write(d + "/STYLE.md", read(d + "/STYLE.md").replace("clean-start", name))
        print("made", d, note, f"\nuse it: edit new my-video CLIP --style {name}")
    elif len(a) >= 3 and a[0] == "save":
        src, d = os.path.join(place(a[1]), "style"), os.path.join(HOME, "styles", a[2])
        if not os.path.exists(src + "/style.json"): die("that project has no style folder")
        if os.path.exists(d) and "--replace" not in a: die(f"{d} is already there. Add --replace to write over it")
        if os.path.exists(d): shutil.rmtree(d)
        shutil.copytree(src, d); s = load(d + "/style.json"); s["name"] = a[2]; save(d + "/style.json", s, indent=1); print("saved", d)
    else: print(__doc__)


def hexc(rgb): return "#%02x%02x%02x" % tuple(int(x) for x in rgb)


# ---------- new ----------
def new(project, a):
    shape = opt(a, "--shape") or "9:16"; name = opt(a, "--style") or "clean-start"; clips = [os.path.abspath(os.path.expanduser(x)) for x in plain(a, ("--shape", "--style"))]
    if shape not in SHAPES: die("shape is one of " + ", ".join(SHAPES))
    if not clips: die("give at least one video file")
    if os.path.exists(os.path.join(project, "edit.json")): die(f"{project} already exists")
    for c in clips:
        if not os.path.exists(c): die("not found: " + c)
    src = style_dir(name); C = {}
    for p in clips:
        i = probe(p); n = k = re.sub(r"[^\w-]+", "-", os.path.splitext(os.path.basename(p))[0]).strip("-") or "clip"; q = 2
        while n in C: n = f"{k}-{q}"; q += 1
        C[n] = p; print(f"{n}: {i['w']}x{i['h']}, {i['fps']:.2f} fps, {i['dur']:.1f} s, {'sound ok' if i['audio'] else 'NO SOUND'}{', HDR (it will be turned into normal colour)' if i['hdr'] else ''}")
        W, H = SHAPES[shape]; got = min(i["w"] / W, i["h"] / H)
        if got < .95: print(f"  note: it fills {shape} at {got:.0%} of full size, so it will look a little soft")
    os.makedirs(project, exist_ok=True); os.chdir(project)
    for d in ("cut", "qa", "renders", "assets/img"): os.makedirs(d, exist_ok=True)
    shutil.copytree(src, "style", dirs_exist_ok=True)
    for f in ("scenes.html", "scenes.js", "sound.json"): shutil.copy(f"{SK}/starter/{f}", f)
    save("edit.json", {"title": os.path.basename(os.getcwd()), "shape": shape, "clips": C, "names_said": "", "fix": {}, "language": "en", "speed": 1, "burns": []}, indent=1)
    print("made", os.getcwd(), "\nnext: edit listen", os.path.basename(os.getcwd()))


# ---------- listen ----------
def listen():
    import numpy as np
    from difflib import SequenceMatcher
    c = cfg(); st = load("style/style.json"); gap = max(.3, st["cuts"].get("pause", .35)); L = []
    if os.path.exists("cut.txt"): shutil.copy("cut.txt", "cut/cut.before.txt"); print("cut.txt was already there: the old one is kept as cut/cut.before.txt")
    for n, p in c["clips"].items():
        i = probe(p)
        if not i["audio"]: die(f"{n} has no sound. If the microphone recorded to a separate file, join the two first")
        x = samples(p, 16000, i["audio"]); x = x[:, None] if x.ndim == 1 else x
        lv = [20 * np.log10(np.sqrt((x[:, k] ** 2).mean()) + 1e-9) for k in range(x.shape[1])]; k = int(np.argmax(lv))      # one mic is often on one side only
        if max(lv) < -60: die(f"{n} is silent ({max(lv):.0f} dB). Check which microphone recorded")
        ff("-i", p, "-vn", "-af", f"pan=mono|c0=c{k}", "-ar", "48000", "-c:a", "pcm_s16le", f"cut/{n}.wav")
        W = transcribe(f"cut/{n}.wav", c); q = quiet(f"cut/{n}.wav")[0]
        for w in W:                                       # the transcript often stretches a word over the pause next to it: pull it back to where the sound is
            a, b = int(w[1] * 100), min(int(w[2] * 100), len(q) - 1)
            while a < b - 6 and q[a:a + 12].all(): a += 1; w[1] = a / 100
            e = next((k for k in range(a + 8, b) if q[k:k + 12].all()), None)
            if e: w[2] = round(e / 100 + .02, 3)
        save(f"cut/{n}.words.json", W)
        write(f"cut/{n}.words.txt", "\n".join(f"{s:8.2f} {e:8.2f}  {w}" for w, s, e in W) + "\n")
        P = []
        for w in W:                                       # a new phrase after a pause, at the end of a sentence, and around an "um"
            um = words_of(w[0]) and words_of(w[0])[0] in FILLERS; q = P[-1][-1] if P else None
            if not q or w[1] - q[2] >= gap or (re.search(r"[.?!]$", q[0]) and w[1] - q[2] >= .08) or um or words_of(q[0])[:1] and words_of(q[0])[0] in FILLERS: P.append([w])
            else: P[-1].append(w)
        k = 0
        while k < len(P):                                 # a very long run is split at its longest breath, so it can be edited
            q = P[k]; g = [(q[i + 1][1] - q[i][2], i + 1) for i in range(2, len(q) - 3)]
            if q[-1][2] - q[0][1] > 8 and g: i = max(g)[1]; P[k:k + 1] = [q[:i], q[i:]]
            else: k += 1
        for j, q in enumerate(P):
            a = words_of(" ".join(w[0] for w in q)); why = ""
            if all(w in FILLERS for w in a): why = "filler"
            for r in P[j + 1:j + 4]:                      # the same opening words again soon after: an earlier try
                b = words_of(" ".join(w[0] for w in r)); m = min(len(a), len(b), 6)
                if not why and m >= 2 and SequenceMatcher(None, a[:m], b[:m]).ratio() >= .75: why = "said again below"
            L.append(f"{'-' if why else ' '} {n}  {q[0][1]:8.2f} {q[-1][2]:8.2f} | {' '.join(w[0] for w in q)}{'    <- ' + why if why else ''}")
    write("cut.txt", "# One line per phrase. Put a - in front of a line to cut it. Move lines to change the order. Change the two times to trim.\n# Lines that start with - are a first guess at retakes and fillers: read them all, the last good try is usually the one to keep.\n" + "\n".join(L) + "\n")
    print(read("cut.txt")); print("next: read cut.txt as a script, fix it, then: edit cut. Word by word times are in cut/<clip>.words.txt")


def lines():
    R = []
    for i, l in enumerate(read("cut.txt").splitlines(), 1):
        if not l.strip() or l.lstrip().startswith(("#", "-")): continue
        m = re.match(r"\s*(\S+)\s+([\d.]+)\s+([\d.]+)\s*(?:\|\s*(.*))?$", l)
        if not m: die(f"cut.txt line {i} is not 'clip start end | words': {l.strip()[:80]}")
        a, b = float(m[2]), float(m[3])
        if b <= a: die(f"cut.txt line {i} ends before it starts")
        R.append([m[1], a, b, re.sub(r"\s*<- .*$", "", m[4] or "")])
    return R


# ---------- cut ----------
def face_of(p, info, times):
    """Where the face is in a clip: middle x, middle y and height, as shares of the picture."""
    import numpy as np, mediapipe as mp
    sys.stderr.flush(); keep = os.dup(2); nul = os.open(os.devnull, os.O_WRONLY); os.dup2(nul, 2)
    try:
        det = mp.solutions.face_detection.FaceDetection(model_selection=1, min_detection_confidence=.4); G = []
        for t in times:
            w = 960; h = round(info["h"] * w / info["w"] / 2) * 2
            raw = sp.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", p, "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            if len(raw) != w * h * 3: continue
            r = det.process(np.frombuffer(raw, np.uint8).reshape(h, w, 3)).detections
            if r: b = max((d.location_data.relative_bounding_box for d in r), key=lambda b: b.width); G.append((b.xmin + b.width / 2, b.ymin + b.height / 2, b.height))
    finally: os.dup2(keep, 2); os.close(keep); os.close(nul)
    return [float(v) for v in np.median(np.array(G), 0)] if G else None


def cut():
    import numpy as np
    from fractions import Fraction
    c = cfg(); st = load("style/style.json"); R = lines() or die("cut.txt keeps nothing"); W, H = SHAPES[c["shape"]]; spd = float(c.get("speed") or 1); pause = st["cuts"].get("pause", .35)
    for n, *_ in R:
        if n not in c["clips"]: die(f"cut.txt names a clip '{n}' that is not in edit.json")
    used = list(dict.fromkeys(r[0] for r in R)); info = {n: probe(c["clips"][n]) for n in used}
    rn, rd = rate(info[used[0]]["fps"]) if not c.get("fps") else Fraction(c["fps"]).limit_denominator(1001).as_integer_ratio(); FPS = rn / rd; warn = []
    # 1. where each cut falls: just before the first sound and just after the last, always inside a pause when there is one
    wd = {n: load(f"cut/{n}.words.json") or die("run edit listen first") for n in used}; env, lev = {}, {}
    for n in used:
        env[n], lev[n] = quiet(f"cut/{n}.wav")
    def quietest(n, a, b): i, j = max(0, int(a * 100)), max(int(a * 100) + 2, int(b * 100)); k = i + int(lev[n][i:j].argmin()); return k / 100, lev[n][k] > -16      # no real pause: the softest spot, and is it still loud?
    J = []                                                # lines that follow on from each other become one piece
    for n, a, b, t in R:
        if J and J[-1][0] == n and 0 <= a - J[-1][2] <= pause and not any(J[-1][2] - .01 < (s + e) / 2 < a + .01 for _, s, e in wd[n]): J[-1][2] = b; J[-1][3] += " " + t
        else: J.append([n, a, b, t])
    S = []
    for n, a, b, t in J:
        q = env[n]; ia, ib = int(a * 100), int(b * 100)
        lo = max([e for _, s, e in wd[n] if (s + e) / 2 < a - .02] + [a - .4, 0]); hi = min([s for _, s, e in wd[n] if (s + e) / 2 > b + .02] + [b + .5, info[n]["dur"]])
        i = min(len(q) - 1, ia + 6)
        while i > int(lo * 100) and not q[max(0, i - 4):i + 1].all(): i -= 1
        start, loud = (max(lo, i / 100 - .03), False) if q[max(0, i - 4):i + 1].all() else quietest(n, lo, a + .03)
        if loud and lo > .01: warn.append(f"{n} {a:.2f}: runs straight on from the word before '{' '.join(t.split()[:3])}'. Listen to that join")
        j = max(0, ib - 6)
        while j < min(len(q) - 1, int(hi * 100)) and not q[j:j + 12].all(): j += 1      # 0.12 s of quiet: the stop inside "lights" is shorter than that
        end, loud = (min(hi, j / 100 + .09), False) if q[j:j + 12].all() and j < int(hi * 100) else quietest(n, b - .04, hi)
        if loud and hi < info[n]["dur"] - .05: warn.append(f"{n} {b:.2f}: runs straight into the next word after '{' '.join(t.split()[-3:])}'. Listen to that join")
        S.append([n, start, end, t])
    # 2. the picture: cut to the shape around the face, never blown up past what the camera recorded
    crop, face = {}, {}
    for n in used:
        i = info[n]; mine = [s for s in S if s[0] == n]; T = [s[1] + (s[2] - s[1]) * u for s in mine[:8] for u in (.2, .7)]
        f = face_of(c["clips"][n], i, T) if not c.get("faceless") else None
        if not f and not c.get("faceless"): print(f"{n}: no face found, so it is framed on the middle. Set \"crop\": {{\"{n}\": [x, y]}} in edit.json (0 to 1) to move it")
        cw = min(i["w"], i["h"] * W / H); ch = cw * H / W; fx, fy, fh = f or (.5, .5, .2); own = c.get("crop", {}).get(n)
        x = (own[0] if own else fx) * i["w"] - cw / 2; y = (own[1] * i["h"] - ch / 2) if own else fy * i["h"] - ch * .4
        x, y = min(max(0, x), i["w"] - cw), min(max(0, y), i["h"] - ch); crop[n] = [int(v // 2 * 2) for v in (cw, ch, x, y)]
        face[n] = [(fx * i["w"] - x) / cw, (fy * i["h"] - y) / ch, fh * i["h"] / ch]
    k = min(1.25, max(1.0, min(crop[n][0] / W for n in used))); PW, PH = int(W * k // 2 * 2), int(H * k // 2 * 2)
    for h in {info[n]["hdr"] for n in used} - {None}: hdr_lut(h, f"cut/{h}.cube")
    N = [max(2, int((b - a) / spd * FPS)) for _, a, b, _ in S]; shutil.rmtree("cut/seg", ignore_errors=True); os.makedirs("cut/seg"); os.makedirs("assets/v", exist_ok=True); os.makedirs("assets/audio", exist_ok=True)

    def enc(i):
        n, a, b, _ = S[i]; cw, ch, x, y = crop[n]
        h = info[n]["hdr"]; col = f"scale={PW}:{PH}:flags=lanczos" + (f":in_color_matrix=bt2020:in_range=tv,format=gbrp10le,lut3d=cut/{h}.cube:interp=tetrahedral,scale=out_color_matrix=bt709:out_range=tv" if h else "")
        ff("-ss", f"{a:.4f}", "-i", c["clips"][n], "-an", "-vf", f"crop={cw}:{ch}:{x}:{y},{col},setpts=(PTS-STARTPTS)/{spd},fps={rn}/{rd},tpad=stop_mode=clone:stop=4,{c.get('grade') + ',' if c.get('grade') else ''}format=yuv420p,setsar=1,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
           "-frames:v", N[i], "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-g", "12", "-bf", "0", "-video_track_timescale", "90000", *BT709, f"cut/seg/{i:03}.mp4")
    with ThreadPoolExecutor(3) as ex: list(ex.map(enc, range(len(S))))
    write("cut/seg/list.txt", "".join(f"file '{i:03}.mp4'\n" for i in range(len(S)))); ff("-f", "concat", "-safe", "0", "-i", "cut/seg/list.txt", "-c", "copy", "assets/v/cut.mp4")
    # 3. the voice: the same frames, every clip at the same level, then cleaned and set to a steady loudness
    base = lufs(f"cut/{used[0]}.wav")[0]; g = ""
    for i, (n, a, b, _) in enumerate(S):
        d = N[i] / FPS * spd; g += f"[{used.index(n)}:a]atrim={a:.4f}:{a + d:.4f},asetpts=PTS-STARTPTS,apad=whole_dur={d:.5f},volume={base - lufs(f'cut/{n}.wav')[0] if n != used[0] else 0:.2f}dB,afade=t=in:d=0.012,afade=t=out:st={max(0, d - .03):.4f}:d=0.03[s{i}];"
    write("cut/voice.filter", g + "".join(f"[s{i}]" for i in range(len(S))) + f"concat=n={len(S)}:v=0:a=1{',atempo=' + str(spd) if spd != 1 else ''}{',afftdn=nr=12:nf=-40' if c.get('denoise') else ''},{VOICE}[o]")
    ff(*sum((["-i", f"cut/{n}.wav"] for n in used), []), "-/filter_complex", "cut/voice.filter", "-map", "[o]", "-ac", "1", "-ar", "48000", "cut/voice.wav")
    ff("-i", "cut/voice.wav", "-af", f"volume={-15 - lufs('cut/voice.wav')[0]:.2f}dB,alimiter=limit=0.8:attack=3:release=60:level=false", "-ar", "48000", "-c:a", "pcm_s16le", "assets/audio/voice.wav")
    # 4. word times from the finished voice, so captions fit what is really heard
    t = 0; seg = []
    for i in range(len(S)): seg.append([round(t, 4), round(t + N[i] / FPS, 4)]); t += N[i] / FPS
    fix = c.get("fix", {}); D = []
    for w, a, b in transcribe("assets/audio/voice.wav", c): q = re.sub(r"[.,?!]+$", "", w); D.append([fix.get(q, q) + w[len(q):], a, min(b, round(t, 3))])
    same = [seg[i][0] for i in range(1, len(S))]
    save("cut/plan.json", {"W": W, "H": H, "fps": [rn, rd], "dur": round(t, 4), "plate": [PW, PH], "face": face[used[0]], "faces": [[seg[i][0], *face[S[i][0]]] for i in range(len(S))], "jumps": same, "words": D})
    write("words.txt", "\n".join(f"{a:7.2f}  {w}" for w, a, b in D) + "\n"); caption_file(D, st)
    from difflib import SequenceMatcher
    want, got = words_of(" ".join(s[3] for s in S)), words_of(" ".join(w[0] for w in D))
    for op, i, j, x, y in SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
        if op != "equal" and not all(w in FILLERS for w in want[i:j] + got[x:y]): warn.append(f"cut.txt says '{' '.join(want[i:j])}', the cut is heard as '{' '.join(got[x:y])}'")
    raw = sum(info[n]["dur"] for n in used); print(f"\ncut: {t:.1f} s from {raw:.1f} s, {len(S)} pieces, {PW}x{PH} picture for a {W}x{H} frame, {FPS:.2f} fps")
    [print("  check:", w) for w in warn]; print("next: fix any note above, then edit captions.txt if you like (one caption per line), then: edit build")


WEAK = set("a an the to of at in on and or but i my your our his her their is are was that this these so if with for from as it be".split())
def even(w, n):
    """Split a phrase into lines of up to n words: even lengths, no lone word, no line that ends on a small word."""
    k = -(-len(w) // n); best = [(0, [])] + [None] * len(w)
    for j in range(1, len(w) + 1):
        for z in range(1, min(n, j) + 1):
            c, L = best[j - z]; line = w[j - z:j]; c += (z - len(w) / k) ** 2 + (1.6 if z == 1 and len(w) > 1 and n > 1 else 0) + (1.1 if j < len(w) and n > 1 and words_of(line[-1])[-1:] and words_of(line[-1])[-1] in WEAK else 0)
            if best[j] is None or c < best[j][0]: best[j] = (c, L + [" ".join(line)])
    return best[-1][1]


def caption_file(D, st):
    """captions.txt: one caption per line, in the order of the words. Words can be respelled, not added or removed."""
    C = st["captions"]; G = []; cur = []
    old = [l for l in read("captions.txt").splitlines() if l.strip() and not l.startswith("#")]
    if old and [w for l in old for w in words_of(l)] == [w for d in D for w in words_of(d[0])]: return
    if old: shutil.copy("captions.txt", "cut/captions.before.txt"); print("the words changed, so captions.txt was written again (the old one is cut/captions.before.txt)")
    for i, (w, a, b) in enumerate(D):                     # a phrase ends at a pause or a comma, then it is split into even lines
        cur.append(w); nxt = D[i + 1] if i + 1 < len(D) else None
        if re.search(r"[.?!,;:]$", w) or not nxt or nxt[1] - b > .3: G += even(cur, max(1, int(C.get("words", 3)))); cur = []
    write("captions.txt", "# One caption per line. Join or split lines freely. *word* = the accent colour. ~ at the start of a line = do not show it.\n# Respell words if you need to, but keep the same number of words in the same order.\n" + "\n".join(G) + "\n")


# ---------- build ----------
def when(x, D, end):
    """12.5, or words that are said: "the second tip", "tip #2" (the second time), "tip +0.3" (a bit later)."""
    if isinstance(x, (int, float)): return float(x)
    m = re.match(r"^(.*?)(?:\s+#(\d+))?(?:\s+([+-][\d.]+))?$", x.strip()); q = words_of(m[1]); n = int(m[2] or 1); T = [(w, a) for d, a, _ in D for w in words_of(d)]
    if m[1].strip().lower() == "end": return end + float(m[3] or 0)
    for i in range(len(T) - len(q) + 1):
        if [w for w, _ in T[i:i + len(q)]] == q:
            n -= 1
            if n == 0: return max(0, T[i][1] + float(m[3] or 0))
    die(f"'{x}' is not said in this cut. The words and their times are in words.txt")


def groups(D, st):
    G = []; i = 0
    for l in read("captions.txt").splitlines():
        if not l.strip() or l.startswith("#"): continue
        hide = l.lstrip().startswith("~"); t = l.lstrip("~ ").split()
        if i + len(t) > len(D): die("captions.txt has more words than the cut. Run edit cut again to rewrite it, or fix the line: " + l)
        G.append({"hide": hide, "w": [[re.sub(r"^\*|\*(?=[.,?!]*$)", "", x), D[i + k][1], D[i + k][2], int(bool(re.match(r"^\*.+\*[.,?!]*$", x)))] for k, x in enumerate(t)]}); i += len(t)
    if i != len(D): die(f"captions.txt has {i} words, the cut has {len(D)}. Keep the same number of words")
    for a, b in zip(G, G[1:] + [None]):
        e = a["w"][-1][2]; nx = b["w"][0][1] if b else 1e9; a["s"] = a["w"][0][1]; a["e"] = nx if nx - e < .35 else e + .25
    return [g for g in G if not g["hide"]]


def sound_file(name, kind):
    for p in (os.path.expanduser(name), f"assets/audio/{name}", f"assets/{name}", f"{SHARED}/kit/{kind}/{name}.wav"):
        if os.path.isfile(p): return p
    die(f"no sound called '{name}'. The ones you have: " + ", ".join(sorted(os.path.basename(f)[:-4] for f in glob.glob(f"{SHARED}/kit/{kind}/*.wav"))))


def build(quiet=False):
    import html as H_, numpy as np
    c = cfg(); st = load("style/style.json"); P = load("cut/plan.json") or die("run edit cut first"); D = P["words"]; END = P["dur"]; W, H = P["W"], P["H"]; o = "out"
    shutil.rmtree(o, ignore_errors=True); os.makedirs(o + "/assets/audio"); os.makedirs(o + "/assets/fonts")
    shutil.copytree("assets", o + "/assets", dirs_exist_ok=True, ignore=shutil.ignore_patterns("._*"))
    # fonts named in style.json
    css = ""
    for role, f in st["fonts"].items():
        src = next((p for d in font_places() for p in [os.path.join(d, f)] if os.path.isfile(p)), None) or die(f"font '{f}' not found. See: edit fonts, or put the file in style/fonts")
        shutil.copy(src, f"{o}/assets/fonts/"); css += f'@font-face{{font-family:F-{role};src:url("assets/fonts/{f}");font-weight:100 900}}\n'
    css += ":root{" + "".join(f"--{k}:{v};" for k, v in st["colors"].items()) + "".join(f"--{r}:F-{r};" for r in st["fonts"]) + f"--W:{W}px;--H:{H}px}}\n"
    # sounds, placed by their loudest moment; music under everything
    au = []; k = 0
    for x in load("sound.json", {}).get("effects", []):
        t, name, vol = when(x[0], D, END), x[1], x[2] if len(x) > 2 else .3; src = sound_file(name, "sfx"); y = np.abs(samples(src, 8000)); pk = int(y.argmax()) / 8000; d = len(y) / 8000; t0 = max(0, t - pk)
        if t0 >= END - .05: continue
        shutil.copy(src, f"{o}/assets/audio/fx-{os.path.basename(src)}"); au.append(f'<audio id="fx{k}" src="assets/audio/fx-{os.path.basename(src)}" data-start="{t0:.3f}" data-duration="{min(d, END - t0):.3f}" data-volume="{vol}" data-track-index="{20 + k % 6}"></audio>'); k += 1
    m = load("sound.json", {}).get("music") or st.get("sound", {}).get("music")
    if m:
        m = {"file": m} if isinstance(m, str) else m; src = sound_file(m["file"], "music"); ln = float(out("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src).stdout)
        a = float(m.get("from", 0)); fo = min(1.5, END / 4); ff("-stream_loop", "-1", "-ss", a, "-i", src, "-t", END, "-af", f"afade=t=in:d=0.15,afade=t=out:st={END - fo:.3f}:d={fo:.3f}", "-ar", "48000", "cut/bed.wav")
        ff("-i", "cut/bed.wav", "-af", f"volume={m.get('lufs', -32) - lufs('cut/bed.wav')[0]:.2f}dB", f"{o}/assets/audio/bed.wav"); au.append(f'<audio id="bed" src="assets/audio/bed.wav" data-start="0" data-duration="{END}" data-volume="1" data-track-index="11"></audio>')
        if ln - a < END: print(f"note: the music is {ln - a:.0f} s and repeats. Listen to the join, or pick a longer track")
    # film burns: a light leak over a change, brightest on the cut
    bn = []
    for i, x in enumerate(c.get("burns", [])):
        t, name = when(x[0], D, END), x[1] if len(x) > 1 else "burn-02"; t = next((j for j in P["jumps"] if -.06 < t - j < .3), t); d = f"{SHARED}/kit/burns/{'v' if H > W else 'h'}"; B = load(d + "/burns.json").get(name + ".mp4") or die(f"no burn called {name}. The ones you have: " + ", ".join(sorted(k[:-4] for k in load(d + "/burns.json"))))
        shutil.copy(f"{d}/{name}.mp4", o + "/assets/v/"); r = probe(f"{d}/{name}.mp4")["fps"]; t0 = max(0, t - B["peak_frame"] / r); bn.append(f'<video id="burn{i}" class="clip burn" src="assets/v/{name}.mp4" muted playsinline data-start="{t0:.3f}" data-duration="{min(B["frames"] / r, END - t0):.3f}" data-track-index="{3 + i % 2}"></video>')
    G = groups(D, st) if st["captions"].get("show") != "off" else []; up = st["captions"].get("case") == "upper"
    cap = "".join(f'<div class="cap" data-s="{g["s"]:.3f}" data-e="{min(g["e"], END):.3f}">' + " ".join(f'<span class="w{" hot" if h else ""}" data-s="{a:.3f}" data-e="{b:.3f}">{H_.escape(w.upper() if up else w)}</span>' for w, a, b, h in g["w"]) + "</div>" for g in G)
    sc, js = read("scenes.html"), read("scenes.js")
    for f in set(re.findall(r'(?:src|href)="(assets/[^"]+)"', sc)) | set(re.findall(r"url\([\"']?(assets/[^\"')]+)", sc)):
        if not os.path.exists(o + "/" + f): die(f"scenes.html uses {f}, which is not in the project")
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width={W}, height={H}"><title>{H_.escape(c["title"])}</title>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>
{css}{read(SK + "/engine/kit.css")}
{read("style/extra.css")}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{END}" data-width="{W}" data-height="{H}" data-fps="{P["fps"][0] / P["fps"][1]:.3f}">
<div id="ground" data-layout-allow-overflow></div>
<div id="speaker" data-layout-allow-overflow><div id="plate" style="width:{P["plate"][0]}px;height:{P["plate"][1]}px"><video id="me" class="clip" src="assets/v/cut.mp4" muted playsinline data-start="0" data-duration="{END}" data-track-index="1"></video></div></div>
<div id="scenes" data-layout-allow-overflow data-layout-allow-overlap>
{sc}
</div>
<div id="caps" data-layout-allow-overlap>{cap}</div>
{"".join(bn)}
<audio id="vo" src="assets/audio/voice.wav" data-start="0" data-duration="{END}" data-volume="1" data-track-index="10"></audio>
{"".join(au)}
</div><script>
const PLAN={json.dumps({k: P[k] for k in ("W", "H", "fps", "dur", "plate", "face", "faces", "jumps", "words")}, ensure_ascii=False)},STYLE={json.dumps(st, ensure_ascii=False)};
{read(SK + "/engine/kit.js")}
{read("style/extra.js")}
{{
{js}
}}
finish();</script></body></html>'''
    write(o + "/index.html", page); save(o + "/meta.json", {"id": c["title"], "name": c["title"]}); save(o + "/hyperframes.json", {"paths": {"assets": "assets"}, "authoringSkill": "hyperframes"})
    if not quiet: print(f"built: {END:.1f} s, {len(G)} captions, {k} sound effects, {'music' if m else 'no music'}"); check()


def check():
    r = hf("check", "--json", cwd="out"); t = r.stdout
    try: d = json.loads(t[t.index("{"):])
    except Exception: die("the renderer's check did not answer: " + (r.stderr or t)[-500:])
    E = {}
    def walk(o):
        if isinstance(o, dict):
            if o.get("severity") == "error":
                at = f"{o['time']:.1f}s " if isinstance(o.get("time"), (int, float)) else ""; w = f"{o.get('selector') or ''} \"{o['text'][:40]}\" " if o.get("text") else (o.get("selector") or "") + " "
                E.setdefault((o.get("code"), o.get("selector")), (o.get("code") == "contrast_aa_failure", f"{at}{w}{o.get('message', '')} {'Under ' + o['containerSelector'] + '.' if o.get('containerSelector') else o.get('fixHint') or ''}".strip()[:300]))
            for v in o.values(): walk(v)
        elif isinstance(o, list): [walk(v) for v in o]
    walk(d); [print("  look at:" if soft else "  problem:", m) for soft, m in E.values()]          # weak contrast is worth a look, the rest has to be fixed
    if any(not soft for soft, _ in E.values()): die("fix these in scenes.html or scenes.js, then build again")
    print("check: ok")


# ---------- look, render, verify ----------
def stills(times, tag="look", root="out"):
    d = f"{root}/snap_{tag}"; shutil.rmtree(d, ignore_errors=True); r = hf("snapshot", "--at", ",".join(f"{t:.3f}" for t in times), "--no-end", "-o", f"snap_{tag}", cwd=root)
    fs = sorted(glob.glob(d + "/frame*.png"), key=lambda p: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", os.path.basename(p))])
    if len(fs) != len(times): die(f"{len(fs)} of {len(times)} stills came back: {(r.stderr or r.stdout)[-400:]}")
    return fs


def phone(src, o, *a):
    if SHARED: r = out(sys.executable, f"{SHARED}/tools/phoneview.py", *src, "-o", o, *a); print("look at", os.path.abspath(o)) if not r.returncode else print(r.stderr[-300:])


def look(a):
    build(quiet=True); P = load("cut/plan.json"); E = P["dur"]; tall = P["H"] > P["W"]
    T = [float(x) for x in a[0].split(",")] if a else [round(.05 + i * (E - .15) / 11, 2) for i in range(12)]
    fs = stills(T); tile(fs, "qa/look.jpg", min(len(T), 6 if tall else 3), 320 if tall else 640, [f"{t:.2f}s" for t in T])
    if P["H"] / P["W"] > 1.7: phone(fs[:8], "qa/phone.jpg")


def render(a):
    P = load("cut/plan.json"); n, d = P["fps"]; smooth, draft = "--smooth" in a, "--draft" in a
    build(); need = 3 + (.25 if smooth else .08) * P["dur"]; free = shutil.disk_usage(".").free / 1e9
    if free < need: die(f"{free:.0f} GB free, this render needs about {need:.0f} GB")
    m = os.path.abspath("cut/master.mp4"); k = (5 if round(n / d) == 24 else 4) if smooth else 1; sh = (k + 1) // 2; r = hf("render", "-o", m, "-f", f"{n * k}/{d}", "-q", "draft" if draft else "delivery", "--skill=hyperframes", cwd="out")
    if r.returncode or not os.path.exists(m): die("the render failed: " + (r.stderr or r.stdout)[-700:])
    snd = m                                               # some fast rates come back with half the sound: take it from a quick normal render then
    if alen(m) < P["dur"] - .1: snd = os.path.abspath("cut/sound.mp4"); hf("render", "-o", snd, "-f", f"{n}/{d}", "-q", "draft", "--skill=hyperframes", cwd="out")
    if not os.path.exists(snd) or alen(snd) < P["dur"] - .1: die("the sound came back shorter than the picture")
    v = (f"tmix=frames={sh}:weights='{' '.join(['1'] * sh)}',select='eq(mod(n\\,{k})\\,{sh - 1})',setpts=N/({n}/{d})/TB," if smooth else "") + "format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"; o = "renders/draft.mp4" if draft else "renders/final.mp4"
    ff("-i", m, "-i", snd, "-filter_complex", f"[0:v]{v}[v];[1:a]volume={-14 - lufs(snd)[0]:.2f}dB,alimiter=limit=0.85:level=false[a]", "-map", "[v]", "-map", "[a]", "-r", f"{n}/{d}", "-c:v", "libx264", "-crf", "20" if draft else "15", "-preset", "medium" if draft else "slow",
       "-profile:v", "high", *BT709, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", o)
    [os.remove(x) for x in {m, snd}]; print("made", os.path.abspath(o)); None if draft else print("next: edit verify")


def verify():
    from difflib import SequenceMatcher
    c = cfg(); P = load("cut/plan.json"); f = "renders/final.mp4"
    if not os.path.exists(f): die("no renders/final.mp4 yet. Run: edit render")
    i = probe(f); I, pk = lufs(f); bl = out("ffmpeg", "-hide_banner", "-nostats", "-i", f, "-vf", "blackdetect=d=0.05:pix_th=0.06", "-an", "-f", "null", "-").stderr.count("black_start"); bad = 0
    def line(ok, t): nonlocal bad; print(("ok     " if ok else "LOOK   ") + t); bad += not ok
    line((i["w"], i["h"]) == (P["W"], P["H"]), f"size {i['w']}x{i['h']}"); line(abs(i["dur"] - P["dur"]) < .15, f"length {i['dur']:.2f} s (planned {P['dur']:.2f})")
    line(abs(alen(f) - P["dur"]) < .15, f"sound runs {alen(f):.2f} s, to the end"); line(-15 <= I <= -13, f"loudness {I:.1f} LUFS (want about -14)"); line(pk <= -1, f"loudest peak {pk:.1f} dBFS (want -1 or lower)"); line(bl == 0, f"{bl} black gaps")
    want, got = words_of(" ".join(w[0] for w in P["words"])), words_of(" ".join(w[0] for w in transcribe(f, c))); inv = {w.lower(): k.lower() for k, w in c.get("fix", {}).items()}; want = [x for w in want for x in words_of(inv.get(w, w))]
    df = [f"'{' '.join(want[a:b])}' heard as '{' '.join(got[x:y])}'" for t, a, b, x, y in SequenceMatcher(None, want, got, autojunk=False).get_opcodes() if t != "equal"]
    line(not df, "every word is there" if not df else "words to check by ear: " + "; ".join(df[:8]))
    if P["jumps"]:                                       # eight frames across each cut
        import cv2; v = cv2.VideoCapture(f); fps = P["fps"][0] / P["fps"][1]; S = []; need = {round(t * fps) + k: 1 for t in P["jumps"][:10] for k in range(-3, 9)}; q = 0
        while True:
            ok, x = v.read()
            if not ok: break
            if q in need: S.append(cv2.resize(x, (int(200 * min(1, P["W"] / P["H"]) + 40), int((200 * min(1, P["W"] / P["H"]) + 40) * P["H"] / P["W"]))))
            q += 1
        if S: tile(S, "qa/cuts.jpg", 12, S[0].shape[1])
    if P["H"] / P["W"] > 1.7: phone([f], "qa/phone.jpg", "--n", "8")
    print("\nNothing here can hear music or judge taste: watch it once with sound." if not bad else "\nLook at the lines above first."); sys.exit(1 if bad else 0)


def deliver(folder):
    c = cfg(); P = load("cut/plan.json"); o = f"{folder}/{c['title']}.mp4"
    if not os.path.exists("renders/final.mp4"): die("no renders/final.mp4 yet")
    if os.path.exists(o): die(f"{o} is already there and was not replaced")
    os.makedirs(folder, exist_ok=True); shutil.copyfile("renders/final.mp4", o); w = 540 if P["H"] >= P["W"] else 960
    ff("-i", o, "-vf", f"scale={w}:-2", "-c:v", "libx264", "-crf", "24", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", f"{folder}/{c['title']} (small preview).mp4")
    ts = lambda t: f"{int(t // 3600):02}:{int(t // 60 % 60):02}:{int(t % 60):02},{int(t % 1 * 1000):03}"; L = []; cur = []
    for i, w in enumerate(P["words"]):
        cur.append(w); nx = P["words"][i + 1] if i + 1 < len(P["words"]) else None
        if not nx or re.search(r"[.?!]$", w[0]) or len(" ".join(x[0] for x in cur)) > 60 or nx[1] - w[2] > .8: L.append(cur); cur = []
    write(f"{folder}/{c['title']}.srt", "\n".join(f"{i}\n{ts(g[0][1])} --> {ts(g[-1][2])}\n{' '.join(x[0] for x in g)}\n" for i, g in enumerate(L, 1))); print("delivered to", folder)


# ---------- study, compare ----------
def study_dir(n):
    for p in (os.path.expanduser(n), os.path.join(HOME, "studies", n)):
        if os.path.exists(os.path.join(p, "study.json")): return p
    die(f"no study called '{n}'. The ones you have: " + (", ".join(sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(HOME, 'studies', '*', 'study.json')))) or "none yet"))


def compare(a):
    import cv2
    ref = study_dir(a[0]); P = load("cut/plan.json"); p = load(ref + "/study.json"); n = 8; g = lambda k, d: [float(x) for x in opt(a, k).split(",")] if opt(a, k) else [round(d * (i + .5) / n, 2) for i in range(n)]
    R, T = g("--ref-at", p["duration"]), g("--at", P["dur"])
    if len(R) != len(T): die("give the same number of times for --at and --ref-at")
    build(quiet=True); mine = stills(T, "cmp"); th = []
    for t in R: ff("-ss", t, "-i", ref + "/ref.mp4", "-frames:v", "1", "-update", "1", "cut/ref.png"); th.append(cv2.imread("cut/ref.png"))
    tile(th + mine, "qa/compare.jpg", len(T), 230 if P["H"] > P["W"] else 380, [f"theirs {t:.2f}s" for t in R] + [f"yours {t:.2f}s" for t in T])


# ---------- command line ----------
def opt(a, k): return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None
def plain(a, keys):
    o, skip = [], False
    for x in a:
        if skip: skip = False
        elif x in keys: skip = True
        elif not x.startswith("--"): o.append(x)
    return o


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("help", "-h", "--help"): print(__doc__); return
    cmd, rest = a[0], a[1:]
    if cmd == "doctor": return doctor()
    if cmd == "styles": return styles()
    if cmd == "fonts": return fonts()
    if cmd == "style": return style(rest)
    if cmd == "study": os.execv(sys.executable, [sys.executable, f"{SK}/tools/study.py", *rest])
    steps = {"listen": lambda r: listen(), "cut": lambda r: cut(), "build": lambda r: build(), "look": look, "render": render, "verify": lambda r: verify(), "compare": compare,
             "deliver": lambda r: deliver(os.path.abspath(os.path.expanduser(r[0])) if r else os.path.abspath("final"))}
    if cmd != "new" and cmd not in steps: die(f"no step called '{cmd}'. Run: edit help")
    if not rest: die(f"which project? edit {cmd} my-video")
    p = place(rest[0]); rest = rest[1:]
    if cmd == "new": return new(p, rest)
    if cmd == "deliver" and rest: rest = [os.path.abspath(os.path.expanduser(rest[0]))]
    if not os.path.exists(os.path.join(p, "edit.json")): die(f"no project at {p}")
    os.chdir(p); os.makedirs("qa", exist_ok=True); steps[cmd](rest)


if __name__ == "__main__": main()
