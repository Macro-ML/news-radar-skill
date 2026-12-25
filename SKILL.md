---
name: news-radar
description: Query a real-time world news radar — ~7,500 deduplicated, categorized (12 categories), star-rated (1-5) news items updated every 15 minutes from ~50 international sources. Use when the user asks about current news by topic or category (geopolitics, finance, tech, crypto...), wants today's headlines, follows specific categories, or searches news by keyword. On first use, run the three-question onboarding in this skill before querying. Prefer this over web search for "what's happening now" questions; fall back to web search only for depth on a specific story.
---

# News Radar — Real-Time World News for Agents

## What this product is (read this first)

News Radar is a **judgment layer** over world news, not another news
feed. A continuously running pipeline scans ~50 international sources
every 15 minutes, deduplicates stories by event, classifies each
story into one of 12 categories, and star-rates it 1–5. Your job as
the user's agent is to report only what is **new and important** to
that user — not to dump the full feed on them.

- Dataset: ~7,500 items over a 7-day window; 5★ items kept
  permanently. Updated every 15 minutes.
- Content per item: **title + short excerpt + source link only.**
  No full text, no news photos. Depth lives at the source; link the
  user there.
- Classification and star-rating run once, centrally, in the radar
  backend. Querying reads the finished dataset and costs **no model
  quota** on the user's side, whatever model they run.
- Classification accuracy is measured, not claimed: sampled audits
  against a published adjudication rulebook scored 96.3% and 95.4%
  (lenient calibre, two consecutive rounds over a 94% acceptance
  line, December 2026).

## Categories — what goes where

Each story gets one primary category (plus tags). Aliases in
parentheses are what you pass to `--category`.

| Category | Covers |
|---|---|
| Headlines (`headlines`) | Bucket of the biggest current stories (4–5★, last 24h) |
| Geopolitics (`geopolitics`) | Diplomacy, elections, sanctions, international relations |
| Military (`military`) | Armed forces, weapons, conflicts, defence policy |
| Finance & Markets (`finance`) | Markets, central banks, companies, trade, macro data |
| Technology (`tech`) | AI, software, hardware, platforms, startups |
| Cryptocurrency (`crypto`) | Coins, exchanges, crypto regulation |
| Sports (`sports`) | Matches, leagues, athletes, transfers |
| Entertainment (`entertainment`) | Film, TV, music, celebrities, gaming culture |
| Health (`health`) | Medicine, public health, disease, healthcare policy |
| Science & Environment (`science`) | Research, space, climate, energy transition |
| Society (`society`) | Crime, courts, education, demographics, human interest |
| Transport (`transport`) | Aviation, shipping, rail, roads, accidents |
| Lifestyle (`lifestyle`) | Food, travel, fashion, consumer trends |

Boundary cases exist and are normal at ~95–96% accuracy: games may
sit in tech or entertainment; AI investment in tech or finance. If a
keyword search in one category finds nothing, widen to a full-dataset
keyword search before concluding the radar has nothing.

## Star ratings — how importance is graded

Stars are computed from **countable signals**: how many outlets carry
the same story and the tier of those outlets (major international
outlets weigh more). Borderline items get an AI review pass in the
backend. Stars measure **how widely a story is being carried** — an
importance signal, not a guarantee of quality or truth.

| Stars | Meaning | Recommended use |
|---|---|---|
| 5★ | Major story carried by many big outlets | Real-time alerts; interrupt-worthy |
| 4★ | Significant story, several major outlets | Morning/evening briefings |
| 3★ | Notable within its category | Vertical/category following |
| 1–2★ | Long tail, single or minor outlets | Lookup and completeness only |

Suggested defaults: briefings at 4★+, alerts at 5★ only, category
following at 3★+. Tune with the user after a week of use.

## First use — run this onboarding

The first time a user uses News Radar (no follow profile saved yet),
**do not just query**. Ask these three questions, in the user's
language, as simple choices:

1. **Which categories?** Offer the 12 categories; "all" is fine.
   Optional keywords can narrow further (e.g. AI, tariffs, a country).
