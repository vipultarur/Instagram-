"""scenes.json + work/ -> out/final.mp4"""
import sys, json, math, wave, argparse, subprocess, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, SR = 1080, 1920, 30, 44100
BG, INK, LIME, RED, WHITE = (231,230,233), (12,12,14), (198,240,74), (224,49,79), (255,255,255)
ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"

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
    sys.exit(f"scenes.json differs from script.txt at word {i+1}")

def font(kind, size):
    f = ImageFont.truetype(str(ASSETS / ("Serif.ttf" if kind == "serif" else "Inter.ttf")), size)
    if kind != "serif": f.set_variation_by_axes([32, 800])
    return f

k = 0
for s in scenes:
    s["rows"] = []
    for l in s["lines"]:
        ws = l["t"].split(); ts = words[k:k+len(ws)]; k += len(ws)
        big = l.get("s") == "big"
        maxw = 960 if s.get("presenter", "center") in ("center", "none") else 680
        size = 150 if big else 66
        while big and size > 70 and max(font("big", size).getlength(x) for x in ws) > maxw: size -= 6
        f = font("big" if big else "serif", size)
        row = []
        for x, t in zip(ws, ts):
            if row and f.getlength(" ".join([r[0] for r in row] + [x])) > maxw:
                s["rows"].append((f, big, row)); row = []
            row.append((x, t["start"]))
        s["rows"].append((f, big, row))
    s["cap_bottom"] = 170 + sum(int(f.size * (1.05 if b else 1.15)) for f, b, _ in s["rows"])
for i, s in enumerate(scenes):
    s["first"] = sum(sum(len(l["t"].split()) for l in p["lines"]) for p in scenes[:i])
    s["start"] = 0 if i == 0 else max(words[s["first"]]["start"] - 0.12, 0)
end = words[-1]["end"] + 0.8
if voice.exists():
    with wave.open(str(voice)) as v: end = max(end, v.getnframes() / v.getframerate())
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
    im = Image.new("RGBA", (int(b[2]) + 30, int(f.size * 1.35)))
    ImageDraw.Draw(im).text((10, 0), text, font=f, fill=color)
    return im

def card(w, h, fill=(24,26,22), r=34):
    im = Image.new("RGBA", (w + 60, h + 60))
    ImageDraw.Draw(im).rounded_rectangle((30, 44, w + 30, h + 44), r, fill=(0,0,0,70))
    im = im.filter(ImageFilter.GaussianBlur(14))
    ImageDraw.Draw(im).rounded_rectangle((30, 30, w + 30, h + 30), r, fill=fill)
    return im, ImageDraw.Draw(im)

def fit(text, size, width):
    while size > 20 and font("big", size).getlength(text) > width: size -= 2
    return font("big", size)

