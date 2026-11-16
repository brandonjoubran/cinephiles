#!/usr/bin/env python3
"""Fill FilmLog holes from each member's Letterboxd RSS, lowest watch count first.

HTML tag/diary pages are Cloudflare-blocked for scripts. RSS still works and
covers each member's recent diary (usually ~25 entries). Club films in that
window get upserted into FilmLog.

Writes the same rows to TEST-FilmLog, PROD-FilmLog, and the live FilmLog tab
so all three stay in sync.

    ENV=dev .venv/bin/python scripts/backfill_film_log.py
    ENV=dev .venv/bin/python scripts/backfill_film_log.py --write
    ENV=dev .venv/bin/python scripts/backfill_film_log.py --write --user meganyip1211
"""
from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from infrastructure.cache import cache
from infrastructure.letterboxd_rss import fetch_user_films
from infrastructure.sheet_rows import append_row_by_headers, update_row_by_headers
from infrastructure.sheets_client import _get_spreadsheet
from models.film_log import FilmLog
from service.letterboxd_service import _to_film_log

FILM_LOG_TABS = ("TEST-FilmLog", "PROD-FilmLog", "FilmLog")
PAUSE_SEC = 1.5


def _selected_slugs(spreadsheet) -> list[str]:
    # Prefer TEST-Selected (may be slightly ahead); fall back to live Selected.
    for title in ("TEST-Selected", "PROD-Selected", "Selected"):
        try:
            rows = spreadsheet.worksheet(title).get_all_records()
            slugs = [str(r.get("SLUG") or "").strip() for r in rows]
            slugs = [s for s in slugs if s]
            if slugs:
                return slugs
        except Exception:
            continue
    return []


def _users_lowest_first(spreadsheet) -> list[tuple[str, int]]:
    users = [
        str(r.get("USERNAME") or "").strip()
        for r in spreadsheet.worksheet("TEST-Users").get_all_records()
    ]
    users = [u for u in users if u]
    counts = Counter()
    for row in spreadsheet.worksheet("TEST-FilmLog").get_all_records():
        username = str(row.get("USERNAME") or "").strip()
        if username:
            counts[username] += 1
    return sorted(((u, counts.get(u, 0)) for u in users), key=lambda item: (item[1], item[0].lower()))


def _logged_slugs(spreadsheet, username: str) -> set[str]:
    return {
        str(row.get("SLUG") or "").strip()
        for row in spreadsheet.worksheet("TEST-FilmLog").get_all_records()
        if str(row.get("USERNAME") or "").strip() == username and row.get("SLUG")
    }


def _with_retry(action, attempts: int = 6, base_delay: float = 8.0):
    import gspread

    for attempt in range(attempts):
        try:
            return action()
        except gspread.exceptions.APIError as exc:
            if attempt == attempts - 1 or getattr(exc.response, "status_code", None) != 429:
                raise
            wait = base_delay * (attempt + 1)
            print(f"  Sheets 429 — waiting {wait:.0f}s")
            time.sleep(wait)


def _upsert_film_log(sheet, rows: list[dict], film_log: FilmLog) -> tuple[str, list[dict]]:
    fields = {
        "username": film_log.username,
        "slug": film_log.slug,
        "title": film_log.title,
        "rating": film_log.rating if film_log.rating else "",
        "has_review": "TRUE" if film_log.has_review else "FALSE",
        "word_count": film_log.word_count,
        "review_link": film_log.review_link,
        "updated_at": film_log.updated_at,
    }
    for index, row in enumerate(rows):
        if row.get("USERNAME") == film_log.username and row.get("SLUG") == film_log.slug:
            _with_retry(lambda: update_row_by_headers(sheet, index + 2, fields))
            rows[index] = {
                "USERNAME": film_log.username,
                "SLUG": film_log.slug,
                "TITLE": film_log.title,
                "RATING": fields["rating"],
                "HAS_REVIEW": fields["has_review"],
                "WORD_COUNT": film_log.word_count,
                "REVIEW_LINK": film_log.review_link,
                "UPDATED_AT": film_log.updated_at,
            }
            return "updated", rows
    _with_retry(lambda: append_row_by_headers(sheet, fields))
    rows.append({
        "USERNAME": film_log.username,
        "SLUG": film_log.slug,
        "TITLE": film_log.title,
        "RATING": fields["rating"],
        "HAS_REVIEW": fields["has_review"],
        "WORD_COUNT": film_log.word_count,
        "REVIEW_LINK": film_log.review_link,
        "UPDATED_AT": film_log.updated_at,
    })
    return "added", rows


def sync_user(spreadsheet, username: str, selected: list[str], write: bool) -> dict:
    logged = _logged_slugs(spreadsheet, username)
    films = fetch_user_films(username, slugs=selected)
    new_slugs = sorted(set(films) - logged)
    result = {
        "username": username,
        "logged_before": len(logged),
        "rss_club": len(films),
        "new": new_slugs,
        "added": 0,
        "updated": 0,
    }
    if not write:
        return result

    today = date.today()
    # Only insert missing club films from RSS (skip rows already in TEST-FilmLog).
    to_write = {slug: films[slug] for slug in new_slugs}
    if not to_write:
        return result

    for title in FILM_LOG_TABS:
        sheet = _with_retry(lambda t=title: spreadsheet.worksheet(t))
        rows = _with_retry(lambda: sheet.get_all_records())
        for film in to_write.values():
            film_log = _to_film_log(username, film, today)
            action, rows = _upsert_film_log(sheet, rows, film_log)
            if title == "TEST-FilmLog":
                result["added" if action == "added" else "updated"] += 1
            time.sleep(1.0)
        time.sleep(3.0)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Write FilmLog tabs. Omit for preview.")
    parser.add_argument("--user", action="append", default=[], help="Only this username (repeatable).")
    parser.add_argument("--pause", type=float, default=PAUSE_SEC, help="Seconds between users.")
    args = parser.parse_args()

    spreadsheet = _get_spreadsheet()
    selected = _selected_slugs(spreadsheet)
    print(f"Selected club films: {len(selected)}")

    ordered = _users_lowest_first(spreadsheet)
    if args.user:
        wanted = {name.lower() for name in args.user}
        ordered = [item for item in ordered if item[0].lower() in wanted]

    print("Order (lowest FilmLog count first):")
    for username, count in ordered:
        print(f"  {count:3d}  {username}")
    print()

    totals_new = 0
    for username, count in ordered:
        print(f"--- {username} (was {count}) ---")
        result = sync_user(spreadsheet, username, selected, write=args.write)
        print(
            f"  rss club hits={result['rss_club']}  "
            f"new={len(result['new'])}  "
            f"{result['new']}"
        )
        if args.write:
            print(f"  wrote added={result['added']} updated={result['updated']}")
            totals_new += result["added"]
        time.sleep(args.pause)

    if args.write:
        cache.clear()
        print(f"\nDone. New TEST-FilmLog rows added: {totals_new}. Cache cleared.")
    else:
        print("\nDry run. Re-run with --write to update FilmLog tabs.")


if __name__ == "__main__":
    main()
