#!/usr/bin/env python3
"""Tv-live: a small M3U/M3U8 playlist checker.

Parse an IPTV-style playlist, check which stream URLs are still reachable,
and optionally write a cleaned playlist containing only the working channels.

Only the Python standard library is used, so it runs anywhere Python 3.9+
is available with no installation step.

Examples:
    python3 tv_live.py playlist.m3u
    python3 tv_live.py https://example.com/playlist.m3u --timeout 5
    python3 tv_live.py playlist.m3u --output working.m3u --workers 20
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Channel:
    name: str
    url: str
    info_line: str = ""
    group: str = ""
    ok: bool | None = None
    status: int | None = None
    elapsed_ms: int | None = None
    error: str = ""


_ATTR_RE = re.compile(r'([\w-]+)="([^"]*)"')


def parse_playlist(text: str) -> list[Channel]:
    """Parse M3U/M3U8 text into a list of channels."""
    channels: list[Channel] = []
    pending_info = ""
    pending_name = ""
    pending_group = ""

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF"):
            pending_info = line
            attrs = dict(_ATTR_RE.findall(line))
            pending_group = attrs.get("group-title", "")
            # Channel name is the part after the last comma.
            pending_name = line.rsplit(",", 1)[-1].strip() if "," in line else ""
            continue
        if line.startswith("#"):
            continue
        # A non-comment line is a stream URL.
        channels.append(
            Channel(
                name=pending_name or line,
                url=line,
                info_line=pending_info,
                group=pending_group,
            )
        )
        pending_info = pending_name = pending_group = ""
    return channels


def load_playlist(source: str, timeout: float = 10.0) -> str:
    """Load playlist text from a local file path or an http(s) URL."""
    if source.startswith(("http://", "https://")):
        req = urllib.request.Request(source, headers={"User-Agent": "Tv-live/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    return Path(source).read_text(encoding="utf-8", errors="replace")


def check_channel(channel: Channel, timeout: float = 5.0) -> Channel:
    """Check one stream URL with a lightweight ranged GET request."""
    start = time.monotonic()
    req = urllib.request.Request(
        channel.url,
        headers={"User-Agent": "Tv-live/1.0", "Range": "bytes=0-1023"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp.read(1024)
            channel.status = resp.status
            channel.ok = 200 <= resp.status < 400
    except urllib.error.HTTPError as exc:
        channel.status = exc.code
        channel.ok = False
        channel.error = f"HTTP {exc.code}"
    except Exception as exc:  # DNS, timeout, TLS, connection reset, ...
        channel.ok = False
        channel.error = type(exc).__name__
    channel.elapsed_ms = int((time.monotonic() - start) * 1000)
    return channel


def check_all(
    channels: list[Channel], timeout: float = 5.0, workers: int = 10
) -> list[Channel]:
    """Check all channels concurrently, preserving playlist order."""
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(check_channel, ch, timeout): i for i, ch in enumerate(channels)}
        for fut in as_completed(futures):
            fut.result()
    return channels


def write_playlist(channels: list[Channel], path: str) -> None:
    lines = ["#EXTM3U"]
    for ch in channels:
        if ch.info_line:
            lines.append(ch.info_line)
        else:
            lines.append(f"#EXTINF:-1,{ch.name}")
        lines.append(ch.url)
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check which channels in an M3U playlist still work.")
    parser.add_argument("source", help="Playlist file path or http(s) URL")
    parser.add_argument("--timeout", type=float, default=5.0, help="Per-stream timeout in seconds (default: 5)")
    parser.add_argument("--workers", type=int, default=10, help="Concurrent checks (default: 10)")
    parser.add_argument("--output", help="Write a cleaned playlist with only working channels")
    parser.add_argument("--quiet", action="store_true", help="Only print the summary")
    args = parser.parse_args(argv)

    try:
        text = load_playlist(args.source)
    except Exception as exc:
        print(f"Could not load playlist: {exc}", file=sys.stderr)
        return 2

    channels = parse_playlist(text)
    if not channels:
        print("No channels found in playlist.", file=sys.stderr)
        return 2

    check_all(channels, timeout=args.timeout, workers=args.workers)

    working = [ch for ch in channels if ch.ok]
    if not args.quiet:
        for ch in channels:
            mark = "OK  " if ch.ok else "FAIL"
            detail = f"{ch.elapsed_ms}ms" if ch.ok else (ch.error or "unreachable")
            group = f"[{ch.group}] " if ch.group else ""
            print(f"{mark} {group}{ch.name} ({detail})")
    print(f"\n{len(working)}/{len(channels)} channels working.")

    if args.output:
        write_playlist(working, args.output)
        print(f"Wrote {len(working)} working channels to {args.output}")
    return 0 if working else 1


if __name__ == "__main__":
    raise SystemExit(main())
