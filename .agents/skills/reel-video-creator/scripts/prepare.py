"""Footage -> transparent presenter frames + voice.wav"""
import sys, subprocess, pathlib, shutil
src, green = sys.argv[1], "--green" in sys.argv
w = pathlib.Path("work"); raw = w / "raw"; out = w / "presenter"
for d in (raw, out):
    shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
ff("-i", src, "-vn", "-ac", "1", "-ar", "44100", str(w / "voice.wav"))
vf = "fps=30,scale=-2:1920"
if green:
    ff("-i", src, "-vf", vf + ",chromakey=0x00FF00:0.15:0.05,despill=green,format=rgba", str(out / "%05d.png"))
else:
    from rembg import remove, new_session
    from PIL import Image
    ff("-i", src, "-vf", vf, str(raw / "%05d.png"))
    s = new_session("u2net_human_seg")
    files = sorted(raw.glob("*.png"))
    for i, f in enumerate(files):
        remove(Image.open(f), session=s).save(out / f.name)
        if i % 30 == 0: print(f"{i}/{len(files)}")
# one shared crop so the presenter does not jitter
from PIL import Image
files = sorted(out.glob("*.png"))
boxes = [b for f in files if (b := Image.open(f).getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox())]
box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
for f in files: Image.open(f).crop(box).save(f)
print("done", len(files), "frames")
