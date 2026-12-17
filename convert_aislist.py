#!/usr/bin/env python3
"""Convert AiSList blocklist/warnlist files into Materialious v2 content-filter JSON."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

CHANNEL_ID_RE = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
HANDLE_RE = re.compile(r"^@[^\s/]+$")


@dataclass
class ParseStats:
    total_lines: int = 0
    blank_lines: int = 0
    comment_lines: int = 0
    channel_ids: list[str] = field(default_factory=list)
    handles: list[str] = field(default_factory=list)
    unmapped: list[str] = field(default_factory=list)
    duplicates: int = 0


def parse_aislist_files(paths: list[Path]) -> ParseStats:
    """Parse one or more AiSList text files into deduplicated channel IDs and handles."""
    stats = ParseStats()
    seen_ids: set[str] = set()
    seen_handles: set[str] = set()

    for path in paths:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for raw_line in fh:
                stats.total_lines += 1
                line = raw_line.strip()
                if not line:
                    stats.blank_lines += 1
                    continue
                if line.startswith("!") or line.startswith("#"):
                    stats.comment_lines += 1
                    continue

                if CHANNEL_ID_RE.match(line):
                    if line in seen_ids:
                        stats.duplicates += 1
                    else:
                        seen_ids.add(line)
                        stats.channel_ids.append(line)
                elif HANDLE_RE.match(line):
                    if line in seen_handles:
                        stats.duplicates += 1
                    else:
                        seen_handles.add(line)
                        stats.handles.append(line)
                else:
                    stats.unmapped.append(line)

    return stats


def build_materialious_filter(channel_ids: list[str], handles: list[str]) -> dict:
    """Build a Materialious v2 content-filter document."""
    filter_by: list[dict] = []

    if channel_ids:
        filter_by.append(
            {
                "type": "video",
                "conditions": [
                    {
                        "field": "authorId",
                        "operator": "equals",
                        "values": channel_ids,
                        "note": "AiSList UC channel IDs (video feed)",
                    }
                ],
            }
        )
        filter_by.append(
            {
                "type": "channel",
                "conditions": [
                    {
                        "field": "authorId",
                        "operator": "equals",
                        "values": channel_ids,
                        "note": "AiSList UC channel IDs (channel results)",
                    }
                ],
            }
        )

    if handles:
        # Materialious VideoSchema has no channelHandle field (authorUrl uses /channel/UC...),
        # so @handle entries can only be mapped to ChannelSchema's channelHandle.
        filter_by.append(
            {
                "type": "channel",
                "conditions": [
                    {
                        "field": "channelHandle",
                        "operator": "equals",
                        "values": handles,
                        "note": "AiSList @handles (channel results only; VideoSchema lacks channelHandle)",
                    }
                ],
            }
        )

    return {
        "version": "v2",
        "createdFor": "materialious",
        "filterBy": filter_by,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert AiSList blocklist/warnlist files to Materialious v2 content-filter JSON."
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="Input AiSList .txt file(s) (e.g. AiSList/aislist_blocklist.txt).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        required=True,
        help="Output JSON file path.",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON with 2-space indentation (larger file size).",
    )
    args = parser.parse_args(argv)

    missing = [p for p in args.inputs if not p.is_file()]
    if missing:
        for p in missing:
            print(f"Error: input file not found: {p}", file=sys.stderr)
        return 1

    stats = parse_aislist_files(args.inputs)
    payload = build_materialious_filter(stats.channel_ids, stats.handles)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as fh:
        if args.pretty:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
        else:
            json.dump(payload, fh, separators=(",", ":"), ensure_ascii=False)
        fh.write("\n")

    size_kb = args.output.stat().st_size / 1024
    print(f"Converted {len(args.inputs)} file(s) -> {args.output} ({size_kb:.1f} KiB)")
    print(
        f"  Lines: {stats.total_lines} total, {stats.comment_lines} comments, "
        f"{stats.blank_lines} blank, {stats.duplicates} duplicates"
    )
    print(f"  Mapped UC channel IDs (video + channel authorId): {len(stats.channel_ids)}")
    print(f"  Mapped @handles (channel.channelHandle only):     {len(stats.handles)}")
    if stats.unmapped:
        print(f"  Unmapped entries ({len(stats.unmapped)}): {stats.unmapped[:10]}")
    else:
        print("  Unmapped entries: 0")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
