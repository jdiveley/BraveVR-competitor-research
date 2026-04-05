#!/usr/bin/env python3
"""
Check public social media presence for a competitor.
Finds social links from the company website and scrapes public data.
Usage: python check_social_media.py <company_name> <website_url>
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


def find_social_links(website_url):
    social = {'linkedin': None, 'youtube': None, 'twitter': None, 'instagram': None}
    try:
        r = requests.get(website_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, 'lxml')
        for a in soup.find_all('a', href=True):
            href = a['href']
            if 'linkedin.com/company' in href and not social['linkedin']:
                social['linkedin'] = href
            elif 'youtube.com' in href and not social['youtube']:
                social['youtube'] = href
            elif ('twitter.com/' in href or 'x.com/' in href) and not social['twitter']:
                if not any(skip in href for skip in ['share', 'intent', 'twitter.com/home']):
                    social['twitter'] = href
            elif 'instagram.com/' in href and not social['instagram']:
                social['instagram'] = href
    except Exception as e:
        print(f"  Could not scan website for social links: {e}")
    return social


def check_linkedin(linkedin_url):
    data = {'url': linkedin_url, 'followers': None, 'employees': None}
    try:
        r = requests.get(linkedin_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, 'lxml')
        follower_match = soup.find(string=re.compile(r'[\d,]+ followers', re.I))
        if follower_match:
            data['followers'] = follower_match.strip()
        employee_match = soup.find(string=re.compile(r'\d+[-–]\d+ employees|\d+ employees', re.I))
        if employee_match:
            data['employees'] = employee_match.strip()
    except Exception as e:
        data['note'] = f"LinkedIn blocks most scraping — manual check recommended. ({e})"
    return data


def check_youtube(youtube_url):
    data = {'url': youtube_url, 'recent_videos': [], 'subscriber_count': None}
    try:
        r = requests.get(youtube_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, 'lxml')
        meta = soup.find('meta', attrs={'itemprop': 'subscriberCount'})
        if meta:
            data['subscriber_count'] = meta.get('content', '')
        # Video titles from page text
        video_titles = []
        for span in soup.find_all('span', id='video-title')[:5]:
            title = span.text.strip()
            if title:
                video_titles.append(title)
        data['recent_videos'] = video_titles
    except Exception as e:
        data['note'] = f"Error fetching YouTube data: {e}"
    return data


def check_social_media(company_name, website_url):
    print(f"Checking social media for: {company_name}")

    social_links = find_social_links(website_url)
    found = [k for k, v in social_links.items() if v]
    print(f"  Social profiles found: {found if found else 'none detected'}")

    data = {
        'company': company_name,
        'website': website_url,
        'social_links': social_links,
        'linkedin_data': {},
        'youtube_data': {},
        'fetched_at': datetime.now(timezone.utc).isoformat(),
    }

    if social_links['linkedin']:
        data['linkedin_data'] = check_linkedin(social_links['linkedin'])
    if social_links['youtube']:
        data['youtube_data'] = check_youtube(social_links['youtube'])

    os.makedirs(DATA_DIR, exist_ok=True)
    domain = urlparse(website_url).netloc.replace('www.', '').replace('.', '_')
    output_file = os.path.join(DATA_DIR, f"{domain}_social.json")
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"  Saved → {output_file}")
    return data


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python check_social_media.py <company_name> <website_url>")
        sys.exit(1)
    check_social_media(sys.argv[1], sys.argv[2])
