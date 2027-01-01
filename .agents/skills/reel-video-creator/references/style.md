# Style and scenes.json

## Look (measured from the reference reels)
- Light scene: background #E7E6E9, text #0C0C0E. Dark scene: deep green glow, #2B3A12 centre to #0A0C05 edge.
- Accent lime #C6F04A, alert red #E0314F.
- Fonts: Instrument Serif Italic for lead-ins, Inter ExtraBold for the keyword.
- Motion: each word appears when spoken (blur to sharp, small rise). Cards slide up with ease-out.
  Numbers count up. Presenter glides between centre/left/right with a very slow push-in.
- Transition: short white flash. Sound: whoosh on each scene, pop on each card, boom on a stamp.

## Direction
- One idea per scene, 2-5 s. Split the script at natural phrase breaks.
- Scene 1 is the hook: big keyword, one counter or tape.
- One keyword ("big") per scene, 1-3 words.
- Alternate presenter position. Use 1-2 dark scenes (no presenter) for lists, formulas or comparisons.
- Max two cards per scene. Last scene states the call to action only if the script has one.

## Schema
`lines`, joined in order over all scenes, must equal script.txt word for word.

```json
{"scenes": [
  {"theme": "light", "presenter": "center",
   "lines": [{"t": "you might be", "s": "serif"}, {"t": "Wasting Money", "s": "big"}, {"t": "on ads", "s": "serif"}],
   "widgets": [{"type": "tape", "text": "WASTING MONEY"}]},
  {"theme": "dark", "presenter": "none",
   "lines": [{"t": "what you actually need is", "s": "serif"}, {"t": "a formula", "s": "big"}],
   "widgets": [{"type": "list", "items": ["A hook", "A message", "A reason"]}]}
]}
```

`presenter`: center | left | right | none
`widgets`:
- `{"type":"pill","text":"..."}` small black label
- `{"type":"stat","label":"Ad spend","value":4820,"prefix":"$"}` counting card
- `{"type":"list","items":[...]}` up to 4 numbered rows
- `{"type":"tape","text":"..."}` moving diagonal strip behind the presenter
- `{"type":"stamp","text":"SCROLLED PAST"}` red stamp
- `{"type":"image","path":"assets/product.png"}` user-supplied picture or screenshot

With `left` or `right`, widgets go to the opposite side automatically (470 px wide, inside safe margins).
Optional `"hold": 1.4` on any scene adds extra visual breathing/comparison time (when running without `voice.wav`).
Devanagari Hindi text automatically switches to `Anek Devanagari 800` (`big`) and `Noto Sans Devanagari 500` (`serif`); light scenes use high-contrast `#4E6800` for `big` keywords, dark scenes use `#C6F04A`.

