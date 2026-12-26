#!/usr/bin/env python3
"""News Radar — query a real-time world news radar from your agent.

The radar scans ~50 international sources every 15 minutes, deduplicates
by event, classifies into 12 categories and star-rates 1-5 by how many
outlets carry the same story. This script reads the public dataset
(title + short excerpt + source link only) and filters it locally.

Data: https://news-radar-day.pages.dev/news.json (updated every 15 min)
Override with $NEWS_RADAR_URL. Responses are cached locally for
10 minutes with ETag revalidation — please keep it that way and do
not hammer the endpoint; the data only changes every 15 minutes.

Examples:
  query.py --category geopolitics --min-stars 3
  query.py --category finance --category crypto --min-stars 4 --hours 24
  query.py --keyword Ukraine --keyword ceasefire
  query.py --headlines
  query.py --stats
  query.py --follow-set-category crypto --follow-set-min-stars 3
  query.py --follow            # only items newer than the last follow check
  query.py --follow --follow-all
  query.py --follow-show
  query.py --follow-clear

Categories (English aliases; the dataset's native Chinese names also work):
  headlines, geopolitics, military, finance, tech, crypto, sports,
  entertainment, health, science, society, transport, lifestyle
"""
import argparse
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

DEFAULT_URL = "https://news-radar-day.pages.dev/news.json"
CACHE_TTL = 600  # seconds; radar updates every 15 min


def _config_dir():
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "news-radar")


def _cache_dir():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "news-radar", "cache")
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(base, "news-radar")


CACHE_DIR = _cache_dir()
CACHE_FILE = os.path.join(CACHE_DIR, "news.json")
CACHE_META = os.path.join(CACHE_DIR, "meta.json")
PROFILE_FILE = os.path.expanduser(
    os.environ.get("NEWS_RADAR_PROFILE")
    or os.path.join(_config_dir(), "profile.json")
)

# English alias -> native category name in the dataset
CATEGORY_ALIASES = {
    "headlines": "头条",
    "geopolitics": "地缘政治",
    "military": "军事",
    "finance": "财经市场",
    "markets": "财经市场",
    "tech": "科技",
    "technology": "科技",
    "crypto": "加密货币",
    "sports": "体育",
    "entertainment": "娱乐",
    "health": "健康",
    "science": "科学环境",
    "environment": "科学环境",
    "society": "社会民生",
    "transport": "交通",
    "lifestyle": "生活方式",
}
CATEGORY_EN = {v: k for k, v in CATEGORY_ALIASES.items()
               if k not in ("markets", "technology", "environment")}


def resolve_category(name):
    return CATEGORY_ALIASES.get(name.strip().lower(), name.strip())


def load_profile():
    try:
        with open(PROFILE_FILE, encoding="utf-8") as f:
            profile = json.load(f)
        if isinstance(profile, dict):
            return profile
    except (OSError, ValueError):
        pass
    return {}


def save_profile(profile):
    os.makedirs(os.path.dirname(PROFILE_FILE), exist_ok=True)
    tmp = PROFILE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=1)
    os.replace(tmp, PROFILE_FILE)


def show_profile(profile):
    if not profile:
        print("Follow profile: not set. Use --follow-set-category to follow "
              "one or more categories.")
        return
    cats = [CATEGORY_EN.get(c, c) for c in profile.get("categories") or []]
    print("Follow profile:")
    print(f"  categories: {', '.join(cats) or '(any)'}")
    print(f"  keywords: {', '.join(profile.get('keywords') or []) or '(none)'}")
    print(f"  min stars: {profile.get('min_stars', 1)}")
    print(f"  last checked: {profile.get('last_checked_at') or '(never)'}")


def _read_cache(url):
    try:
        with open(CACHE_META, encoding="utf-8") as f:
            meta = json.load(f)
        if meta.get("source") == url \
                and time.time() - meta["fetched_at"] < CACHE_TTL \
                and os.path.exists(CACHE_FILE):
            with open(CACHE_FILE, encoding="utf-8") as f:
                return json.load(f), meta
    except (OSError, ValueError, KeyError):
        pass
    return None, None


def _write_cache(data, source, etag=None):
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    meta = {"fetched_at": time.time(), "source": source, "etag": etag}
    with open(CACHE_META, "w", encoding="utf-8") as f:
        json.dump(meta, f)
    return meta


