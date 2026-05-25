#!/usr/bin/env python3
"""
Send competitive intelligence emails via Gmail API.
Supports two modes:
  --mode weekly  : Plain HTML digest email (no PDF)
  --mode monthly : Email with PDF report attached

Usage:
  python send_email.py --mode weekly --digest-json <path>
  python send_email.py --mode monthly --pdf <path> --drive-link <url>
"""

import os
import sys
import json
import base64
import argparse
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, '.env'))

TOKEN_FILE = os.path.join(BASE_DIR, 'token.json')
SCOPES = [
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/drive.file',
]

RECIPIENT = os.getenv('GMAIL_RECIPIENT', 'jdiveley@diveley.net, tami@brave-vr.com')
SENDER    = os.getenv('GMAIL_SENDER', 'jdiveley@diveley.net')

# Brand colors for HTML email
NAVY   = '#070c14'
BLUE   = '#1f78ff'
ORANGE = '#f06444'


def get_credentials():
    if not os.path.exists(TOKEN_FILE):
        print("ERROR: token.json not found. Run tools/google_auth.py first.")
        sys.exit(1)
    creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(TOKEN_FILE, 'w') as f:
            f.write(creds.to_json())
    return creds


def build_weekly_html(digest_data):
    date_str = datetime.now().strftime('%B %d, %Y')
    competitors = digest_data.get('competitors', [])

    rows = ''
    for comp in competitors:
        changes = comp.get('changes', [])
        news    = comp.get('recent_news', [])
        change_items = ''.join(f'<li>{c}</li>' for c in changes) or '<li>No notable changes</li>'
        news_items   = ''.join(f'<li>{n["title"]}</li>' for n in news[:2]) or '<li>No recent news</li>'
        rows += f"""
        <tr>
          <td style="padding:16px; border-bottom:1px solid #eee; vertical-align:top;">
            <div style="font-weight:bold; font-size:14px; color:{NAVY}; margin-bottom:6px;">
              {comp.get('name', '')}
            </div>
            <div style="font-size:11px; color:#828e9d; margin-bottom:8px;">
              <a href="{comp.get('url', '')}" style="color:{BLUE};">{comp.get('url', '')}</a>
            </div>
            <div style="font-size:12px; color:#3d4045;">
              <b>What changed:</b>
              <ul style="margin:4px 0 8px 0; padding-left:18px;">{change_items}</ul>
              <b>In the news:</b>
              <ul style="margin:4px 0 0 0; padding-left:18px;">{news_items}</ul>
            </div>
          </td>
        </tr>
        """

    highlights = digest_data.get('week_highlights', [])
    hl_items = ''.join(f'<li style="margin-bottom:6px;">{h}</li>' for h in highlights)

    return f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0; padding:0; background:#f2f9fe; font-family:Helvetica,Arial,sans-serif;">
      <table width="100%" cellpadding="0" cellspacing="0" style="background:#f2f9fe; padding:24px 0;">
        <tr><td>
          <table width="620" cellpadding="0" cellspacing="0" align="center"
                 style="background:#ffffff; border-radius:8px; overflow:hidden; box-shadow:0 2px 8px rgba(0,0,0,.08);">

            <!-- Header -->
            <tr>
              <td style="background:{NAVY}; padding:28px 32px; border-left:6px solid {BLUE};">
                <div style="font-size:11px; font-weight:bold; color:{ORANGE}; letter-spacing:2px; margin-bottom:6px;">
                  BRAVE VR
                </div>
                <div style="font-size:22px; font-weight:bold; color:#ffffff; margin-bottom:4px;">
                  Weekly Competitive Digest
                </div>
                <div style="font-size:13px; color:#c8d3e3;">{date_str}</div>
              </td>
            </tr>

            <!-- Highlights -->
            {"" if not highlights else f'''
            <tr>
              <td style="padding:20px 32px 0;">
                <div style="font-size:13px; font-weight:bold; color:{NAVY}; margin-bottom:8px;">
                  This Week's Highlights
                </div>
                <ul style="margin:0; padding-left:18px; color:#3d4045; font-size:13px; line-height:1.6;">
                  {hl_items}
                </ul>
              </td>
            </tr>'''}

            <!-- Competitor Updates -->
            <tr>
              <td style="padding:20px 32px 8px;">
                <div style="font-size:13px; font-weight:bold; color:{NAVY}; margin-bottom:8px;">
                  Competitor Updates
                </div>
              </td>
            </tr>
            <tr>
              <td style="padding:0 32px;">
                <table width="100%" cellpadding="0" cellspacing="0"
                       style="border:1px solid #eee; border-radius:6px; overflow:hidden;">
                  {rows}
                </table>
              </td>
            </tr>

            <!-- Footer -->
            <tr>
              <td style="padding:20px 32px; background:#f8f9fe; text-align:center;
                         font-size:11px; color:#90a2af; border-top:1px solid #eee;">
                BRAVE VR Competitive Intelligence &nbsp;·&nbsp; Weekly Digest
                <br>Monthly deep-dive PDF delivered on the 1st of each month.
              </td>
            </tr>

          </table>
        </td></tr>
      </table>
    </body>
    </html>
    """


def build_monthly_html(drive_link, report_date):
    return f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0; padding:0; background:#f2f9fe; font-family:Helvetica,Arial,sans-serif;">
      <table width="100%" cellpadding="0" cellspacing="0" style="background:#f2f9fe; padding:24px 0;">
        <tr><td>
          <table width="620" cellpadding="0" cellspacing="0" align="center"
                 style="background:#ffffff; border-radius:8px; overflow:hidden; box-shadow:0 2px 8px rgba(0,0,0,.08);">

            <tr>
              <td style="background:{NAVY}; padding:28px 32px; border-left:6px solid {ORANGE};">
                <div style="font-size:11px; font-weight:bold; color:{ORANGE}; letter-spacing:2px; margin-bottom:6px;">
                  BRAVE VR
                </div>
                <div style="font-size:22px; font-weight:bold; color:#ffffff; margin-bottom:4px;">
                  Monthly Competitive Intelligence Report
                </div>
                <div style="font-size:13px; color:#c8d3e3;">{report_date}</div>
              </td>
            </tr>

            <tr>
              <td style="padding:28px 32px;">
                <p style="font-size:14px; color:#3d4045; line-height:1.6; margin:0 0 20px;">
                  Your monthly competitive intelligence report is ready. It covers competitor
                  positioning, messaging changes, recent news, social media activity, and hiring
                  signals — everything you need to stay ahead in the VR training market.
                </p>
                <table cellpadding="0" cellspacing="0">
                  <tr>
                    <td style="background:{BLUE}; border-radius:6px; padding:12px 24px;">
                      <a href="{drive_link}" style="color:#ffffff; font-weight:bold;
                         font-size:14px; text-decoration:none;">
                        View Report in Google Drive →
                      </a>
                    </td>
                  </tr>
                </table>
                <p style="font-size:12px; color:#90a2af; margin-top:16px;">
                  The PDF report is also attached to this email.
                </p>
              </td>
            </tr>

            <tr>
              <td style="padding:16px 32px; background:#f8f9fe; text-align:center;
                         font-size:11px; color:#90a2af; border-top:1px solid #eee;">
                BRAVE VR Competitive Intelligence &nbsp;·&nbsp; Monthly Report
              </td>
            </tr>

          </table>
        </td></tr>
      </table>
    </body>
    </html>
    """


