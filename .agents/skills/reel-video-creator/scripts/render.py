"""scenes.json + work/ -> out/final.mp4 (Latin + Devanagari Hindi, IG Safe-Zone, -1 dB TP)"""
import sys, json, re, math, wave, argparse, subprocess, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, SR = 1080, 1920, 30, 44100
SAFE_TOP, SAFE_BOTTOM, SAFE_SIDE = 265, 1500, 80
BG, INK, LIME, DARK_LIME, RED, WHITE = (231,230,233), (12,12,14), (198,240,74), (78,104,0), (224,49,79), (255,255,255)
ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
DEVA_RE = re.compile(r"[\u0900-\u097F]")

ap = argparse.ArgumentParser()
ap.add_argument("scenes"); ap.add_argument("--stills", action="store_true"); ap.add_argument("--music")
args = ap.parse_args()
scenes = json.load(open(args.scenes, encoding="utf-8"))["scenes"]
words = json.load(open("work/words.json", encoding="utf-8"))
frames = sorted(pathlib.Path("work/presenter").glob("*.png"))
voice = pathlib.Path("work/voice.wav")

said = [x for s in scenes for l in s["lines"] for x in l["t"].split()]
if said != [x["w"] for x in words]:
    i = next((i for i, (a, b) in enumerate(zip(said, words)) if a != b["w"]), min(len(said), len(words)))
    sys.exit(f"scenes.json differs from script.txt at word {i+1}: {said[i] if i < len(said) else '<end>'} != {words[i]['w'] if i < len(words) else '<end>'}")

_font_cache = {}
def has_deva(text):
    return bool(DEVA_RE.search(text))

def font(kind, size, text=""):
    deva = has_deva(text)
    key = (kind, int(size), deva)
    if key in _font_cache:
        return _font_cache[key]
    if deva:
        fname = "AnekDevanagari.ttf" if kind == "big" else "NotoSansDevanagari.ttf"
        f = ImageFont.truetype(str(ASSETS / fname), int(size))
        f.set_variation_by_axes([800, 100] if kind == "big" else [500, 100])
    else:
        fname = "Serif.ttf" if kind == "serif" else "Inter.ttf"
        f = ImageFont.truetype(str(ASSETS / fname), int(size))
        if kind != "serif":
            f.set_variation_by_axes([32, 800])
    _font_cache[key] = f
    return f

k = 0
for s in scenes:
    s["rows"] = []
    pos = s.get("presenter", "center")
    for l in s["lines"]:
        ws = l["t"].split(); ts = words[k:k+len(ws)]; k += len(ws)
        big = l.get("s") == "big"
        deva = has_deva(l["t"])
        maxw = 900 if pos in ("center", "none") else 560
        size = (128 if deva else 148) if big else (58 if deva else 64)
        while big and size > 64 and max(font("big", size, x).getlength(x) for x in ws) > maxw:
            size -= 4
        f = font("big" if big else "serif", size, l["t"])
        row = []
        for x, t in zip(ws, ts):
            if row and f.getlength(" ".join([r[0] for r in row] + [x])) > maxw:
                s["rows"].append((f, big, row)); row = []
            row.append((x, t["start"]))
        s["rows"].append((f, big, row))
    s["cap_bottom"] = SAFE_TOP + sum(int(f.size * (1.34 if b else 1.32)) for f, b, _ in s["rows"])

# Shift word timings only by accumulated optional "hold" pauses (keeps speech synced when voice.wav is absent)
hold_acc = 0.0
for i, s in enumerate(scenes):
    s["first"] = sum(sum(len(l["t"].split()) for l in p["lines"]) for p in scenes[:i])
    s["last"] = s["first"] + sum(len(l["t"].split()) for l in s["lines"]) - 1
    base_start = 0 if i == 0 else max(words[s["first"]]["start"] - 0.10, 0)
    s["start"] = base_start + hold_acc
    s["hold_offset"] = hold_acc
    if not voice.exists():
        hold_acc += float(s.get("hold", 0.0))

end = words[-1]["end"] + 0.8 + hold_acc
if voice.exists():
    with wave.open(str(voice)) as v:
        end = max(end, v.getnframes() / v.getframerate())
