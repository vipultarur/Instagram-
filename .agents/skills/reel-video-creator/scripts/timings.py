"""script.txt -> work/words.json [{w, start, end}] using the script's own words"""
import sys, json, re, pathlib, difflib
words = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").split()
w = pathlib.Path("work"); w.mkdir(exist_ok=True)
norm = lambda s: re.sub(r"\W", "", s.lower())
times = [None] * len(words)
voice = w / "voice.wav"
if voice.exists():
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel("small", compute_type="int8").transcribe(str(voice), word_timestamps=True)
    heard = [x for s in segs for x in s.words]
    m = difflib.SequenceMatcher(a=[norm(x) for x in words], b=[norm(x.word) for x in heard], autojunk=False)
    for a, b, n in m.get_matching_blocks():
        for k in range(n): times[a + k] = (heard[b + k].start, heard[b + k].end)
    matched = sum(t is not None for t in times) / len(words)
    print(f"matched {matched:.0%} of script words")
    if matched < 0.6: sys.exit("Footage does not match the script. Check both.")
    end = heard[-1].end
    i = 0
    while i < len(words):  # spread unmatched words across the gap
        if times[i]: i += 1; continue
        j = i
        while j < len(words) and not times[j]: j += 1
        a = times[i - 1][1] if i else 0.0
        b = times[j][0] if j < len(words) else end
        step = max(b - a, 0) / (j - i)
        for k in range(i, j): times[k] = (a + step * (k - i), a + step * (k - i + 1))
        i = j
else:
    t = 0.2
    for i, x in enumerate(words):
        d = 0.22 + 0.025 * len(x)
        times[i] = (t, t + d); t += d + (0.3 if x[-1] in ".?!" else 0.04)
json.dump([{"w": x, "start": a, "end": b} for x, (a, b) in zip(words, times)],
          open(w / "words.json", "w", encoding="utf-8"), indent=1)
print("duration", round(times[-1][1], 1), "s")