def send_message(service, message):
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
    service.users().messages().send(userId='me', body={'raw': raw}).execute()
    print(f"Email sent to {RECIPIENT}")


def send_weekly(digest_json_path):
    with open(digest_json_path, 'r') as f:
        digest_data = json.load(f)

    html = build_weekly_html(digest_data)
    date_str = datetime.now().strftime('%B %d, %Y')

    msg = MIMEMultipart('alternative')
    msg['Subject'] = f'BRAVE VR — Weekly Competitive Digest ({date_str})'
    msg['From']    = SENDER
    msg['To']      = RECIPIENT
    msg.attach(MIMEText(html, 'html'))

    creds   = get_credentials()
    service = build('gmail', 'v1', credentials=creds)
    send_message(service, msg)


def send_monthly(pdf_path, drive_link):
    report_date = datetime.now().strftime('%B %Y')
    html = build_monthly_html(drive_link, report_date)

    msg = MIMEMultipart('mixed')
    msg['Subject'] = f'BRAVE VR — Competitive Intelligence Report ({report_date})'
    msg['From']    = SENDER
    msg['To']      = RECIPIENT

    alt = MIMEMultipart('alternative')
    alt.attach(MIMEText(html, 'html'))
    msg.attach(alt)

    # Attach PDF
    if pdf_path and os.path.exists(pdf_path):
        with open(pdf_path, 'rb') as f:
            part = MIMEBase('application', 'pdf')
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename="{os.path.basename(pdf_path)}"'
        )
        msg.attach(part)

    creds   = get_credentials()
    service = build('gmail', 'v1', credentials=creds)
    send_message(service, msg)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['weekly', 'monthly'], required=True)
    parser.add_argument('--digest-json', help='Path to weekly digest JSON')
    parser.add_argument('--pdf', help='Path to monthly PDF report')
    parser.add_argument('--drive-link', help='Google Drive view link for monthly report', default='')
    args = parser.parse_args()

    if args.mode == 'weekly':
        if not args.digest_json:
            print("ERROR: --digest-json required for weekly mode")
            sys.exit(1)
        send_weekly(args.digest_json)
    else:
        if not args.pdf:
            print("ERROR: --pdf required for monthly mode")
            sys.exit(1)
        send_monthly(args.pdf, args.drive_link)
