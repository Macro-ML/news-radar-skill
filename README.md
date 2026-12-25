# News Radar — Real-Time World News Skill

**Live demo:** https://news-radar-day.pages.dev/

**Install:**

```bash
git clone https://github.com/Macro-ML/news-radar-skill.git
```

No git? On the GitHub repo page use **Code → Download ZIP**, unzip it,
and copy the folder into your agent's skills directory.

Give your AI agent a live news sense. News Radar scans ~50
international sources every 15 minutes, deduplicates by event,
classifies into 12 categories and star-rates 1–5 by how many outlets
carry the same story. Your agent queries the finished dataset —
no scraping, no API key, no model quota spent on classification.

- **Live display:** https://news-radar-day.pages.dev/
- **Dataset:** https://news-radar-day.pages.dev/news.json
- **Source & docs (GitHub):** https://github.com/Macro-ML/news-radar-skill
- **Capafy listing:** https://capafy.ai/agent/news-radar/7517123359
- **Price:** Free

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

Or download the ZIP (**Code → Download ZIP** on GitHub), unzip it,
and copy the folder into your agent's skills directory. Requirements:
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

Stars grade importance by countable signals — how many outlets carry
the story and their tier (5★ = many big outlets, alert-worthy;
4★ = briefing material; 3★ = notable in its category; 1–2★ = long
tail). Stars signal coverage, not guaranteed truth.

### Just tell your agent

No commands to learn — copy a line to your AI agent:

- "Use News Radar to give me today's headlines."
- "Follow tech and finance on News Radar, 4 stars and up, brief me
  every morning."
- "Alert me whenever News Radar gets a new 5-star story."

On first use your agent should ask which categories you follow, how
important a story must be before it reports, and what rhythm you
want (morning/evening briefings, 5★ alerts, both, or on request).
Titles come as clickable links in your language, preferring
free-to-read sources. Note: some source outlets are paywalled for
copyright/commercial reasons — News Radar indexes and links the
latest items, it does not provide full text or bypass paywalls.
Briefings and alerts need your agent platform to support scheduled
tasks/proactive messages; otherwise your agent reports what's new
each time you ask.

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
  Headlines and excerpts belong to their original publishers. Some
  sources require a paid subscription; links prefer free sources
  where available and paywalled-only stories are marked as such.
- Responses are cached locally for 10 minutes (ETag revalidation).
  Please don't poll aggressively — data changes every 15 minutes.
- Sources are mostly English-language international outlets;
  English keywords hit best.
- Free tier, no SLA. The feed may pause or change without notice.
