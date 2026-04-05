# Workflow: Monthly Competitor Intelligence Report

## Objective
Produce a comprehensive, branded PDF report on the VR leadership training competitive landscape. Delivered to Google Drive and via email on the 1st of each month.

## Trigger
- Run on the 1st of each month, or manually on demand.

## Required Inputs
- `.tmp/competitors.json` — the tracked competitor list (auto-generated or updated by discover step)
- `credentials.json` + `token.json` — Google OAuth (must exist before running)

## Outputs
- `.tmp/reports/brave_vr_competitive_report_YYYY_MM.pdf` — branded PDF
- Google Drive upload to "Brave VR — Competitor Reports" folder
- Email to jdiveley@diveley.net with PDF attached and Drive link

---

## Step-by-Step Execution

### Step 1 — Refresh competitor list
Run discover_competitors.py to update the competitor list with any new entrants:
```
python tools/discover_competitors.py
```
Review `.tmp/competitors.json`. If any obvious duplicates or irrelevant entries are present, remove them manually. The list should cap at 10–12 core competitors.

### Step 2 — Collect data for each competitor
For every competitor in `.tmp/competitors.json`, run the following tools in sequence:

```
python tools/scrape_competitor_website.py <url> "<company_name>"
python tools/fetch_news.py "<company_name>"
python tools/check_social_media.py "<company_name>" <url>
python tools/check_job_postings.py "<company_name>"
```

All output files land in `.tmp/competitor_data/`.

**Rate limiting note:** Add a 2–3 second pause between competitors to avoid triggering bot detection. If a scrape returns an error or a login page, mark that competitor's website data as "blocked" and note it in the report.

### Step 3 — Agent synthesis (THIS IS YOUR STEP)
Read all files in `.tmp/competitor_data/`. For each competitor, synthesize:
- Their positioning in one sentence
- 2–3 genuine strengths
- 2–3 key messaging lines (actual headlines/taglines from their site)
- Recent news summary (1–2 articles max)
- Social media presence rating: strong / moderate / limited / none
- Hiring signal summary from job data
- Threat level for BRAVE VR: high / medium / low
- Any notable observations

Then write the full synthesis to `.tmp/synthesis.json` using this exact structure:

```json
{
  "report_date": "April 2025",
  "report_type": "monthly",
  "market_overview": "2-3 sentence overview of the current VR training market",
  "executive_summary": [
    "Key finding 1",
    "Key finding 2",
    "Key finding 3",
    "Key finding 4",
    "Key finding 5"
  ],
  "competitors": [
    {
      "name": "Company Name",
      "url": "https://...",
      "positioning": "One sentence describing how they position themselves",
      "strengths": ["strength 1", "strength 2", "strength 3"],
      "messaging_highlights": ["headline or tagline 1", "headline 2"],
      "recent_news": [
        {"title": "Article title", "source": "Source name", "published": "Date"}
      ],
      "social_presence": "strong",
      "hiring_signals": ["Tech investment: 3 openings", "Sales investment: 2 openings"],
      "threat_level": "medium",
      "notes": "Any additional observations worth flagging"
    }
  ],
  "market_trends": [
    "Trend 1 observed across multiple competitors",
    "Trend 2"
  ],
  "recommended_actions": [
    "Specific action BRAVE VR should take based on findings",
    "Another recommended action"
  ]
}
```

### Step 4 — Generate PDF
```
python tools/generate_pdf_report.py .tmp/synthesis.json
```
The PDF will be saved to `.tmp/reports/brave_vr_competitive_report_YYYY_MM.pdf`.

### Step 5 — Upload to Google Drive
```
python tools/upload_to_drive.py .tmp/reports/<filename>.pdf
```
Note the Drive link printed in the output — you need it for Step 6.

### Step 6 — Send email
```
python tools/send_email.py --mode monthly --pdf .tmp/reports/<filename>.pdf --drive-link <drive_link>
```

---

## Error Handling

| Error | Action |
|-------|--------|
| Scraper returns error or bot block | Log the error, mark data as unavailable, continue |
| News RSS returns 0 results | Try shorter company name query; if still empty, note "no recent news" |
| Google OAuth expired | Re-run `python tools/google_auth.py` to refresh token |
| PDF generation fails | Check `.tmp/synthesis.json` is valid JSON; re-run synthesis step |
| Drive upload fails | Check OAuth scopes include `drive.file`; re-authenticate if needed |

## Maintenance Notes
- After each run, note any scraping issues or blocked sites in this workflow for future reference.
- If a competitor's URL changes, update `.tmp/competitors.json` manually.
- The competitor list should be re-evaluated quarterly — remove companies that have shut down or pivoted out of the space.