for i, s in enumerate(scenes):
    s["end"] = scenes[i+1]["start"] if i + 1 < len(scenes) else end

ease = lambda p: 1 - (1 - min(max(p, 0), 1)) ** 3

def paste(canvas, layer, x, y, alpha=1.0, blur=0):
    if alpha <= 0: return
    if blur > 0.4:
        pad = int(blur * 3)
        big = Image.new("RGBA", (layer.width + 2*pad, layer.height + 2*pad))
        big.paste(layer, (pad, pad))
        layer, x, y = big.filter(ImageFilter.GaussianBlur(blur)), x - pad, y - pad
    if alpha < 1:
        layer = layer.copy(); layer.putalpha(layer.getchannel("A").point(lambda a: int(a * alpha)))
    canvas.paste(layer, (int(x), int(y)), layer)

def text_layer(text, f, color):
    b = f.getbbox(text)
    deva = has_deva(text)
    tw = max(int(math.ceil(b[2] - min(b[0], 0))), int(math.ceil(f.getlength(text)))) + 28
    th = int(f.size * (1.60 if deva else 1.38))
    im = Image.new("RGBA", (tw, th))
    y_off = int(f.size * (0.18 if deva else 0.04))
    ImageDraw.Draw(im).text((12, y_off), text, font=f, fill=color)
    return im

def card(w, h, fill=(24,26,22), r=34):
    im = Image.new("RGBA", (w + 60, h + 60))
    ImageDraw.Draw(im).rounded_rectangle((30, 44, w + 30, h + 44), r, fill=(0,0,0,75))
    im = im.filter(ImageFilter.GaussianBlur(14))
    ImageDraw.Draw(im).rounded_rectangle((30, 30, w + 30, h + 30), r, fill=fill)
    return im, ImageDraw.Draw(im)

def round_image_card(src_path, max_w, max_h):
    raw = Image.open(src_path).convert("RGBA")
    raw.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    rw, rh = raw.size
    mask = Image.new("L", (rw, rh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, rw, rh), 28, fill=255)
    im = Image.new("RGBA", (rw + 48, rh + 48))
    ImageDraw.Draw(im).rounded_rectangle((24, 34, rw + 24, rh + 34), 28, fill=(0,0,0,90))
    im = im.filter(ImageFilter.GaussianBlur(14))
    im.paste(raw, (24, 24), mask)
    ImageDraw.Draw(im).rounded_rectangle((24, 24, rw + 24, rh + 24), 28, outline=(255,255,255,70), width=2)
    return im

def fit(text, size, width):
    while size > 18 and font("big", size, text).getlength(text) > width:
        size -= 2
    return font("big", size, text)

