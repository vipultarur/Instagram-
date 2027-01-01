import urllib.request, pathlib
A = pathlib.Path(__file__).resolve().parent.parent / "assets"
A.mkdir(exist_ok=True)
G = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
for name, url in {
    "Inter.ttf": G + "inter/Inter%5Bopsz,wght%5D.ttf",
    "Serif.ttf": G + "instrumentserif/InstrumentSerif-Italic.ttf",
}.items():
    if not (A / name).exists():
        urllib.request.urlretrieve(url, A / name)
    print("ok", name)
