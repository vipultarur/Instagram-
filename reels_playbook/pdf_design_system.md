# Tarur Infotech — Locked PDF Design System (Always Apply)

Whenever Vipul asks to generate **any PDF** (prompt packs, DM guides, checklists, portfolios, proposals, tutorials, lead magnets), **always use this exact visual theme, layout structure, and profile branding** — changing **only the content** to fit the requested topic.

---

## 1. Profile & Link Identity (Permanent)
- **Full Name:** `Vipul Tarur`
- **Instagram Handle:** `@vipultarur`
- **Clickable Instagram URL (embed as real clickable PDF `<a href="...">` link):**
  `https://www.instagram.com/vipultarur?evlk=MTdhbmhmY2MzaHV2Zw==`
- **Brand:** `Tarur Infotech` — App & Website Developer · India
- **Saved Avatar Asset:** `reels_playbook/assets/vipul_avatar_square.jpg` (`400×400` tight head-and-shoulders crop with headroom so circular border never clips hair). Always update/replace only if Vipul uploads a newer profile photo.

---

## 2. Color Palette & Typography
- **Dark Cover & Closing Page Canvas:** Matte obsidian `#0E0F0E`
- **Inner Pages Canvas:** Crisp pure white `#FFFFFF`
- **Primary Accent:** Electric acid-lime `#C8F528` (pills, highlight underline, left accent stripe, concentric ring, diamond, CTA pill button, dark-tag text)
- **Prompt / Content Container Fill:** Soft pale-lime `#F4F9E6` with `4.5px solid #C8F528` left accent stripe and `10px` rounded corners
- **Inner Prompt / Copy Boxes:** Crisp white `#FFFFFF`, `1px solid #CFE09A` border, `5–6px` radius, monospace text (`Liberation Mono` / `DejaVu Sans Mono`)
- **Dark Tags / Section Bars / Step Circles:** `#0E0F0E` background with `#C8F528` uppercase bold text (or white numbers inside circles)
- **Secondary Body / Muted Text:** `#1F221F` / `#464B46` / `#6B706B` on white; `#D2D5D0` / `#8A8F8A` on dark
- **Headlines:** Bold geometric sans (`Liberation Sans` / `DejaVu Sans`), tight tracking (`-0.02em` to `-0.03em`); selective lime bottom-half marker highlight on Page 2 heading.

---

## 3. Page-by-Page Mandatory Structure (A4 Portrait, Full-Bleed `210mm × 297mm`, `@page { margin: 0 }`)

### First Page (Dark Cover — `#0E0F0E`)
- **Header (minimal — NO profile photo or handle here):** Solid acid-lime pill `TARUR INFOTECH` on the left only.
- **Body (inside the main area):**
  - Big bold 2-line headline: Line 1 white, Line 2 electric lime `#C8F528`.
  - Clean 2–3 line content-matched subtitle + compact outlined pill badges (e.g., counts / key topics).
  - **BIG Featured Clickable Creator Card** (`.cover-creator-card`, linking to `IG_URL`):
    - **`78px × 78px` circular avatar** with `2.8px solid #C8F528` ring
    - `CREATED BY` kicker + **large bold `Vipul Tarur` (`18pt`)** + **`@vipultarur` (`11pt` lime)** + `Founder, Tarur Infotech · Tap to follow`
  - Subtle **geometric motif** on lower-right: thin lime outer circle, subtle white inner circle, rotated acid-lime diamond (MUST NOT overlap text or creator card).
- **Footer (minimal — NO profile photo or link here):** Subtle `TARUR INFOTECH · 2026 EDITION` left, `App & Website Developer · India` right.

### Inner Pages (White — `#FFFFFF`)
- **Top Header Bar (EVERY inner page):**
  - Left: **Circular avatar (`26px`) + `Vipul Tarur` + `@vipultarur`** wrapped in clickable `<a href="IG_URL">`.
  - Right: Solid **electric-lime section pill** (e.g., `HOW TO USE`, `VIDEO EFFECTS`, `GRID EFFECTS`, `PHOTO SHORTCUTS`, `CHECKLIST`).
  - Crisp `1.8px solid #0E0F0E` horizontal rule directly beneath header.
- **Page 2 (How-To-Use & Index Page):**
  - Big bold heading with lime marker highlight (`Three steps. ...`).
  - `3` numbered solid black circles (`1`, `2`, `3`).
  - Full-width black rounded pill bar(s) with electric-lime uppercase text + crisp 3-column outlined rounded index cards (or compact chip box).
  - Brief centered honest transparency note when prompts/commands are shorthand labels (not built-in magic switches).
- **Content Pages (Pages 3 to N-1):**
  - Full-height pale-lime sheet (`.lime-sheet`) holding cleanly spaced prompt/content blocks, checklists, tables, or guides.
  - Zero orphan cards, balanced density per page, explicit manual page breaks where needed.
- **Footer (EVERY inner page):**
  - Subtle `1px solid #E2E4E0` top border; left clickable `@vipultarur · Tarur Infotech`; right `Page X of N`.

### Last Page (Dark Closing CTA — `#0E0F0E`)
- **Header (minimal — NO profile photo or handle here):** Solid acid-lime pill `TARUR INFOTECH` on the left only.
- **Body (inside the main area):**
  - Big bold 2-line closing headline matched to content (Line 1 white, Line 2 electric lime `#C8F528` — e.g., `Need an app or / website built?`).
  - Short 2-line bio/pitch matched to the topic (Vipul, Founder of Tarur Infotech, App & Website Developer).
  - Crisp **2×2 thin-bordered dark card grid** summarizing 4 tailored services/takeaways (lime card titles).
  - **BIG Full-Width Featured Clickable Creator Card** (`.end-creator-card`, linking to `IG_URL`):
    - **`88px × 88px` circular avatar** with `3px solid #C8F528` ring
    - `CONNECT ON INSTAGRAM` kicker + **large bold `Vipul Tarur` (`21pt`)** + **`@vipultarur` (`12.5pt` lime)** + topic-appropriate CTA line (e.g., `DM for Apps, Websites & Collaborations`)
    - Right side: Solid **acid-lime pill button `Visit Profile →`**
- **Footer (minimal — NO profile photo or link here):** `© Tarur Infotech · 2026 Edition` left, `Page N of N` right.

---

## 4. Technical Build & QA Checklist (Always Verify)
1. Render HTML/CSS → PDF using headless Chrome (`google-chrome-stable --headless=new --disable-gpu --no-sandbox --no-pdf-header-footer --print-to-pdf=...`) so clickable URI links and crisp fonts stay intact.
2. Verify exact page count AND verify clickable Instagram link annotations exist in the generated PDF bytes (`instagram.com/vipultarur`).
3. Visually inspect **every single page** via `view_file` to confirm zero clipped text, zero orphan cards, zero ring overlap on Page 1, crisp avatar headroom, and balanced spacing.
4. Keep content **100% honest** — never claim shorthand labels are built-in commands, and never copy third-party text/branding (only this studio UI system).