def widget(wd, age, width):
    t = wd["type"]
    if t == "pill":
        f = fit(wd["text"], 40, width - 130); w = int(f.getlength(wd["text"])) + 130
        im, d = card(w, 100, r=50)
        d.ellipse((52, 56, 100, 104), fill=LIME); d.text((122, 80), wd["text"], font=f, fill=WHITE, anchor="lm")
    elif t == "stat":
        im, d = card(width, 220)
        val = wd.get("prefix", "") + f'{round(wd["value"] * ease(age / 1.3)):,}' + wd.get("suffix", "")
        d.text((70, 72), wd["label"], font=fit(wd["label"], 34, width - 80), fill=(170,170,165))
        d.text((70, 130), val, font=fit(val, 84, width - 80), fill=LIME)
    elif t == "list":
        items = wd["items"][:4]
        im = Image.new("RGBA", (width + 60, 170 * len(items) + 40))
        for i, item in enumerate(items):
            p = ease((age - 0.35 * i) / 0.45)
            c, d = card(width, 140, fill=(58,70,36))
            d.text((70, 100), f"{i+1:02d}", font=font("big", 48), fill=LIME, anchor="lm")
            d.text((170, 100), item, font=fit(item, 46, width - 180), fill=WHITE, anchor="lm")
            paste(im, c, (1 - p) * 60, i * 170, p)
    elif t == "stamp":
        f = fit(wd["text"], 80, width - 100); w = int(f.getlength(wd["text"])) + 80
        im = Image.new("RGBA", (w, 160)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((4, 4, w - 4, 156), 20, fill=(40,10,16,235), outline=RED, width=8)
        d.text((w / 2, 80), wd["text"], font=f, fill=RED, anchor="mm")
        im = im.rotate(7, expand=True, resample=Image.BICUBIC)
    elif t == "image":
        im = Image.open(wd["path"]).convert("RGBA"); im.thumbnail((width, 640))
    else:
        sys.exit("unknown widget " + t)
    return im

def tape(canvas, text, t, y, angle, fill, ink):
    f = font("big", 38); unit = text + "  ·  "
    n = f.getlength(unit)
    strip = Image.new("RGBA", (1500, 80), fill)
    d = ImageDraw.Draw(strip)
    x = -(t * 90 % n)
    while x < 1500: d.text((x, 40), unit, font=f, fill=ink, anchor="lm"); x += n
    r = strip.rotate(angle, expand=True, resample=Image.BICUBIC)
    paste(canvas, r, (W - r.width) / 2, y - r.height / 2, ease(t / 0.4))

yy, xx = np.mgrid[0:H, 0:W]
g = np.clip(np.hypot((xx - W/2) / W, (yy - H*0.4) / H * 1.4) / 0.75, 0, 1)[..., None]
DARK = Image.fromarray((np.array((43,58,18)) * (1-g) + np.array((10,12,5)) * g).astype("uint8"))
XPOS = {"center": 540, "left": 315, "right": 765}
cache = {}

def frame(t):
    i = max(j for j, s in enumerate(scenes) if s["start"] <= t)
    s, age = scenes[i], t - scenes[i]["start"]
    dark = s.get("theme") == "dark"
    c = DARK.copy() if dark else Image.new("RGB", (W, H), BG)
    pos = s.get("presenter", "center")
    wds = s.get("widgets", [])
    for wd in wds:
        if wd["type"] == "tape":
            tape(c, wd["text"], age, 1000, 11, RED, WHITE)
            tape(c, wd["text"], age + 1, 1130, -7, INK, LIME)
    if frames and pos != "none":
        fi = min(int(t * FPS), len(frames) - 1)
        if fi not in cache:
            cache.clear(); cache[fi] = Image.open(frames[fi]).convert("RGBA")
        p = cache[fi]
        prev = scenes[i-1].get("presenter", "center") if i else pos
        x0 = XPOS.get(prev, XPOS[pos]); x = x0 + (XPOS[pos] - x0) * ease(age / 0.55)
        h = (1150 if pos == "center" else 1060) * (1 + 0.025 * age / max(s["end"] - s["start"], 1))
        h = min(h, 1790 - s["cap_bottom"] - 20)
        wpx = p.width * h / p.height
        maxw = 900 if pos == "center" else 660
        if wpx > maxw: h, wpx = h * maxw / wpx, maxw
        sh = Image.new("RGBA", (int(wpx) + 100, 120))
        ImageDraw.Draw(sh).ellipse((80, 35, int(wpx) + 20, 85), fill=(0,0,0,55))
        paste(c, sh.filter(ImageFilter.GaussianBlur(20)), x - sh.width/2, 1730)
        paste(c, p.resize((int(wpx), int(h)), Image.LANCZOS), x - wpx/2, 1790 - h)
    # captions
    y = 170
    for f, big, row in s["rows"]:
        total = f.getlength(" ".join(r[0] for r in row))
        x = (W - total) / 2 if pos in ("center", "none") else (60 if pos == "right" else W - 60 - total)
        for word, at in row:
            p = ease((t - at + 0.05) / 0.28)
            color = (LIME if dark and not big else WHITE) if dark else INK
            paste(c, text_layer(word, f, color), x - 10, y + (1 - p) * 28, p, (1 - p) * 12)
            x += f.getlength(word + " ")
        y += int(f.size * (1.05 if big else 1.15))
    # widgets
    slot, n = max(y + 50, 620 if pos != "center" else y + 40), 0
    for wd in wds:
        if wd["type"] == "tape": continue
        a = age - 0.25 - 0.4 * n; n += 1
        side = pos in ("left", "right")
        width = 400 if side else 860
        im = widget(wd, max(a, 0), width)
        x = {"left": W - 30 - im.width, "right": 30}.get(pos, (W - im.width) / 2)
        if pos == "center" and wd["type"] != "pill":
            wy = 1860 - im.height   # below the face
        else:
            wy = slot; slot += im.height + 20
        p = ease(a / 0.45)
        paste(c, im, x, wy + (1 - p) * 90, p, (1 - p) * 8)
    # white flash between scenes
    d = min([abs(t - s["start"]) for s in scenes[1:]] or [9])
    if d < 0.13: c = Image.blend(c, Image.new("RGB", (W, H), WHITE), 0.85 * (1 - d / 0.13))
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
            add(boom if wd["type"] == "stamp" else pop, s["start"] + 0.25 + 0.4 * n); n += 1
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
        frame(max(s["end"] - 0.2, s["start"])).save(out / "stills" / f"scene{i+1:02d}.png")
    sys.exit(print("stills in out/stills"))
soundtrack()
cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "work/mix.wav"]
if args.music:
    cmd += ["-stream_loop", "-1", "-i", args.music, "-filter_complex",
            "[2:a]volume=0.12[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]", "-map", "0:v", "-map", "[a]"]
cmd += ["-af", "loudnorm=I=-16:TP=-1"] if not args.music else []
cmd += ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", "-t", f"{end:.3f}", str(out / "final.mp4")]
enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for i in range(int(end * FPS)):
    enc.stdin.write(frame(i / FPS).tobytes())
enc.stdin.close()
if enc.wait(): sys.exit("ffmpeg failed")
print("saved out/final.mp4")
