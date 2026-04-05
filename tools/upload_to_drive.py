#!/usr/bin/env python3
"""
Upload a file to Google Drive, into the configured folder.
Creates the folder if it doesn't exist.
Usage: python upload_to_drive.py <file_path>
"""

import os
import sys
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, '.env'))

TOKEN_FILE = os.path.join(BASE_DIR, 'token.json')
SCOPES = [
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/drive.file',
]

FOLDER_NAME = os.getenv('GOOGLE_DRIVE_FOLDER', 'Brave VR — Competitor Reports')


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


def get_or_create_folder(service, folder_name):
    """Find the target folder in Drive, or create it."""
    query = (
        f"name='{folder_name}' "
        "and mimeType='application/vnd.google-apps.folder' "
        "and trashed=false"
    )
    results = service.files().list(q=query, fields='files(id, name)').execute()
    files = results.get('files', [])
    if files:
        folder_id = files[0]['id']
        print(f"Found existing Drive folder: {folder_name} ({folder_id})")
        return folder_id

    folder_meta = {
        'name': folder_name,
        'mimeType': 'application/vnd.google-apps.folder',
    }
    folder = service.files().create(body=folder_meta, fields='id').execute()
    folder_id = folder['id']
    print(f"Created Drive folder: {folder_name} ({folder_id})")
    return folder_id


def upload_file(file_path):
    if not os.path.exists(file_path):
        print(f"ERROR: File not found: {file_path}")
        sys.exit(1)

    creds = get_credentials()
    service = build('drive', 'v3', credentials=creds)

    folder_id = get_or_create_folder(service, FOLDER_NAME)

    file_name = os.path.basename(file_path)
    file_meta = {'name': file_name, 'parents': [folder_id]}
    media = MediaFileUpload(file_path, mimetype='application/pdf', resumable=True)

    print(f"Uploading {file_name} to Drive folder '{FOLDER_NAME}'...")
    uploaded = service.files().create(
        body=file_meta,
        media_body=media,
        fields='id, webViewLink',
    ).execute()

    file_id = uploaded['id']
    link = uploaded.get('webViewLink', f'https://drive.google.com/file/d/{file_id}/view')
    print(f"Upload complete → {link}")
    return link


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python upload_to_drive.py <file_path>")
        sys.exit(1)
    upload_file(sys.argv[1])