def load_data(force=False):
    """Return (data, meta) from the public URL, cached 10 minutes."""
    url = os.environ.get("NEWS_RADAR_URL") or DEFAULT_URL
    if not force:
        data, meta = _read_cache(url)
        if data is not None:
            return data, meta
    meta = {}
    try:
        with open(CACHE_META, encoding="utf-8") as f:
            meta = json.load(f)
    except (OSError, ValueError):
        pass
    # news.json is ~10 MB; a single resp.read() intermittently dies with
    # http.client.IncompleteRead and falls back to a stale cache. Read in
    # chunks, accept gzip so far fewer bytes cross the wire, and retry
    # transient failures before giving up to the stale-cache fallback.
    last_exc = None
    for attempt in range(3):
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "news-radar-skill/1.0")
        req.add_header("Accept-Encoding", "gzip")
        if meta.get("etag") and meta.get("source") == url \
                and os.path.exists(CACHE_FILE):
            req.add_header("If-None-Match", meta["etag"])
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                chunks = []
                while True:
                    chunk = resp.read(262144)
                    if not chunk:
                        break
                    chunks.append(chunk)
                raw = b"".join(chunks)
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                data = json.loads(raw.decode("utf-8"))
                return data, _write_cache(data, url, resp.headers.get("ETag"))
        except urllib.error.HTTPError as e:
            if e.code == 304 and os.path.exists(CACHE_FILE):
                with open(CACHE_FILE, encoding="utf-8") as f:
                    data = json.load(f)
                return data, _write_cache(data, url, meta.get("etag"))
            raise SystemExit(f"News Radar fetch failed: HTTP {e.code} from {url}")
        except Exception as e:  # noqa: BLE001 - retry, then fall through
            last_exc = e
            if attempt < 2:
                time.sleep(1 + attempt)
    e = last_exc
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, encoding="utf-8") as f:
            data = json.load(f)
        meta = _write_cache(data, url, meta.get("etag"))
        meta["stale_fallback"] = str(e)
        return data, meta
    raise SystemExit(f"News Radar fetch failed: {e} ({url})")


