#!/usr/bin/env python3
"""Incrementally resolve YouTube @handles to UC... channel IDs and cache the mapping."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

CHANNEL_ID_PATTERNS = (
    re.compile(r'"channelId"\s*:\s*"(UC[A-Za-z0-9_-]{22})"'),
    re.compile(r'<meta\s+itemprop="identifier"\s+content="(UC[A-Za-z0-9_-]{22})"'),
    re.compile(r'https://www\.youtube\.com/channel/(UC[A-Za-z0-9_-]{22})'),
)
HANDLE_RE = re.compile(r"^@[^\s/]+$")
CHANNEL_URL_HANDLE_RE = re.compile(r"^https?://(?:www\.|m\.)?youtube\.com/(@[^\s/?#]+)(?:[/?#].*)?$")
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def resolve_single_handle(handle: str, timeout: float = 10.0) -> str | None:
    """Fetch a YouTube handle page and extract its UC... channel ID."""
    encoded = urllib.parse.quote(handle, safe="@")
    url = f"https://www.youtube.com/{encoded}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
            "Cookie": "CONSENT=YES+cb.20210328-17-p0.en+FX+000",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            html = resp.read(2 * 1024 * 1024).decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError):
        return None

    for pattern in CHANNEL_ID_PATTERNS:
        match = pattern.search(html)
        if match:
            return match.group(1)
    return None


def collect_handles(paths: list[Path]) -> list[str]:
    """Collect unique @handle entries from AiSList files."""
    seen: set[str] = set()
    handles: list[str] = []
    for path in paths:
        if not path.is_file():
            continue
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                line = raw.strip()
                if m := CHANNEL_URL_HANDLE_RE.match(line):
                    line = m.group(1)
                if HANDLE_RE.match(line) and line not in seen:
                    seen.add(line)
                    handles.append(line)
    return handles


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Incrementally resolve @handles to UC... channel IDs."
    )
    parser.add_argument("inputs", nargs="+", type=Path, help="Input AiSList .txt file(s).")
    parser.add_argument(
        "-m",
        "--map-file",
        type=Path,
        required=True,
        help="Path to handle_map.json cache file (read & updated in place).",
    )
    parser.add_argument(
        "--max-resolve",
        type=int,
        default=500,
        help="Maximum new handles to resolve in this run (0 = unlimited). Default: 500.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=8,
        help="Concurrent HTTP worker threads. Default: 8.",
    )
    args = parser.parse_args(argv)

    handle_map: dict[str, str] = {}
    if args.map_file.is_file():
        with args.map_file.open("r", encoding="utf-8") as fh:
            raw_map = json.load(fh)
        if isinstance(raw_map, dict):
            handle_map = {
                k: v
                for k, v in raw_map.items()
                if isinstance(k, str)
                and isinstance(v, str)
                and re.match(r"^UC[A-Za-z0-9_-]{22}$", v)
            }

    all_handles = collect_handles(args.inputs)
    pending = [h for h in all_handles if h not in handle_map]
    if args.max_resolve > 0:
        pending = pending[: args.max_resolve]

    if not pending:
        print(f"All {len(all_handles)} handles already cached (or 0 pending).")
        return 0

    resolved_count = 0
    failed_count = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = {pool.submit(resolve_single_handle, h): h for h in pending}
        for future in as_completed(futures):
            handle = futures[future]
            channel_id = future.result()
            if channel_id:
                handle_map[handle] = channel_id
                resolved_count += 1
            else:
                failed_count += 1

    args.map_file.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = args.map_file.with_suffix(".tmp")
    with tmp_path.open("w", encoding="utf-8") as fh:
        json.dump(handle_map, fh, separators=(",", ":"), ensure_ascii=False)
    tmp_path.replace(args.map_file)

    print(
        f"Resolved {resolved_count}/{len(pending)} handles "
        f"({failed_count} failed); total cached: {len(handle_map)}/{len(all_handles)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
