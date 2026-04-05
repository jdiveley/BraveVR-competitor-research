#!/usr/bin/env python3
"""
Fetch recent news articles for a competitor via Google News RSS.
Usage: python fetch_news.py <company_name>
"""

import json
import os
import sys
import feedparser
from datetime import datetime, timezone
from urllib.parse import quote

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, '.tmp', 'competitor_data')


def fetch_news(company_name, max_articles=10):
    print(f"Fetching news for: {company_name}")

    articles = []
    query = quote(f'"{company_name}"')
    rss_url = (
        f"https://news.google.com/rss/search"
        f"?q={query}&hl=en-US&gl=US&ceid=US:en"
    )

    try:
        feed = feedparser.parse(rss_url)
        for entry in feed.entries[:max_articles]:
            source = ''
            if hasattr(entry, 'source') and isinstance(entry.source, dict):
                source = entry.source.get('title', '')
            articles.append({
                'title': entry.get('title', ''),
                'link': entry.get('link', ''),
                'published': entry.get('published', ''),
                'summary': entry.get('summary', '')[:300],
                'source': source,
            })
        print(f"  Found {len(articles)} articles")
    except Exception as e:
        print(f"  Error fetching news: {e}")

    data = {
        'company': company_name,
        'articles': articles,
        'fetched_at': datetime.now(timezone.utc).isoformat(),
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    safe_name = company_name.lower().replace(' ', '_').replace('/', '_')
    output_file = os.path.join(DATA_DIR, f"{safe_name}_news.json")
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"  Saved → {output_file}")
    return data


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python fetch_news.py <company_name>")
        sys.exit(1)
    fetch_news(' '.join(sys.argv[1:]))
