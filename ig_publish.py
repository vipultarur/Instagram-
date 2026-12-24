#!/usr/bin/env python3
"""Publish a Reel or Image via the official Instagram Content Publishing API.

Two-step container flow (stdlib only, zero cost):
  1. POST /{user_id}/media          -> create container (video_url must be public HTTPS)
  2. GET  /{container_id}?fields=status_code  -> poll until FINISHED
  3. POST /{user_id}/media_publish  -> publish live

Use --dry-run to preview requests and check your 24h quota without publishing.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_HOST = os.environ.get("IG_API_HOST", "graph.instagram.com")
DEFAULT_VERSION = os.environ.get("IG_API_VERSION", "v27.0")
DEFAULT_USER_ID = os.environ.get("IG_USER_ID", "me")


def http_json(url: str, data: dict | None = None) -> dict:
    encoded = urllib.parse.urlencode(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=encoded, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code}: {body}") from exc


def check_quota(host: str, version: str, user_id: str, token: str) -> dict:
    params = urllib.parse.urlencode({"fields": "config,quota_usage", "access_token": token})
    return http_json(f"https://{host}/{version}/{user_id}/content_publishing_limit?{params}")


def wait_for_container(host: str, version: str, container_id: str, token: str, timeout_s: int = 180) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        params = urllib.parse.urlencode({"fields": "status_code,status", "access_token": token})
        status = http_json(f"https://{host}/{version}/{container_id}?{params}")
        code = status.get("status_code")
        print(f"Container {container_id} status: {code}")
        if code == "FINISHED":
            return
        if code in {"ERROR", "EXPIRED"}:
            raise SystemExit(f"Container failed: {json.dumps(status)}")
        time.sleep(5)
    raise SystemExit(f"Timed out waiting for container {container_id} after {timeout_s}s.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Official Instagram Reel/Image publisher")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--version", default=DEFAULT_VERSION)
    parser.add_argument("--user-id", default=DEFAULT_USER_ID)
    parser.add_argument("--type", choices=["REELS", "IMAGE"], required=True)
    parser.add_argument("--media-url", required=True, help="Public HTTPS URL to video (.mp4) or image (.jpg)")
    parser.add_argument("--caption", default="")
    parser.add_argument("--no-feed", action="store_true", help="For REELS: do not share to main profile grid")
    parser.add_argument("--dry-run", action="store_true", help="Preview payload without calling publish")
    args = parser.parse_args()

    payload = {"caption": args.caption}
    if args.type == "REELS":
        payload["media_type"] = "REELS"
        payload["video_url"] = args.media_url
        payload["share_to_feed"] = "false" if args.no_feed else "true"
    else:
        payload["image_url"] = args.media_url

    if args.dry_run:
        print("DRY RUN — would POST to:", f"https://{args.host}/{args.version}/{args.user_id}/media")
        print(json.dumps(payload, indent=2))
        return 0

    token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
    if not token:
        raise SystemExit("INSTAGRAM_ACCESS_TOKEN is not set.")

    quota = check_quota(args.host, args.version, args.user_id, token)
    print("24h publishing quota:", json.dumps(quota))

    payload["access_token"] = token
    created = http_json(f"https://{args.host}/{args.version}/{args.user_id}/media", data=payload)
    container_id = created.get("id")
    if not container_id:
        raise SystemExit(f"Unexpected create response: {created}")
    print(f"Created container: {container_id}")

    wait_for_container(args.host, args.version, container_id, token)

    published = http_json(
        f"https://{args.host}/{args.version}/{args.user_id}/media_publish",
        data={"creation_id": container_id, "access_token": token},
    )
    print("Published successfully:", json.dumps(published, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
