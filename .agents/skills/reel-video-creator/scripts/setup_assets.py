import urllib.request, pathlib

A = pathlib.Path(__file__).resolve().parent.parent / "assets"
A.mkdir(exist_ok=True)
G = "https://raw.githubusercontent.com/google/fonts/main/ofl/"

FONTS = {
    "Inter.ttf": G + "inter/Inter%5Bopsz,wght%5D.ttf",
    "Serif.ttf": G + "instrumentserif/InstrumentSerif-Italic.ttf",
    "AnekDevanagari.ttf": G + "anekdevanagari/AnekDevanagari%5Bwdth,wght%5D.ttf",
    "NotoSansDevanagari.ttf": G + "notosansdevanagari/NotoSansDevanagari%5Bwdth,wght%5D.ttf",
}

for name, url in FONTS.items():
    dest = A / name
    if not dest.exists():
        urllib.request.urlretrieve(url, dest)
    print("ok", name, f"({dest.stat().st_size:,} bytes)")