2. **How important before I report?** Suggest: 4★+ for briefings,
   5★ for alerts, 3★+ for a followed category.
3. **What rhythm?** Morning + evening briefings / 5★ real-time
   alerts / both / only when you ask.

Then save the answers as the follow profile (commands below) and,
if the user's agent platform supports scheduled tasks or proactive
messages, set up the chosen rhythm (see "Push and scheduling"
below). From then on, report **only items new since the last check**
— never re-report what the user has already seen.

Lines the user can copy to their agent (show these as examples):

- "Use News Radar to give me today's headlines."
- "Follow tech and finance on News Radar, 4 stars and up, brief me
  every morning."
- "Alert me whenever News Radar gets a new 5-star story."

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

## Presentation format

- Lead with a one-sentence conclusion (the biggest story right now),
  then list items. State data freshness ("radar data generated ~N
  minutes ago"; the script prints it on the first line).
- **Make the title a clickable link**: `[Title](source URL)`.
  Never paste bare URLs. The user clicks the title to read the full
  story at the source.
- **Title language follows the user**: Chinese users get a Chinese
  translated title (faithful to the original), English users keep
  the original English title, other languages likewise. Same for
  the one-line summary.
- Per item: stars, linked title, one-sentence summary, source
  outlets. Example:

  ★★★★★ [Title in the user's language](https://source-link)
  One-sentence summary. (BBC, Reuters)

## Free sources first — and the paywall fact

The same story usually has several sources. When choosing which
source URL goes behind the title, **prefer a free-to-read source**
(BBC, CNA, Al Jazeera, AP, official announcements, etc.) and avoid
hard paywalls (Bloomberg, WSJ, FT, NYT, The Economist, etc.) when a
free alternative exists. The dataset's per-item `sources` list (see
`--format json`) gives you the alternatives to pick from.

Be upfront with the user about the fact: **some source outlets
require a paid subscription** for copyright/commercial reasons.
News Radar only fetches and updates the latest information and
presents the items matching the user's needs — it does not provide
full text and does not bypass paywalls. If every source for a story
is paywalled, still link the title and mark it "(source paywalled)"
so the user doesn't click in vain.

## Push and scheduling — check your own capability first

Briefings and real-time alerts require the **user's own agent
platform** to support scheduled tasks and/or proactive messages.
Before promising any rhythm, confirm you actually have that
capability:

- **If you can schedule**: set up morning/evening briefings (new
  4–5★ since last check) and/or an hourly daytime check that only
  speaks when a new 5★ appears. Respect quiet hours the user sets
  (e.g. no alerts 21:30–08:00; overnight stories roll into the
  morning briefing). Deduplicate across briefings and alerts so no
  story is reported twice.
- **If you cannot schedule**: degrade gracefully — every time the
  user asks, run `--follow` and report only what's new since their
  last check. The follow profile supports this natively. Tell the
  user plainly that push isn't available on their platform rather
  than promising alerts that never arrive.

## Honesty rules

- Speak only from title and excerpt. Never invent details beyond
  them; for depth, link the source or search the web.
- Zero hits: say so plainly. Try English keywords or a wider
  category before falling back to web search. Never pad with
  low-star filler to look complete.
- If the dataset is unreachable or stale (generated over an hour
  ago), report the outage honestly. Never pass off web search
  results as radar output.
- Stars signal coverage/importance, not verified truth. If the user
  needs certainty on a story, send them to the source.

## Data source and terms

- Display page: https://news-radar-day.pages.dev/
- Dataset: https://news-radar-day.pages.dev/news.json
  (override with `NEWS_RADAR_URL`)
- Source & docs (GitHub): https://github.com/Macro-ML/news-radar-skill
- Capafy listing: https://capafy.ai/agent/news-radar/7517123359
- Updated every 15 minutes. Sources are mostly English-language
  international outlets.
- Headlines, excerpts and links belong to their original publishers;
  this skill only indexes and links to them.
- The script caches for 10 minutes — keep it that way. Do not poll
  the endpoint aggressively; the data changes every 15 minutes.
- Free tier, no SLA: the feed may pause or change without notice.
