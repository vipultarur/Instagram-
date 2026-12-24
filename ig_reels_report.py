#!/usr/bin/env python3
"""Fetch ALL Instagram Reels & Media insights and build an IST posting-time report.

Uses Meta's official Instagram Platform API (zero cost, ToS-compliant, stdlib only).
Works with:
  - Instagram API with Instagram Login (IG_API_HOST=graph.instagram.com, IG_USER_ID=me)
  - Unified Login / Facebook Login    (IG_API_HOST=graph.facebook.com,  IG_USER_ID=<id>)

Environment variables:
  INSTAGRAM_ACCESS_TOKEN  (required)
  IG_API_HOST             (optional, default: graph.instagram.com)
  IG_API_VERSION          (optional, default: v27.0)
  IG_USER_ID              (optional, default: me)

Outputs (gitignored):
  data/reels_raw.json
  data/reels_metrics.csv
  reports/best_time_report.md
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30), name="IST")
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

MEDIA_FIELDS = (
    "id,caption,media_type,media_product_type,timestamp,permalink,"
    "like_count,comments_count,thumbnail_url"
)

# Verified metrics for Instagram API v27.0 REELS / media insights
REELS_METRICS_FULL = [
    "views",
    "reach",
    "likes",
    "comments",
    "shares",
    "saved",
    "total_interactions",
    "ig_reels_avg_watch_time",
    "ig_reels_video_view_total_time",
    "reels_skip_rate",
]

# Conservative fallback if any optional metric is unavailable on the account/API mode
REELS_METRICS_FALLBACK = [
    "views",
    "reach",
    "likes",
    "comments",
    "shares",
    "saved",
    "total_interactions",
]

DEFAULT_HOST = os.environ.get("IG_API_HOST", "graph.instagram.com")
DEFAULT_VERSION = os.environ.get("IG_API_VERSION", "v27.0")
DEFAULT_USER_ID = os.environ.get("IG_USER_ID", "me")


def api_get(url: str) -> dict:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {body}") from exc


def parse_ig_timestamp(ts: str) -> datetime:
    """Parse ISO-8601 timestamps like '2026-12-20T12:30:00+0000' into aware UTC datetime."""
    if ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    elif len(ts) >= 5 and (ts[-5] in "+-") and ":" not in ts[-5:]:
        ts = ts[:-2] + ":" + ts[-2:]
    return datetime.fromisoformat(ts).astimezone(timezone.utc)


def fetch_all_media(host: str, version: str, user_id: str, token: str, limit: int) -> list[dict]:
    items: list[dict] = []
    params = urllib.parse.urlencode(
        {"fields": MEDIA_FIELDS, "limit": min(limit, 100), "access_token": token}
    )
    next_url: str | None = f"https://{host}/{version}/{user_id}/media?{params}"
    while next_url and len(items) < limit:
        data = api_get(next_url)
        batch = data.get("data", [])
        items.extend(batch)
        next_url = data.get("paging", {}).get("next")
    return items[:limit]


def fetch_media_insights(host: str, version: str, media_id: str, token: str) -> dict:
    for metric_list in (REELS_METRICS_FULL, REELS_METRICS_FALLBACK):
        params = urllib.parse.urlencode(
            {"metric": ",".join(metric_list), "access_token": token}
        )
        url = f"https://{host}/{version}/{media_id}/insights?{params}"
        try:
            res = api_get(url)
            parsed: dict[str, float | int | None] = {}
            for entry in res.get("data", []):
                name = entry.get("name")
                values = entry.get("values") or []
                if name and values:
                    parsed[name] = values[0].get("value")
            return parsed
        except RuntimeError:
            continue
    return {}


def fetch_online_followers(host: str, version: str, user_id: str, token: str) -> dict | None:
    params = urllib.parse.urlencode(
        {"metric": "online_followers", "period": "lifetime", "access_token": token}
    )
    url = f"https://{host}/{version}/{user_id}/insights?{params}"
    try:
        res = api_get(url)
        data = res.get("data", [])
        if data and data[0].get("values"):
            return data[0]["values"][0].get("value")
    except RuntimeError:
        return None
    return None


def enrich_reels(
    media_items: list[dict], host: str, version: str, token: str
) -> list[dict]:
    rows: list[dict] = []
    for m in media_items:
        product_type = (m.get("media_product_type") or "").upper()
        media_type = (m.get("media_type") or "").upper()
        if product_type != "REELS" and media_type != "VIDEO":
            continue
        ts_utc = parse_ig_timestamp(m["timestamp"])
        ts_ist = ts_utc.astimezone(IST)
        insights = fetch_media_insights(host, version, m["id"], token)

        views = int(insights.get("views") or 0)
        reach = int(insights.get("reach") or 0)
        likes = int(insights.get("likes") if insights.get("likes") is not None else (m.get("like_count") or 0))
        comments = int(insights.get("comments") if insights.get("comments") is not None else (m.get("comments_count") or 0))
        shares = int(insights.get("shares") or 0)
        saved = int(insights.get("saved") or 0)
        total_int = int(insights.get("total_interactions") or (likes + comments + shares + saved))
        avg_watch_ms = insights.get("ig_reels_avg_watch_time")
        skip_rate = insights.get("reels_skip_rate")
        eng_rate = round((total_int / views) * 100, 2) if views > 0 else 0.0

        rows.append(
            {
                "id": m["id"],
                "timestamp_utc": ts_utc.isoformat(),
                "timestamp_ist": ts_ist.strftime("%Y-%m-%d %H:%M IST"),
                "weekday_ist": WEEKDAYS[ts_ist.weekday()],
                "hour_ist": ts_ist.hour,
                "caption_preview": (m.get("caption") or "").replace("\n", " ")[:70],
                "permalink": m.get("permalink") or "",
                "views": views,
                "reach": reach,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "saved": saved,
                "total_interactions": total_int,
                "engagement_rate_pct": eng_rate,
                "avg_watch_time_sec": round(avg_watch_ms / 1000, 2) if isinstance(avg_watch_ms, (int, float)) else None,
                "skip_rate_pct": round(float(skip_rate), 2) if isinstance(skip_rate, (int, float)) else None,
            }
        )
    return rows


def format_hour(hour: int) -> str:
    suffix = "AM" if hour < 12 else "PM"
    h12 = hour % 12 or 12
    return f"{h12}:00 {suffix} IST"


def aggregate(rows: list[dict], key: str) -> list[dict]:
    buckets: dict = defaultdict(list)
    for r in rows:
        buckets[r[key]].append(r)
    summary = []
    for k, grp in buckets.items():
        views = [g["views"] for g in grp]
        ers = [g["engagement_rate_pct"] for g in grp]
        shares = [g["shares"] for g in grp]
        summary.append(
            {
                "key": k,
                "count": len(grp),
                "median_views": round(statistics.median(views), 1),
                "avg_views": round(sum(views) / len(views), 1),
                "avg_er_pct": round(sum(ers) / len(ers), 2),
                "avg_shares": round(sum(shares) / len(shares), 1),
            }
        )
    summary.sort(key=lambda s: (s["median_views"], s["avg_er_pct"]), reverse=True)
    return summary


def build_markdown_report(rows: list[dict], online_followers: dict | None, generated_at: str) -> str:
    lines = [
        "# Instagram Reels Timing Report (IST)",
        "",
        f"Generated: **{generated_at}** · Reels analyzed: **{len(rows)}**",
        "",
    ]
    if not rows:
        lines.append("No Reels found on this account yet.")
        return "\n".join(lines) + "\n"

    total_views = sum(r["views"] for r in rows)
    avg_views = round(total_views / len(rows), 1)
    median_views = round(statistics.median(r["views"] for r in rows), 1)
    avg_er = round(sum(r["engagement_rate_pct"] for r in rows) / len(rows), 2)

    lines += [
        "## Summary",
        f"- **Total Reels views:** {total_views:,}",
        f"- **Average / Median views per Reel:** {avg_views:,} / {median_views:,}",
        f"- **Average engagement rate:** {avg_er}%",
        "",
    ]

    # Top Days
    day_stats = aggregate(rows, "weekday_ist")
    lines += [
        "## Best Days to Post (Ranked by Median Views)",
        "| Day | Reels | Median Views | Avg Views | Avg Shares | Avg Eng. Rate |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for s in day_stats:
        lines.append(
            f"| {s['key']} | {s['count']} | {s['median_views']:,} | {s['avg_views']:,} | {s['avg_shares']} | {s['avg_er_pct']}% |"
        )
    lines.append("")

    # Top Hours
    hour_stats = aggregate(rows, "hour_ist")
    lines += [
        "## Best Hours to Post (IST, Ranked by Median Views)",
        "| Hour (IST) | Reels | Median Views | Avg Views | Avg Shares | Avg Eng. Rate |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for s in hour_stats:
        lines.append(
            f"| {format_hour(int(s['key']))} | {s['count']} | {s['median_views']:,} | {s['avg_views']:,} | {s['avg_shares']} | {s['avg_er_pct']}% |"
        )
    lines.append("")

    # Online followers (when available)
    if online_followers and isinstance(online_followers, dict):
        top_hours = sorted(
            online_followers.items(), key=lambda kv: kv[1], reverse=True
        )[:8]
        lines += [
            "## Follower Online Peaks (API `online_followers`, UTC Hour -> IST)",
            "| Hour (IST) | Active Followers |",
            "|---|---:|",
        ]
        for utc_h_str, count in top_hours:
            utc_h = int(utc_h_str)
            ist_h = (utc_h + 5) % 24
            ist_label = format_hour(ist_h).replace(":00", ":30")
            lines.append(f"| {ist_label} | {count} |")
        lines.append("")

    # Top Reels
    top_reels = sorted(rows, key=lambda r: r["views"], reverse=True)[:15]
    lines += [
        "## Top Reels",
        "| Posted (IST) | Day | Views | Reach | Likes | Cmts | Shares | Saves | ER | Hook / Caption |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in top_reels:
        cap = r["caption_preview"].replace("|", "/") or "*(no caption)*"
        lines.append(
            f"| {r['timestamp_ist']} | {r['weekday_ist'][:3]} | {r['views']:,} | {r['reach']:,} | "
            f"{r['likes']} | {r['comments']} | {r['shares']} | {r['saved']} | {r['engagement_rate_pct']}% | {cap} |"
        )
    lines.append("")
    lines.append(
        "> *Tip: Buckets with only 1–2 Reels have small sample sizes. Aim for 3+ Reels per candidate window to confirm winners.*"
    )
    return "\n".join(lines) + "\n"


def save_outputs(rows: list[dict], online_followers: dict | None, out_dir: Path) -> None:
    data_dir = out_dir / "data"
    report_dir = out_dir / "reports"
    data_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    (data_dir / "reels_raw.json").write_text(
        json.dumps({"reels": rows, "online_followers": online_followers}, indent=2),
        encoding="utf-8",
    )

    if rows:
        fieldnames = list(rows[0].keys())
        with open(data_dir / "reels_metrics.csv", "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    now_ist = datetime.now(IST).strftime("%Y-%m-%d %H:%M IST")
    md = build_markdown_report(rows, online_followers, now_ist)
    (report_dir / "best_time_report.md").write_text(md, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze Instagram Reels and generate an IST timing report")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--version", default=DEFAULT_VERSION)
    parser.add_argument("--user-id", default=DEFAULT_USER_ID)
    parser.add_argument("--limit", type=int, default=200, help="Max media items to scan")
    parser.add_argument("--out-dir", default=".", help="Base directory for data/ and reports/")
    parser.add_argument("--input-json", help="Offline mode: analyze a previously saved reels_raw.json")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)

    if args.input_json:
        payload = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
        rows = payload.get("reels", [])
        online_followers = payload.get("online_followers")
    else:
        token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
        if not token:
            raise SystemExit(
                "INSTAGRAM_ACCESS_TOKEN is not set. "
                "Save it via Antigravity credential card or export it in your shell."
            )
        media_items = fetch_all_media(args.host, args.version, args.user_id, token, args.limit)
        rows = enrich_reels(media_items, args.host, args.version, token)
        online_followers = fetch_online_followers(args.host, args.version, args.user_id, token)

    save_outputs(rows, online_followers, out_dir)
    print(f"Analyzed {len(rows)} Reels.")
    print(f"Report written to: {out_dir / 'reports' / 'best_time_report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
