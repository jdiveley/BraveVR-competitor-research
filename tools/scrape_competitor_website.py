#!/usr/bin/env python3
"""
Scrape a competitor website for messaging, positioning, and product info.
Usage: python scrape_competitor_website.py <url> <company_name>
"""

import json
import os
import sys
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, '.tmp', 'competitor_data')

HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/122.0.0.0 Safari/537.36'
    ),
    'Accept-Language': 'en-US,en;q=0.9',
}


def scrape_website(url, company_name):
    print(f"Scraping {company_name} ({url})...")

    data = {
        'company': company_name,
        'url': url,
        'status': 'success',
        'scraped_at': datetime.now(timezone.utc).isoformat(),
        'title': '',
        'tagline': '',
        'meta_description': '',
        'headings': [],
        'cta_text': [],
        'pricing_mentions': [],
        'has_pricing_page': False,
        'nav_items': [],
        'key_messages': [],
    }

    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'lxml')

        # Title
        title_tag = soup.find('title')
        data['title'] = title_tag.text.strip() if title_tag else ''

        # Meta description
        meta = soup.find('meta', attrs={'name': 'description'})
        if meta:
            data['meta_description'] = meta.get('content', '')

        # Nav items (reveals how they organize their offer)
        nav = soup.find('nav')
        if nav:
            nav_links = [a.text.strip() for a in nav.find_all('a') if a.text.strip()]
            data['nav_items'] = list(dict.fromkeys(nav_links))[:12]

        # Remove nav/footer/script/style before extracting body content
        for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
            tag.decompose()

        # H1 — primary tagline
        h1 = soup.find('h1')
        if h1:
            data['tagline'] = h1.text.strip()

        # All headings (reveals messaging structure)
        headings = []
        for h in soup.find_all(['h1', 'h2', 'h3'])[:25]:
            text = h.text.strip()
            if text and len(text) > 5:
                headings.append(text)
        data['headings'] = list(dict.fromkeys(headings))

        # CTA button text
        ctas = []
        for el in soup.find_all(['button', 'a'], class_=re.compile(r'btn|cta|button', re.I)):
            text = el.text.strip()
            if text and 3 < len(text) < 60:
                ctas.append(text)
        data['cta_text'] = list(dict.fromkeys(ctas))[:10]

        # Pricing mentions
        price_re = re.compile(
            r'\$[\d,]+|per month|per year|annual plan|enterprise pricing|free trial|request a demo',
            re.I
        )
        pricing = []
        for el in soup.find_all(string=price_re):
            text = el.strip()
            if 5 < len(text) < 200:
                pricing.append(text)
        data['pricing_mentions'] = pricing[:5]

        # Pricing page link
        pricing_link = soup.find('a', href=re.compile(r'pric', re.I))
        if pricing_link:
            data['has_pricing_page'] = True

        # Key paragraph text (value prop statements)
        key_messages = []
        for p in soup.find_all('p'):
            text = p.text.strip()
            if 40 < len(text) < 300:
                key_messages.append(text)
        data['key_messages'] = key_messages[:8]

    except Exception as e:
        data['status'] = 'error'
        data['error'] = str(e)
        print(f"  Error scraping {url}: {e}")

    os.makedirs(DATA_DIR, exist_ok=True)
    domain = urlparse(url).netloc.replace('www.', '').replace('.', '_')
    output_file = os.path.join(DATA_DIR, f"{domain}_website.json")
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"  Saved → {output_file}")
    return data


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python scrape_competitor_website.py <url> <company_name>")
        sys.exit(1)
    scrape_website(sys.argv[1], ' '.join(sys.argv[2:]))