def parse_time(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def item_time(item):
    return parse_time(item.get("published_at") or "") or parse_time(
        item.get("first_seen") or ""
    )


def query(data, args):
    now = datetime.now(timezone.utc)
    items = data.get("items", [])
    if args.headlines:
        args.min_stars = max(args.min_stars, 4)
        args.hours = args.hours or 24
        args.sort = "stars"
    out = []
    since = getattr(args, "since", None)
    for it in items:
        if args.category:
            cats = set(args.category)
            if it.get("primary_category") not in cats \
                    and not cats.intersection(it.get("tags") or []):
                continue
        if since:
            t = item_time(it)
            if t is None or t <= since:
                continue
        if it.get("stars", 0) < args.min_stars:
            continue
        if args.hours:
            t = item_time(it)
            if t is None or now - t > timedelta(hours=args.hours):
                continue
        if args.keyword:
            hay = (it.get("title", "") + " " + it.get("excerpt", "")).lower()
            hits = [k.lower() in hay for k in args.keyword]
            if args.any_keyword:
                if not any(hits):
                    continue
            elif not all(hits):
                continue
        out.append(it)
    if args.sort == "stars":
        out.sort(key=lambda i: (i.get("stars", 0),
                                item_time(i) or now), reverse=True)
    else:
        out.sort(key=lambda i: item_time(i) or now, reverse=True)
    args.total_matches = len(out)
    return out[: args.limit]


def fmt_item(it):
    t = item_time(it)
    when = t.astimezone().strftime("%m-%d %H:%M") if t else "?"
    outlets = (it.get("signals") or {}).get("outlet_names") or []
    src = ", ".join(outlets[:4]) + (" etc." if len(outlets) > 4 else "")
    cat = CATEGORY_EN.get(it.get("primary_category"),
                          it.get("primary_category"))
    lines = [
        f"{'★' * it.get('stars', 0)} [{cat}] {it.get('title')} "
        f"({when}, {src})"
    ]
    if it.get("excerpt"):
        lines.append(f"  {it['excerpt'][:200]}")
    lines.append(f"  {it.get('url')}")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(
        description="Query the News Radar real-time world news dataset")
    p.add_argument("--category", action="append", default=[],
                   help="category (English alias or native name); "
                        "repeat for several categories")
    p.add_argument("--min-stars", type=int, default=1)
    p.add_argument("--follow", action="store_true",
                   help="query using the saved follow profile, new items only")
    p.add_argument("--follow-all", action="store_true",
                   help="with --follow, ignore last-checked time "
                        "(does not advance it)")
    p.add_argument("--follow-set-category", action="append", default=[],
                   help="save one or more followed categories")
    p.add_argument("--follow-set-keyword", action="append", default=[],
                   help="save followed keyword(s); repeatable")
    p.add_argument("--follow-set-min-stars", type=int,
                   help="save followed minimum star rating (1-5)")
    p.add_argument("--follow-show", action="store_true",
                   help="show follow profile")
    p.add_argument("--follow-clear", action="store_true",
                   help="delete follow profile")
    p.add_argument("--keyword", action="append", default=[],
                   help="repeatable; all must match unless --any-keyword")
    p.add_argument("--any-keyword", action="store_true")
    p.add_argument("--hours", type=float, default=0,
                   help="only items published within N hours")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--sort", choices=["time", "stars"], default="time")
    p.add_argument("--headlines", action="store_true",
                   help="today's headlines: 4-5 stars, last 24h, best first")
    p.add_argument("--stats", action="store_true",
                   help="dataset overview only")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.add_argument("--force", action="store_true", help="bypass cache")
    args = p.parse_args()
    args.since = None
    args.category = [resolve_category(c) for c in args.category]
    args.follow_set_category = [resolve_category(c)
                                for c in args.follow_set_category]

    # Follow-profile management needs no radar data.
    if args.follow_clear:
        try:
            os.remove(PROFILE_FILE)
            print("Follow profile deleted.")
        except OSError:
            print("Follow profile was not set.")
        return
    profile = load_profile()
    if args.follow_set_category or args.follow_set_keyword \
            or args.follow_set_min_stars is not None:
        if args.follow_set_min_stars is not None \
                and not 1 <= args.follow_set_min_stars <= 5:
            p.error("--follow-set-min-stars must be between 1 and 5")
        if args.follow_set_category:
            profile["categories"] = list(
                dict.fromkeys(args.follow_set_category))
        if args.follow_set_keyword:
            profile["keywords"] = list(dict.fromkeys(args.follow_set_keyword))
        if args.follow_set_min_stars is not None:
            profile["min_stars"] = args.follow_set_min_stars
        save_profile(profile)
        print("Follow profile saved.")
        show_profile(profile)
        if not args.follow:
            return
    if args.follow_show:
        show_profile(profile)
        return
    if args.follow:
        if not profile.get("categories") and not profile.get("keywords"):
            raise SystemExit(
                "Follow profile not set. Save one or more categories first, "
                "e.g. --follow-set-category crypto --follow-set-min-stars 3"
            )
        if not args.category:
            args.category = profile.get("categories") or []
        if not args.keyword:
            args.keyword = profile.get("keywords") or []
        if args.min_stars == 1:
            args.min_stars = int(profile.get("min_stars") or 1)
        if not args.follow_all:
            args.since = parse_time(profile.get("last_checked_at") or "")

    t0 = time.time()
    data, meta = load_data(force=args.force)
    generated = parse_time(data.get("generated_at") or "")
    age_min = (datetime.now(timezone.utc) - generated).total_seconds() / 60 \
        if generated else None

    if args.stats:
        print(f"generated_at: {data.get('generated_at')} "
              f"(age {age_min:.0f} min)" if age_min is not None else "")
        print(f"source: {meta.get('source')}")
        print(f"total: {data.get('total')}")
        for cat, n in sorted((data.get("counts") or {}).items(),
                             key=lambda kv: -kv[1]):
            print(f"  {CATEGORY_EN.get(cat, cat)}: {n}")
        return

    results = query(data, args)
    if args.follow and not args.follow_all and data.get("generated_at") \
            and getattr(args, "total_matches", 0) <= len(results):
        # Advance only to the data snapshot time, so items published after
        # this snapshot but before the next query are never skipped.
        # If --limit truncated the list, do not advance: unseen matches
        # must still count as new on the next check.
        profile["last_checked_at"] = data["generated_at"]
        save_profile(profile)
    if args.format == "json":
        print(json.dumps({
            "generated_at": data.get("generated_at"),
            "data_age_minutes": round(age_min) if age_min is not None else None,
            "source": meta.get("source"),
            "follow_categories": (
                [CATEGORY_EN.get(c, c) for c in args.category]
                if args.follow else None),
            "new_only_since": args.since.isoformat() if args.since else None,
            "count": len(results),
            "items": [{
                "title": i.get("title"), "excerpt": i.get("excerpt"),
                "url": i.get("url"),
                "category": CATEGORY_EN.get(i.get("primary_category"),
                                            i.get("primary_category")),
                "tags": [CATEGORY_EN.get(t, t) for t in i.get("tags") or []],
                "stars": i.get("stars"),
                "published_at": i.get("published_at"),
                "outlets": (i.get("signals") or {}).get("outlet_names"),
            } for i in results],
        }, ensure_ascii=False, indent=1))
        return

    print(f"Radar data generated {data.get('generated_at')}"
          + (f" (~{age_min:.0f} min ago)" if age_min is not None else "")
          + f", {data.get('total')} items total, {len(results)} shown"
          + (f" ({args.total_matches} match; --limit truncated"
             + (", follow checkpoint not advanced"
                if args.follow and not args.follow_all else "")
             + "; raise --limit to see all)"
             if getattr(args, "total_matches", 0) > len(results) else "")
          + f", query took {time.time() - t0:.1f}s")
    if args.follow:
        cats = ", ".join(CATEGORY_EN.get(c, c) for c in args.category) \
            or "any category"
        print(f"(follow profile: {cats}, >={args.min_stars} stars"
              + (f", new since {args.since.isoformat()})" if args.since
                 else ", all matches)"))
    if meta.get("stale_fallback"):
        print("(note: live fetch failed, showing cached copy; "
              "data may not be the latest round)")
    for it in results:
        print(fmt_item(it))


if __name__ == "__main__":
    main()
