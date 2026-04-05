#!/usr/bin/env python3
"""
Check recent job postings for a competitor — hiring signals reveal investment priorities.
Usage: python check_job_postings.py <company_name>
"""

import json
import os
import sys
import feedparser
from datetime import datetime, timezone
from urllib.parse import quote

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, '.tmp', 'competitor_data')

SIGNAL_CATEGORIES = {
    'Product / Tech': ['engineer', 'developer', 'vr', 'ar', 'unity', 'unreal', 'technical', 'product', '3d', 'software'],
    'Marketing / Content': ['marketing', 'content', 'seo', 'social media', 'demand gen', 'brand', 'copywriter', 'growth'],
    'Sales / Revenue': ['sales', 'account executive', 'account manager', 'revenue', 'business development', 'partnership'],
    'Customer Success': ['customer success', 'onboarding', 'implementation', 'support', 'training specialist'],
    'Operations / Finance': ['operations', 'finance', 'legal', 'hr', 'people', 'talent', 'recruiting'],
}


def categorize_job(title):
    title_lower = title.lower()
    for category, keywords in SIGNAL_CATEGORIES.items():
        if any(k in title_lower for k in keywords):
            return category
    return 'Other'


def fetch_job_postings(company_name, max_jobs=15):
    print(f"Checking job postings for: {company_name}")

    jobs = []
    query = quote(f'"{company_name}"')
    indeed_url = f"https://www.indeed.com/rss?q={query}&sort=date"

    try:
        feed = feedparser.parse(indeed_url)
        for entry in feed.entries[:max_jobs]:
            title = entry.get('title', '')
            jobs.append({
                'title': title,
                'company': entry.get('author', company_name),
                'link': entry.get('link', ''),
                'published': entry.get('published', ''),
                'location': entry.get('location', ''),
                'category': categorize_job(title),
            })
        print(f"  Found {len(jobs)} job postings")
    except Exception as e:
        print(f"  Indeed RSS error: {e}")

    # Summarize investment signals by category
    category_counts = {}
    for job in jobs:
        cat = job['category']
        category_counts[cat] = category_counts.get(cat, 0) + 1

    investment_signals = [
        f"{cat}: {count} opening{'s' if count > 1 else ''}"
        for cat, count in sorted(category_counts.items(), key=lambda x: -x[1])
    ]

    data = {
        'company': company_name,
        'total_openings': len(jobs),
        'investment_signals': investment_signals,
        'category_breakdown': category_counts,
        'jobs': jobs,
        'fetched_at': datetime.now(timezone.utc).isoformat(),
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    safe_name = company_name.lower().replace(' ', '_').replace('/', '_')
    output_file = os.path.join(DATA_DIR, f"{safe_name}_jobs.json")
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"  Saved → {output_file}")
    return data


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python check_job_postings.py <company_name>")
        sys.exit(1)
    fetch_job_postings(' '.join(sys.argv[1:]))