def widget(wd, age, width, max_img_h=700):
    t = wd["type"]
    if t == "pill":
        f = fit(wd["text"], 36, width - 120)
        tw = int(f.getlength(wd["text"]))
        w = min(max(tw + 120, 260), width)
        im, d = card(w, 92, r=46)
        d.ellipse((52, 54, 96, 98), fill=LIME)
        y_txt = 76 if not has_deva(wd["text"]) else 78
        d.text((114, y_txt), wd["text"], font=f, fill=WHITE, anchor="lm")
    elif t == "stat":
        im, d = card(width, 210)
        val = wd.get("prefix", "") + f'{round(wd["value"] * ease(age / 1.3)):,}' + wd.get("suffix", "")
        d.text((66, 68), wd["label"], font=fit(wd["label"], 32, width - 76), fill=(180,180,175))
        d.text((66, 126), val, font=fit(val, 80, width - 76), fill=LIME)
    elif t == "list":
        items = wd["items"][:4]
        im = Image.new("RGBA", (width + 60, 158 * len(items) + 32))
        for i, item in enumerate(items):
            p = ease((age - 0.30 * i) / 0.42)
            c, d = card(width, 130, fill=(48,62,28))
            d.text((68, 95), f"{i+1:02d}", font=font("big", 46, "01"), fill=LIME, anchor="lm")
            d.text((160, 95), item, font=fit(item, 44, width - 170), fill=WHITE, anchor="lm")
            paste(im, c, (1 - p) * 50, i * 158, p)
    elif t == "stamp":
        f = fit(wd["text"], 58, width - 90)
        w = min(max(int(f.getlength(wd["text"])) + 84, 300), width)
        im = Image.new("RGBA", (w, 132)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((4, 4, w - 4, 128), 20, fill=(40,10,16,240), outline=RED, width=8)
        d.text((w / 2, 66), wd["text"], font=f, fill=RED, anchor="mm")
        im = im.rotate(5, expand=True, resample=Image.BICUBIC)
    elif t == "image":
        im = round_image_card(wd["path"], width, max_img_h)
    else:
        sys.exit("unknown widget " + t)
    return im

def tape(canvas, text, t, y, angle, fill, ink):
    f = font("big", 36, text); unit = text + "  ·  "
    n = max(f.getlength(unit), 120)
    strip = Image.new("RGBA", (1600, 78), fill)
    d = ImageDraw.Draw(strip)
    x = -(t * 95 % n)
    while x < 1600:
        d.text((x, 39), unit, font=f, fill=ink, anchor="lm")
        x += n
    r = strip.rotate(angle, expand=True, resample=Image.BICUBIC)
    paste(canvas, r, (W - r.width) / 2, y - r.height / 2, ease(t / 0.35))

yy, xx = np.mgrid[0:H, 0:W]
g = np.clip(np.hypot((xx - W/2) / W, (yy - H*0.42) / H * 1.4) / 0.78, 0, 1)[..., None]
DARK = Image.fromarray((np.array((43,58,18)) * (1-g) + np.array((10,12,5)) * g).astype("uint8"))
XPOS = {"center": 540, "left": 295, "right": 785}
cache = {}

def frame(t):
    i = max(j for j, s in enumerate(scenes) if s["start"] <= t)
    s, age = scenes[i], t - scenes[i]["start"]
    dark = s.get("theme") == "dark"
    c = DARK.copy() if dark else Image.new("RGB", (W, H), BG)
    pos = s.get("presenter", "center")
    wds = s.get("widgets", [])
    has_tape = any(wd["type"] == "tape" for wd in wds)
    for wd in wds:
        if wd["type"] == "tape":
            tape(c, wd["text"], age, 1345, 7, RED, WHITE)
            tape(c, wd["text"], age + 0.9, 1435, -5, INK, LIME)
    if frames and pos != "none":
        fi = min(int(t * FPS), len(frames) - 1)
        if fi not in cache:
            cache.clear(); cache[fi] = Image.open(frames[fi]).convert("RGBA")
        p = cache[fi]
        prev = scenes[i-1].get("presenter", "center") if i else pos
        x0 = XPOS.get(prev, XPOS[pos]); x = x0 + (XPOS[pos] - x0) * ease(age / 0.55)
        h = (980 if pos == "center" else 920) * (1 + 0.025 * age / max(s["end"] - s["start"], 1))
        h = min(h, SAFE_BOTTOM - s["cap_bottom"] - 24)
        h = max(h, 420)
        wpx = p.width * h / p.height
        maxw = 820 if pos == "center" else 500
        if wpx > maxw: h, wpx = h * maxw / wpx, maxw
        sh = Image.new("RGBA", (int(wpx) + 80, 100))
        ImageDraw.Draw(sh).ellipse((60, 28, int(wpx) + 20, 72), fill=(0,0,0,50))
        paste(c, sh.filter(ImageFilter.GaussianBlur(18)), x - sh.width/2, SAFE_BOTTOM - 52)
        paste(c, p.resize((int(wpx), int(h)), Image.LANCZOS), x - wpx/2, SAFE_BOTTOM - h)
    # captions (inside safe top >= 265, safe side >= 80)
    y = SAFE_TOP
    for f, big, row in s["rows"]:
        total = f.getlength(" ".join(r[0] for r in row))
        x = (W - total) / 2 if pos in ("center", "none") else (SAFE_SIDE if pos == "right" else W - SAFE_SIDE - total)
        for word, at in row:
            at_adj = at + s.get("hold_offset", 0.0)
            p = ease((t - at_adj + 0.05) / 0.28)
            color = (LIME if big else WHITE) if dark else (DARK_LIME if big else INK)
            paste(c, text_layer(word, f, color), x - 12, y + (1 - p) * 24, p, (1 - p) * 10)
            x += f.getlength(word + " ")
        y += int(f.size * (1.34 if big else 1.32))
    # widgets (kept strictly inside SAFE_SIDE..W-SAFE_SIDE and <= SAFE_BOTTOM)
    non_tape = [wd for wd in wds if wd["type"] != "tape"]
    side = pos in ("left", "right")
    bottom_limit = 1230 if has_tape else SAFE_BOTTOM
    avail_h = max(bottom_limit - (y + 34), 260)
    slot = y + 36 if not side else max(y + 36, 560)
    for n, wd in enumerate(non_tape):
        a = age - 0.14 - 0.28 * n
        width = 470 if side else 880
        per_h = min(740 if not side else 650, max(240, (bottom_limit - slot - 28 * (len(non_tape) - n - 1)) // max(1, len(non_tape) - n)))
        im = widget(wd, max(a, 0), width, max_img_h=per_h)
        if pos == "left":
            x = W - SAFE_SIDE - im.width
        elif pos == "right":
            x = SAFE_SIDE
        else:
            x = (W - im.width) / 2
        if pos == "none" and len(non_tape) == 1:
            wy = y + 34 + max(0, (avail_h - im.height) / 2)
        else:
            wy = min(slot, bottom_limit - im.height)
            slot = wy + im.height + (28 if wd["type"] == "stamp" else 18)
        p = ease(a / 0.40)
        paste(c, im, x, wy + (1 - p) * 60, p, (1 - p) * 6)
    # white flash between scenes
    d = min([abs(t - s["start"]) for s in scenes[1:]] or [9])
    if d < 0.13:
        c = Image.blend(c, Image.new("RGB", (W, H), WHITE), 0.85 * (1 - d / 0.13))
    return c

def soundtrack():
    mix = np.zeros(int(end * SR) + SR)
    rng = np.random.default_rng(0)
    def add(sig, at):
        a = max(int(at * SR), 0); n = min(len(sig), len(mix) - a)
        if n > 0: mix[a:a+n] += sig[:n]
    tt = lambda d: np.linspace(0, d, int(d * SR), endpoint=False)
    x = tt(0.35); noise = np.convolve(rng.standard_normal(len(x)), np.ones(12)/12, "same")
    whoosh = noise * np.sin(np.pi * x / 0.35) ** 2 * 0.22
    x = tt(0.09); pop = np.sin(2*np.pi*(520 + 2500*x)*x) * np.exp(-40*x) * 0.16
    x = tt(0.5); boom = np.sin(2*np.pi*70*x) * np.exp(-8*x) * 0.4
    for i, s in enumerate(scenes):
        if i: add(whoosh, s["start"] - 0.17)
        n = 0
        for wd in s.get("widgets", []):
            if wd["type"] == "tape": continue
            add(boom if wd["type"] == "stamp" else pop, s["start"] + 0.18 + 0.32 * n); n += 1
    if voice.exists():
        with wave.open(str(voice)) as v:
            add(np.frombuffer(v.readframes(v.getnframes()), np.int16) / 32768, 0)
    mix = np.clip(mix[:int(end * SR)], -1, 1)
    with wave.open("work/mix.wav", "wb") as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR)
        o.writeframes((mix * 32767).astype(np.int16).tobytes())

out = pathlib.Path("out"); out.mkdir(exist_ok=True)
if args.stills:
    (out / "stills").mkdir(exist_ok=True)
    for i, s in enumerate(scenes):
        frame(max(s["end"] - 0.25, s["start"])).save(out / "stills" / f"scene{i+1:02d}.png")
    sys.exit(print(f"saved {len(scenes)} stills in out/stills"))

soundtrack()
cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "work/mix.wav"]
if args.music:
    cmd += ["-stream_loop", "-1", "-i", args.music, "-filter_complex",
            "[2:a]volume=0.10[m];[1:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1[a]",
            "-map", "0:v", "-map", "[a]"]
else:
    cmd += ["-af", "loudnorm=I=-16:TP=-1"]
cmd += ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", "-t", f"{end:.3f}", str(out / "final.mp4")]
enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for i in range(int(end * FPS)):
    enc.stdin.write(frame(i / FPS).tobytes())
enc.stdin.close()
if enc.wait(): sys.exit("ffmpeg failed")
print("saved out/final.mp4")
