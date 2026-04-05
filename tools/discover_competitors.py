#!/usr/bin/env python3
"""
Discover VR training competitors using DuckDuckGo web search.
Saves results to .tmp/competitors.json for use by other tools.
"""

import json
import os
import re
from urllib.parse import urlparse
from ddgs import DDGS

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_FILE = os.path.join(BASE_DIR, '.tmp', 'competitors.json')

SEARCH_QUERIES = [
    "VR leadership training companies enterprise",
    "virtual reality corporate training programs",
    "immersive VR workforce training technology",
    "VR soft skills training enterprise platform",
    "virtual reality management training companies",
]

EXCLUDE_DOMAINS = {
    'brave-vr.com', 'youtube.com', 'linkedin.com', 'twitter.com', 'x.com',
    'facebook.com', 'instagram.com', 'reddit.com', 'wikipedia.org',
    'google.com', 'forbes.com', 'techcrunch.com', 'medium.com',
    'gartner.com', 'capterra.com', 'g2.com',
}


def get_domain(url):
    try:
        return urlparse(url).netloc.replace('www.', '')
    except Exception:
        return None


def discover_competitors():
    competitors = {}

    with DDGS() as ddgs:
        for query in SEARCH_QUERIES:
            print(f"Searching: {query}")
            try:
                results = ddgs.text(query, max_results=10)
                for r in results:
                    url = r.get('href', '')
                    domain = get_domain(url)
                    if not domain or domain in EXCLUDE_DOMAINS or domain in competitors:
                        continue
                    # Clean up company name from title
                    title = r.get('title', domain)
                    name = re.split(r' [-|–] | \| ', title)[0].strip()[:60]
                    competitors[domain] = {
                        'name': name,
                        'url': url,
                        'description': r.get('body', '')[:300],
                        'domain': domain,
                        'discovered_via': query,
                    }
            except Exception as e:
                print(f"  Search error for '{query}': {e}")

    competitor_list = list(competitors.values())[:15]

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(competitor_list, f, indent=2)

    print(f"\nFound {len(competitor_list)} competitors → {OUTPUT_FILE}")
    for c in competitor_list:
        print(f"  - {c['name']} ({c['domain']})")

    return competitor_list


if __name__ == '__main__':
    discover_competitors()
