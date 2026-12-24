#!/usr/bin/env python3
"""Helper for managing official Instagram API with Instagram Login tokens.

Supports:
  - exchange: short-lived token (1h) -> long-lived token (60d)
  - refresh:  extend an existing long-lived IG Login token (60d)
  - whoami:   verify the token against /me without printing the secret

Uses Python standard library only (zero pip installs).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


DEFAULT_HOST = os.environ.get("IG_API_HOST", "graph.instagram.com")
DEFAULT_VERSION = os.environ.get("IG_API_VERSION", "v27.0")


def http_get_json(url: str) -> dict:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code} error from Meta API: {body}") from exc


def require_ig_login_host(host: str) -> None:
    if host != "graph.instagram.com":
        raise SystemExit(
            f"Refusing to run IG Login token flow against host '{host}'. "
            "ig_exchange_token / ig_refresh_token only apply to graph.instagram.com "
            "(Instagram API with Instagram Login)."
        )


def cmd_whoami(args: argparse.Namespace) -> None:
    token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
    if not token:
        raise SystemExit("INSTAGRAM_ACCESS_TOKEN is not set.")
    params = urllib.parse.urlencode(
        {"fields": "id,username,account_type,media_count", "access_token": token}
    )
    url = f"https://{args.host}/{args.version}/me?{params}"
    data = http_get_json(url)
    print(json.dumps(data, indent=2))


def cmd_exchange(args: argparse.Namespace) -> None:
    require_ig_login_host(args.host)
    short_token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
    app_secret = os.environ.get("IG_APP_SECRET", "").strip()
    if not short_token or not app_secret:
        raise SystemExit("Set both INSTAGRAM_ACCESS_TOKEN (short-lived) and IG_APP_SECRET.")
    params = urllib.parse.urlencode(
        {
            "grant_type": "ig_exchange_token",
            "client_secret": app_secret,
            "access_token": short_token,
        }
    )
    url = f"https://{args.host}/access_token?{params}"
    data = http_get_json(url)
    expires_days = round(data.get("expires_in", 0) / 86400, 1)
    token_out = data.get("access_token", "")
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(token_out + "\n")
        os.chmod(args.output, 0o600)
        print(f"Saved long-lived token to {args.output} (expires in ~{expires_days} days).")
    else:
        print(f"Exchanged successfully (expires in ~{expires_days} days).")
        print("Re-run with --output .ig.token (gitignored) to save safely without printing.")


def cmd_refresh(args: argparse.Namespace) -> None:
    require_ig_login_host(args.host)
    long_token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
    if not long_token:
        raise SystemExit("INSTAGRAM_ACCESS_TOKEN is not set.")
    params = urllib.parse.urlencode(
        {"grant_type": "ig_refresh_token", "access_token": long_token}
    )
    url = f"https://{args.host}/refresh_access_token?{params}"
    data = http_get_json(url)
    expires_days = round(data.get("expires_in", 0) / 86400, 1)
    token_out = data.get("access_token", "")
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(token_out + "\n")
        os.chmod(args.output, 0o600)
        print(f"Saved refreshed token to {args.output} (expires in ~{expires_days} days).")
    else:
        print(f"Refreshed successfully (expires in ~{expires_days} days).")
        print("Re-run with --output .ig.token (gitignored) to save safely without printing.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Instagram Login token utility (stdlib only)")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--version", default=DEFAULT_VERSION)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("whoami", help="Verify token and print profile metadata")

    p_ex = sub.add_parser("exchange", help="Exchange 1h token for 60d long-lived token")
    p_ex.add_argument("--output", help="File path to write token (chmod 600)")

    p_re = sub.add_parser("refresh", help="Refresh a 60d long-lived IG Login token")
    p_re.add_argument("--output", help="File path to write token (chmod 600)")

    args = parser.parse_args()
    if args.command == "whoami":
        cmd_whoami(args)
    elif args.command == "exchange":
        cmd_exchange(args)
    elif args.command == "refresh":
        cmd_refresh(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
