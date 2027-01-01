---
name: reel-video-creator
description: Turns a user-provided script into a 9:16 motion-graphics talking-head reel (light grey/dark green scenes, lime accent, word-by-word blur captions, animated UI cards, flash transitions, SFX). Use whenever the user gives a script and asks for a video, reel, short or ad creative.
---

# Reel Video Creator

Input from the user: a script, plus (recommended) a video of the presenter reading it.
Output: `out/final.mp4`, 1080x1920, 30 fps.

## Rules
- The script is the source of truth. Never rewrite, add or drop words. Captions come only from it.
- Character movement comes from the real footage. Do not fake lips or gestures from a photo.
  If there is no footage, ask for it. If the user declines, render without a presenter and say so.
- Never invent numbers, reviews, names or results in cards. Use only facts in the script or given by the user.
  UI labels without claims (Audience, Budget, Saved) are fine.
- Both Latin (English/Hinglish via `Inter` / `Instrument Serif Italic`) and Devanagari Hindi (`Anek Devanagari` / `Noto Sans Devanagari` via Pillow HarfBuzz/`raqm`) are supported automatically.
- `render.py` enforces Instagram safe zones (`top 265`, `bottom <= 1500`, `sides 80`), rounded image cards, high-contrast lime keywords (`#C6F04A` on dark, `#4E6800` on light), and `loudnorm=I=-16:TP=-1` even when `--music` is used.

## Setup (once)
Needs ffmpeg on PATH.
```
pip install -r scripts/requirements.txt
python scripts/setup_assets.py
```

## Workflow
Work in a new project folder; `SKILL` is this folder.
1. Save the script exactly as `script.txt`.
2. Footage checklist to give the user: vertical, full body seated on a stool/armchair, camera at chest height,
   soft even light, plain wall or green screen, read the script in one take with natural hand gestures.
3. Cut out the presenter: `python SKILL/scripts/prepare.py footage.mp4` (add `--green` for green screen).
   Writes `work/presenter/*.png` and `work/voice.wav`.
4. Word timings: `python SKILL/scripts/timings.py script.txt`
   (with `work/voice.wav` it uses Whisper; without, it estimates from word count).
5. Write `scenes.json` following `references/style.md`. Read that file first.
6. Preview: `python SKILL/scripts/render.py scenes.json --stills` then LOOK at `out/stills/`.
   Fix overlaps, cropped text and covered faces.
7. Render: `python SKILL/scripts/render.py scenes.json` (optional `--music track.mp3`, licensed music only).
8. Check before delivering: every script word appears, audio is in sync, duration matches the voice.
