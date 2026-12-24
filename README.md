# News Radar — Real-Time World News Skill
Live demo: https://news-radar-day.pages.dev/

Give your AI agent a live news sense. News Radar scans ~50
international sources every 15 minutes, deduplicates by event,
classifies into 12 categories and star-rates 1–5 by how many outlets
carry the same story. Your agent queries the finished dataset —
no scraping, no API key, no model quota spent on classification.

- **Live display:** https://news-radar-day.pages.dev/
- **Dataset:** https://news-radar-day.pages.dev/news.json
- **Price:** Free
- **Also available free on Capafy:** https://capafy.ai/agent/news-radar/7517123359

## Why

Agents answering "what's happening now?" usually burn web searches
and still miss the shape of the day. News Radar pre-digests it:
~7,500 items over a 7-day window, one primary category per story,
5★ for stories every big outlet is carrying. Classification accuracy
is measured by sampled audit — 96.3% and 95.4% in two consecutive
rounds (lenient calibre, December 2026).

## Install

```bash
git clone https://github.com/Macro-ML/news-radar-skill.git
```

Or download the ZIP from the repository page. No API key needed.



Copy this folder into your agent's skills directory. Requirements:
Python 3 (standard library only). Nothing to pip-install, no key.

## Use

```bash
python3 scripts/query.py --headlines                  # today's big stories
python3 scripts/query.py --category geopolitics --min-stars 3
python3 scripts/query.py --category finance --category crypto --hours 24
python3 scripts/query.py --keyword Ukraine --keyword ceasefire
python3 scripts/query.py --stats
```

Categories: `headlines`, `geopolitics`, `military`, `finance`,
`tech`, `crypto`, `sports`, `entertainment`, `health`, `science`,
`society`, `transport`, `lifestyle`.

### Follow only what you care about

Save one category — or several — plus keywords and a star floor,
then check only what's new since last time:

```bash
python3 scripts/query.py --follow-set-category crypto --follow-set-min-stars 3
python3 scripts/query.py --follow
python3 scripts/query.py --follow-show
python3 scripts/query.py --follow-clear
```

## Data and terms

- Updated every 15 minutes; title + short excerpt + source link only.
  Headlines and excerpts belong to their original publishers.
- Responses are cached locally for 10 minutes (ETag revalidation).
  Please don't poll aggressively — data changes every 15 minutes.
- Sources are mostly English-language international outlets;
  English keywords hit best.
- Free tier, no SLA. The feed may pause or change without notice.
