# Instagram Toolkit (₹0, Official Instagram Platform API)

Zero-dependency Python scripts using **Meta's official Instagram API with Instagram Login** (`graph.instagram.com`, API `v27.0`)—no Facebook Page required, no scrapers, no password sharing, and **₹0 API cost**.

## Files
- [`ig_token.py`](ig_token.py) — Verify your token (`whoami`), exchange a 1-hour token for a 60-day token, and refresh before expiry.
- [`ig_reels_report.py`](ig_reels_report.py) — Fetch **all** your Reels & insights, convert timestamps to **IST**, and generate `reports/best_time_report.md` + `data/reels_metrics.csv`.
- [`ig_publish.py`](ig_publish.py) — Official 2-step container publisher for Reels & Images (supports `--dry-run` and checks your 24h publishing quota).
- [`.github/workflows/weekly-reels-report.yml`](.github/workflows/weekly-reels-report.yml) — Optional free weekly GitHub Actions report.

---

## 5-Minute Setup (₹0, No App Review for Your Own Account)

1. Confirm your Instagram account is **Professional** (Creator or Business — you already have this!).
2. Go to [Meta for Developers](https://developers.facebook.com/) → **Create App** → add **Instagram**.
3. Use the current **`instagram_business_*`** scopes (old `business_*` scopes were deprecated on Jan 27, 2025):
   - `instagram_business_basic`
   - `instagram_business_manage_insights` *(for Reels views, reach, shares, watch time, skip rate)*
   - `instagram_business_content_publish` *(for publishing Reels/posts)*
   - `instagram_business_manage_comments` *(optional)*
   - `instagram_business_manage_messages` *(optional)*
4. Add your own Instagram account under **App Roles / Instagram Testers**, accept the invite in Instagram Settings, and generate a **60-day access token**.
   > **2026 Note:** For *newly created* apps, Meta may assign **Unified Login** (`graph.facebook.com`, Business Portfolio owned, still no Facebook Page required) instead of legacy Instagram Login (`graph.instagram.com`). If so, set `IG_API_HOST=graph.facebook.com` and `IG_USER_ID=<your-ig-account-id>`.
5. Store the token securely in **Antigravity's credential card** (`INSTAGRAM_ACCESS_TOKEN`) or locally in `.env` (gitignored) — **never commit tokens to Git**.

---

## Quick Usage

```bash
# 1) Verify your token works
python3 ig_token.py whoami

# 2) Pull ALL Reels + insights and build your IST posting-time report
python3 ig_reels_report.py
# -> reports/best_time_report.md
# -> data/reels_metrics.csv

# 3) Test publishing payload safely (no post created)
python3 ig_publish.py --type REELS --media-url https://example.com/reel.mp4 --caption "Test" --dry-run

# 4) Refresh your 60-day Instagram Login token (graph.instagram.com only)
python3 ig_token.py refresh --output .ig.token
```

## Notes & Official Limits
- **Instagram Login (`graph.instagram.com`) limitations:** No ads/tagging, and account-level `active_follower_count`, `follower_demographics_percentage`, `total_views`, and `viewers` are only on Facebook Login / Unified Login.
- **Reels metrics included:** `views`, `reach`, `likes`, `comments`, `shares`, `saved`, `total_interactions`, `ig_reels_avg_watch_time`, `ig_reels_video_view_total_time`, `reels_skip_rate` (with automatic fallback if any metric is unavailable).
- **Content publishing:** Up to 100 API-published posts per rolling 24 hours (video URL must be a publicly reachable HTTPS link).
