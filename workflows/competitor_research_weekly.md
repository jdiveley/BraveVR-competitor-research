# Workflow: Weekly Competitive Digest

## Objective
A fast, lightweight Monday morning check-in on what competitors are doing. No PDF — just a clean HTML email highlighting what changed since last week.

## Trigger
- Every Monday morning (or manually any time you want a quick pulse check).

## Required Inputs
- `.tmp/competitors.json` — existing competitor list (no re-discovery needed weekly)
- `token.json` — Google OAuth for Gmail

## Outputs
- `.tmp/weekly_digest.json` — structured digest data
- HTML email to jdiveley@diveley.net, tami@brave-vr.com

---

## Step-by-Step Execution

### Step 1 — Scrape competitor homepages
For each competitor in `.tmp/competitors.json`, do a lightweight homepage scrape:
```
python tools/scrape_competitor_website.py <url> "<company_name>"
```
Focus only on the homepage — no deep-crawling for the weekly run.

### Step 2 — Fetch recent news
```
python tools/fetch_news.py "<company_name>"
```
Run for each competitor. Only surface articles from the past 7 days.

### Step 3 — Agent synthesis (THIS IS YOUR STEP)
Read the scraped data from `.tmp/competitor_data/` and compare against any prior data if available. Identify:
- Any messaging changes (new taglines, new CTAs, new products mentioned)
- Any notable news from the past 7 days
- Anything that seems like a strategic shift

Keep it brief — this is a digest, not a deep analysis.

Write the digest to `.tmp/weekly_digest.json` using this structure:

```json
{
  "week_of": "March 31, 2025",
  "week_highlights": [
    "Top-level observation 1 (e.g. 'Mursion launched a new enterprise pricing tier')",
    "Top-level observation 2",
    "Top-level observation 3"
  ],
  "competitors": [
    {
      "name": "Company Name",
      "url": "https://...",
      "changes": [
        "Changed homepage headline from X to Y",
        "Added 'Enterprise' to their nav"
      ],
      "recent_news": [
        {"title": "Article title", "source": "Source", "published": "Date"}
      ]
    }
  ]
}
```

If nothing notable changed for a competitor, include them with an empty `changes` array — this is still useful signal (stability = less threat this week).

### Step 4 — Send email
```
python tools/send_email.py --mode weekly --digest-json .tmp/weekly_digest.json
```

---

## Error Handling

| Error | Action |
|-------|--------|
| Scraper blocked | Note in digest as "website check unavailable this week" and move on |
| No news articles | Include competitor with empty news — don't skip them |
| Gmail auth expired | Re-run `python tools/google_auth.py` to refresh |

## Scope Discipline
The weekly digest is intentionally shallow. Do not run job posting checks or social media checks on the weekly cadence — those are monthly only. Keep the weekly run fast (under 15 minutes total).
