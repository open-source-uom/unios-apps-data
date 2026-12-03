#!/usr/bin/env python3
"""Validate the unidesk announcements payload before it is deployed."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

MAX_BODY_CHARS = 4000
MAX_ITEMS = 10
DEFAULT_PAYLOAD = Path("unidesk/announcements.json")


def _items(data):
    if isinstance(data, dict):
        data = data.get("announcements")
    if not isinstance(data, list) or not data:
        raise ValueError("payload has no announcements")
    return data


def _stamp(value, where):
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError(f"{where}: unparseable published_at {value!r}") from None
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _newest(path):
    if path is None or not path.is_file() or path.stat().st_size == 0:
        return None
    try:
        items = _items(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        print(f"warning: ignoring previous payload: {exc}", file=sys.stderr)
        return None
    stamps = []
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            stamps.append(_stamp(item.get("published_at"), "previous"))
        except ValueError:
            continue
    return max(stamps) if stamps else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload", type=Path, default=DEFAULT_PAYLOAD)
    parser.add_argument("--prev", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        items = _items(json.loads(args.payload.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        return f"invalid payload: {exc}"

    if len(items) > MAX_ITEMS:
        return f"{len(items)} announcements, limit {MAX_ITEMS}"

    seen = set()
    for index, item in enumerate(items):
        where = f"item {index}"
        if not isinstance(item, dict):
            return f"{where}: not an object"
        for key in ("title", "body"):
            value = item.get(key)
            if not isinstance(value, str) or not value.strip():
                return f"{where}: empty {key}"
        if len(item["body"]) > MAX_BODY_CHARS:
            return f"{where}: body is {len(item['body'])} chars, limit {MAX_BODY_CHARS}"
        try:
            stamp = _stamp(item.get("published_at"), where)
        except ValueError as exc:
            return str(exc)
        if stamp in seen:
            return f"{where}: duplicate published_at {item.get('published_at')}"
        seen.add(stamp)

    newest = max(seen)
    previous = _newest(args.prev)
    if previous is not None and newest < previous:
        return (
            "newest published_at moved backwards: "
            f"{previous.isoformat()} -> {newest.isoformat()} (use [allow-rewind] to override)"
        )

    print(f"ok: {len(items)} announcement(s), newest {newest.isoformat()}")
    return 0


if __name__ == "__main__":
    result = main()
    if isinstance(result, str):
        sys.exit(f"error: {result}")
    sys.exit(result)
