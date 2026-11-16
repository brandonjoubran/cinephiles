import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _materialize_google_creds_from_env() -> None:
    """On Render, paste the service-account JSON into GOOGLE_CREDS_JSON."""
    raw = os.getenv("GOOGLE_CREDS_JSON", "").strip()
    if not raw:
        return
    path = Path(os.getenv("GOOGLE_CREDS_FILE", "/tmp/google-creds.json"))
    path.write_text(raw, encoding="utf-8")
    os.environ["GOOGLE_CREDS_FILE"] = str(path)


_materialize_google_creds_from_env()

ENV = os.getenv("ENV", "dev")
SPREADSHEET_NAME = os.getenv("SPREADSHEET_NAME", "OnlyCinephilesDB_Dev")
GOOGLE_CREDS_FILE = os.getenv("GOOGLE_CREDS_FILE", "onlycinephiles-b6b986d3cb57.json")
TMDB_API_KEY = os.getenv("API_KEY", "")
TMDB_API_READ_TOKEN = os.getenv("API_READ_TOKEN", "")


def tab(name: str) -> str:
    """Return the real tab name for this process.

    ENV=dev reads TEST-Movies. ENV=prod reads PROD-Movies.
    Unprefixed tabs (Watchlist, Users, …) are the old live sheets and are never used.
    """
    if ENV == "dev":
        return f"TEST-{name}"
    if ENV == "prod":
        return f"PROD-{name}"
    raise RuntimeError(
        f"ENV must be 'dev' or 'prod' (got {ENV!r}). "
        "Refusing to open the unprefixed live tabs."
    )


# Folder for on-disk sheet cache (see infrastructure/cache.py). Override in .env if needed.
CACHE_DIR = os.getenv("CACHE_DIR", ".cache")


def cache_file_path() -> str:
    """Path to the JSON cache file for the current env and spreadsheet.

    Example: ``.cache/dev__OnlyCinephilesDB_Dev.json``

    Uses ``ENV`` and ``SPREADSHEET_NAME`` so TEST tabs and PROD tabs never
    share the same cache file.
    """
    safe_name = SPREADSHEET_NAME.replace("/", "_").replace(" ", "_")
    return os.path.join(CACHE_DIR, f"{ENV}__{safe_name}.json")
