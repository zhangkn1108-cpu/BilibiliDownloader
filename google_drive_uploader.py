"""
Google Drive uploader module for Bilibili downloader
Handles authentication and file uploads to Google Drive
"""

import os
import pickle
from pathlib import Path
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GoogleDriveUploader:
    def __init__(self):
        self.service = None
        self.scopes = ['https://www.googleapis.com/auth/drive.file']
        self.credentials_file = Path(__file__).parent / 'credentials.json'
        self.token_file = Path(__file__).parent / 'token.pickle'

    def authenticate(self):
        """Authenticate with Google Drive API"""
        creds = None

        # Load existing credentials from token file
        if self.token_file.exists():
            with open(self.token_file, 'rb') as token:
                creds = pickle.load(token)

        # If there are no valid credentials available, let the user log in
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    logger.warning(f"Failed to refresh token: {e}")
                    creds = None

            if not creds:
                if not self.credentials_file.exists():
                    raise FileNotFoundError(
                        f"Google API credentials file not found: {self.credentials_file}\n"
                        "Please follow these steps:\n"
                        "1. Go to Google Cloud Console (https://console.cloud.google.com/)\n"
                        "2. Create a new project or select existing one\n"
                        "3. Enable Google Drive API\n"
                        "4. Create credentials (OAuth 2.0 Client ID)\n"
                        "5. Download the credentials.json file\n"
                        "6. Place it in the same directory as this script"
                    )

                # Run OAuth flow for first-time setup
                flow = Flow.from_client_secrets_file(
                    self.credentials_file, self.scopes)
                flow.redirect_uri = 'http://localhost:5001/api/google-drive-callback'

                auth_url, state = flow.authorization_url(prompt='consent')

                return {
                    'auth_required': True,
                    'auth_url': auth_url,
                    'flow_state': state
                }

            # Save the credentials for the next run
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)

        # Build the service
        self.service = build('drive', 'v3', credentials=creds)
        return {'auth_required': False, 'service': self.service}

    def complete_oauth(self, authorization_code):
        """Complete OAuth flow with authorization code"""
        flow = Flow.from_client_secrets_file(
            self.credentials_file, self.scopes)
        flow.redirect_uri = 'http://localhost:5001/api/google-drive-callback'

        # Exchange authorization code for access token
        flow.fetch_token(code=authorization_code)
        creds = flow.credentials

        # Save credentials
        with open(self.token_file, 'wb') as token:
            pickle.dump(creds, token)

        # Build service
        self.service = build('drive', 'v3', credentials=creds)
        return True

    def upload_file(self, file_path, folder_id=None):
        """
        Upload a file to Google Drive

        Args:
            file_path (str): Path to the file to upload
            folder_id (str, optional): Google Drive folder ID to upload to

        Returns:
            dict: Upload result with file info or error
        """
        if not self.service:
            auth_result = self.authenticate()
            if auth_result.get('auth_required'):
                return {
                    'success': False,
                    'error': 'Authentication required',
                    'auth_url': auth_result.get('auth_url')
                }

        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return {'success': False, 'error': f'File not found: {file_path}'}

            # File metadata
            file_metadata = {
                'name': file_path.name,
                'parents': [folder_id] if folder_id else []
            }

            # Determine MIME type based on file extension
            mime_types = {
                # Video formats
                '.mp4': 'video/mp4',
                '.avi': 'video/x-msvideo',
                '.mov': 'video/quicktime',
                '.mkv': 'video/x-matroska',
                '.flv': 'video/x-flv',
                '.webm': 'video/webm',
                # Audio formats
                '.mp3': 'audio/mpeg',
                '.wav': 'audio/wav',
                '.aac': 'audio/aac',
                '.m4a': 'audio/mp4',
                '.ogg': 'audio/ogg',
                '.flac': 'audio/flac',
                '.wma': 'audio/x-ms-wma'
            }

            mime_type = mime_types.get(file_path.suffix.lower(), 'application/octet-stream')

            # Create media upload object
            media = MediaFileUpload(
                str(file_path),
                mimetype=mime_type,
                resumable=True
            )

            # Upload file
            logger.info(f"Starting upload of {file_path.name} to Google Drive...")

            request = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id,name,size,webViewLink'
            )

            # Execute upload with progress tracking
            response = None
            while response is None:
                try:
                    status, response = request.next_chunk()
                    if status:
                        progress = int(status.progress() * 100)
                        logger.info(f"Upload progress: {progress}%")
                except Exception as e:
                    logger.error(f"Upload failed: {e}")
                    return {'success': False, 'error': str(e)}

            logger.info(f"Upload completed successfully: {response.get('name')}")

            return {
                'success': True,
                'file_id': response.get('id'),
                'file_name': response.get('name'),
                'file_size': response.get('size'),
                'web_view_link': response.get('webViewLink'),
                'message': f'File uploaded successfully to Google Drive'
            }

        except Exception as e:
            logger.error(f"Upload error: {e}")
            return {'success': False, 'error': str(e)}

    def create_folder(self, folder_name, parent_folder_id=None):
        """Create a folder in Google Drive"""
        if not self.service:
            auth_result = self.authenticate()
            if auth_result.get('auth_required'):
                return auth_result

        try:
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [parent_folder_id] if parent_folder_id else []
            }

            folder = self.service.files().create(
                body=file_metadata,
                fields='id,name'
            ).execute()

            return {
                'success': True,
                'folder_id': folder.get('id'),
                'folder_name': folder.get('name')
            }

        except Exception as e:
            return {'success': False, 'error': str(e)}

    def list_files(self, folder_id=None, max_results=10):
        """List files in Google Drive"""
        if not self.service:
            auth_result = self.authenticate()
            if auth_result.get('auth_required'):
                return auth_result

        try:
            query = f"'{folder_id}' in parents" if folder_id else "trashed=false"

            results = self.service.files().list(
                q=query,
                pageSize=max_results,
                fields="files(id, name, size, createdTime, mimeType)"
            ).execute()

            items = results.get('files', [])

            return {
                'success': True,
                'files': items
            }

        except Exception as e:
            return {'success': False, 'error': str(e)}