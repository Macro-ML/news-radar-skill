---
name: news-radar
description: Query a real-time world news radar — ~7,500 deduplicated, categorized (12 categories), star-rated (1-5) news items updated every 15 minutes from ~50 international sources. Use when the user asks about current news by topic or category (geopolitics, finance, tech, crypto...), wants today's headlines, follows specific categories, or searches news by keyword. Prefer this over web search for "what's happening now" questions; fall back to web search only for depth on a specific story.
---

# News Radar — Real-Time World News for Agents

A continuously running news pipeline scans ~50 international sources
every 15 minutes, deduplicates by event, classifies each story into
one of 12 categories, and star-rates it 1–5 by how many outlets carry
the same story (4–5★ = major story carried by many big outlets).
The dataset holds ~7,500 items over a 7-day window; 5★ items are
kept permanently.

Classification accuracy is measured, not claimed: sampled audits
against a published adjudication rulebook scored 96.3% and 95.4%
(lenient calibre, two consecutive rounds over a 94% acceptance line,
December 2026). Borderline stories (games → tech/entertainment,
AI investment → tech/finance) may sit in a neighbouring category.

Content is title + short excerpt + source link only — no full text,
no news photos. Always link the user to the source; never invent
details beyond the excerpt.

Classification runs once, centrally, in the radar backend. Querying
costs no model quota on the user's side, whatever model they run.

## How to query

Use the bundled script (Python 3 standard library, nothing to install).
Data is cached locally for 10 minutes with ETag revalidation:

```bash
python3 scripts/query.py [options]
```

| Option | What it does |
|---|---|
| `--category NAME` | Primary category or tag match; repeat to follow several categories. Aliases: `headlines`, `geopolitics`, `military`, `finance`, `tech`, `crypto`, `sports`, `entertainment`, `health`, `science`, `society`, `transport`, `lifestyle` |
| `--min-stars N` | Minimum star rating (4–5★ = big stories) |
| `--keyword WORD` | Title+excerpt keyword; repeatable, all must match (`--any-keyword` for any) |
| `--hours N` | Only items published in the last N hours |
| `--limit N` | Max items returned (default 10) |
| `--sort time\|stars` | Sort by time (default) or stars |
| `--headlines` | Today's headlines: 4–5★ from the last 24h, best first |
| `--stats` | Dataset overview: generated time, total, per-category counts |
| `--format json` | JSON output for further processing |
| `--force` | Bypass the 10-minute cache |

## Follow profile — only the categories you care about

Save one category, or several, plus optional keywords and a star
floor. After that, `--follow` reports only items newer than the last
check — a personal real-time feed without re-stating filters:

```bash
# Follow crypto, 3 stars and up
python3 scripts/query.py --follow-set-category crypto --follow-set-min-stars 3

# Or several categories at once
python3 scripts/query.py --follow-set-category tech --follow-set-category finance --follow-set-keyword AI

python3 scripts/query.py --follow --limit 20   # new since last check
python3 scripts/query.py --follow --follow-all # all matches, checkpoint untouched
python3 scripts/query.py --follow-show         # view profile
python3 scripts/query.py --follow-clear        # delete profile
```

The profile lives in the user's local config directory
(`~/.config/news-radar/profile.json`, `%APPDATA%\news-radar\profile.json`
on Windows; override with `NEWS_RADAR_PROFILE`). If `--limit`
truncates the list, the checkpoint does not advance, so unseen
matches still count as new next time.

## Examples

"What's happening in geopolitics?"

```bash
python3 scripts/query.py --category geopolitics --min-stars 3 --limit 10
```

"Any big finance stories today?"

```bash
python3 scripts/query.py --category finance --min-stars 4 --hours 24
```

"Any progress on a Ukraine ceasefire?" (headlines are mostly English;
English keywords hit best)

```bash
python3 scripts/query.py --keyword Ukraine --keyword ceasefire
```

"Today's headlines"

```bash
python3 scripts/query.py --headlines --limit 15
```

## Answer format

- Lead with a one-sentence conclusion (the biggest story in that
  category right now), then list items.
- Per item: stars, title, source outlets, published time, link.
- State data freshness ("radar data generated ~N minutes ago";
  the script prints it on the first line).
- Speak only from title and excerpt; for depth, link the source
  or search the web.
- Zero hits: say so plainly, try English keywords or a wider
  category before falling back to web search. Never pad.

## Data source and terms

- Display page: https://news-radar-day.pages.dev/
- Dataset: https://news-radar-day.pages.dev/news.json
  (override with `NEWS_RADAR_URL`)
- Updated every 15 minutes. Sources are mostly English-language
  international outlets.
- Headlines, excerpts and links belong to their original publishers;
  this skill only indexes and links to them.
- The script caches for 10 minutes — keep it that way. Do not poll
  the endpoint aggressively; the data changes every 15 minutes.
- Free tier, no SLA: the feed may pause or change without notice.
