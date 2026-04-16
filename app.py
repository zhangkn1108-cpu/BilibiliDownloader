from flask import Flask, render_template, request, jsonify, send_file
import yt_dlp
import os
from pathlib import Path
import json
import re
import glob
from dotenv import load_dotenv
import uuid
import threading
import time
import shutil

# --- Global Variables for Task Management ---
transcription_tasks = {}
TRANSCRIPTION_RESULTS_DIR = Path(__file__).parent / 'transcription_results'
TRANSCRIPTION_RESULTS_DIR.mkdir(exist_ok=True)

# Load environment variables from .env file

# Load environment variables from .env file
load_dotenv()
from google_drive_uploader import GoogleDriveUploader
from audio_extractor import AudioExtractor
from complete_pipeline import BilibiliCompletePipeline

app = Flask(__name__)
DOWNLOAD_FOLDER = Path(__file__).parent / 'downloads'
DOWNLOAD_FOLDER.mkdir(exist_ok=True)

# Initialize Google Drive uploader and audio extractor
drive_uploader = GoogleDriveUploader()
audio_extractor = AudioExtractor()

# Initialize complete pipeline (will need API key from environment or config)
# You need to set OPENROUTER_API_KEY environment variable
openrouter_api_key = os.getenv('OPENROUTER_API_KEY', '')
if openrouter_api_key:
    pipeline = BilibiliCompletePipeline(openrouter_api_key, use_local_whisper=False)  # Ensure OpenRouter is used
else:
    # Fallback if without API key, local Whisper will be used by default
    pipeline = BilibiliCompletePipeline(use_local_whisper=True)


def sanitize_filename(title):
    """Sanitize video title to be a valid filename"""
    # Remove invalid characters for filenames
    # Windows invalid chars: < > : " | ? * \ /
    # Also remove control characters and trim whitespace
    sanitized = re.sub(r'[<>:"|?*\\/]', '_', title)
    # Remove control characters (ASCII 0-31)
    sanitized = re.sub(r'[\x00-\x1f]', '', sanitized)
    # Replace multiple spaces/underscores with single underscore
    sanitized = re.sub(r'[_\s]+', '_', sanitized)
    # Remove leading/trailing underscores and dots
    sanitized = sanitized.strip('_. ')
    # Limit length to 200 characters to avoid filesystem limits
    if len(sanitized) > 200:
        sanitized = sanitized[:200].rstrip('_. ')
    # Fallback if empty after sanitization
    if not sanitized:
        sanitized = 'video'
    return sanitized

def get_ydl_opts_with_cookies():
    """Get yt-dlp options with cookie support for better quality"""
    opts = {
        'quiet': True,
        'no_warnings': True,
    }

    # Try to use browser cookies if available
    try:
        # You can uncomment one of these lines if you want to use browser cookies:
        # opts['cookiesfrombrowser'] = ('firefox',)  # For Firefox
        # opts['cookiesfrombrowser'] = ('chrome',)   # For Chrome
        # opts['cookiesfrombrowser'] = ('edge',)     # For Edge
        pass
    except:
        pass

    return opts

def get_video_info(url):
    ydl_opts = get_ydl_opts_with_cookies()
    ydl_opts.update({
        'extract_flat': False,  # Changed to False to get detailed format info
    })
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            return ydl.extract_info(url, download=False)
        except Exception as e:
            return {'error': str(e)}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/complete')
def complete_pipeline_page():
    """Complete pipeline page for video to document processing"""
    return render_template('complete_pipeline.html')

@app.route('/audio-to-text')
def audio_to_text_page():
    """Audio to text transcription page"""
    return render_template('audio_to_text.html')

@app.route('/api/video-info', methods=['POST'])
def video_info():
    data = request.get_json()
    urls = data.get('urls', [])
    if isinstance(urls, str):
        urls = [urls]

    results = []
    for url in urls:
        info = get_video_info(url)
        if 'error' not in info:
            # Get all available formats, not just mp4
            available_formats = info.get('formats', [])

            # Filter and sort formats by quality
            format_list = []
            for f in available_formats:
                if f.get('vcodec') != 'none':  # Only video formats
                    format_list.append({
                        'format_id': f.get('format_id', 'unknown'),
                        'ext': f.get('ext', 'unknown'),
                        'height': f.get('height', 'unknown'),
                        'width': f.get('width', 'unknown'),
                        'format_note': f.get('format_note', ''),
                        'filesize': f.get('filesize', 'unknown')
                    })

            # If no formats available, add a message
            if not format_list:
                format_list.append({
                    'format_id': 'worst',
                    'ext': 'mp4',
                    'height': 'Auto',
                    'width': 'Auto',
                    'format_note': 'Best available (may require login for HD)',
                    'filesize': 'unknown'
                })

            results.append({
                'title': info.get('title', 'Unknown'),
                'formats': format_list,
                'url': url
            })
        else:
            results.append({'error': info['error'], 'url': url})

    return jsonify(results)

@app.route('/api/download', methods=['POST'])
def download_video():
    data = request.get_json()
    url = data.get('url')
    format_id = data.get('format_id', 'worst')  # Use 'worst' as fallback
    upload_to_drive = data.get('upload_to_drive', False)  # Google Drive upload option
    extract_audio = data.get('extract_audio', False)  # Audio extraction option
    audio_format = data.get('audio_format', 'm4a')  # Audio format (m4a, mp3, wav, aac, etc.)
    audio_quality = data.get('audio_quality', '192')  # Audio quality

    if not url:
        return jsonify({'error': 'URL is required'}), 400

    # Get video info to extract the original title
    try:
        video_info = get_video_info(url)
        if 'error' in video_info:
            return jsonify({'error': f'Failed to get video info: {video_info["error"]}'}), 400

        # Use the original video title for filename
        original_title = video_info.get('title', 'Unknown_Video')
        sanitized_filename = sanitize_filename(original_title)
        download_path = DOWNLOAD_FOLDER / f'{sanitized_filename}.%(ext)s'
    except Exception as e:
        # Fallback to video ID if title extraction fails
        video_id = url.split('/')[-1].split('?')[0]
        download_path = DOWNLOAD_FOLDER / f'{video_id}.%(ext)s'

    ydl_opts = get_ydl_opts_with_cookies()
    ydl_opts.update({
        'format': format_id if format_id != 'Auto' else 'worst',  # Fallback to worst quality
        'outtmpl': str(download_path),
        'progress_hooks': [],
        'ignoreerrors': False,
    })

    try:
        # Download the video
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        # Find the downloaded file
        base_path = str(download_path).replace('.%(ext)s', '')
        downloaded_files = glob.glob(f"{base_path}.*")

        if not downloaded_files:
            return jsonify({'error': 'Download completed but file not found'}), 500

        downloaded_file = downloaded_files[0]  # Get the first match
        message = 'Download completed successfully!'
        files_to_upload = []

        # Extract audio if requested
        if extract_audio:
            try:
                audio_result = audio_extractor.extract_audio_from_video(
                    downloaded_file,
                    output_format=audio_format,
                    quality=audio_quality
                )

                if audio_result.get('success'):
                    audio_file = audio_result.get('audio_path')
                    message += f' Audio extracted to {audio_format.upper()}: {Path(audio_file).name}'
                    files_to_upload.append(audio_file)
                else:
                    message += f' Warning: Audio extraction failed: {audio_result.get("error")}'
                    # Still upload the video if audio extraction fails
                    files_to_upload.append(downloaded_file)
            except Exception as audio_error:
                message += f' Warning: Audio extraction failed: {str(audio_error)}'
                files_to_upload.append(downloaded_file)
        else:
            files_to_upload.append(downloaded_file)

        # Upload to Google Drive if requested
        if upload_to_drive and files_to_upload:
            upload_errors = []
            uploaded_files = []

            for file_to_upload in files_to_upload:
                try:
                    upload_result = drive_uploader.upload_file(file_to_upload)
                    if upload_result.get('success'):
                        uploaded_files.append(upload_result.get('file_name'))
                    else:
                        if 'auth_required' in upload_result.get('error', ''):
                            return jsonify({
                                'success': False,
                                'error': 'Google Drive authentication required',
                                'auth_required': True,
                                'auth_url': upload_result.get('auth_url')
                            })
                        else:
                            upload_errors.append(f"{Path(file_to_upload).name}: {upload_result.get('error')}")
                except Exception as upload_error:
                    upload_errors.append(f"{Path(file_to_upload).name}: {str(upload_error)}")

            if uploaded_files:
                message += f' Files uploaded to Google Drive: {", ".join(uploaded_files)}'

            if upload_errors:
                message += f' Upload warnings: {"; ".join(upload_errors)}'

        return jsonify({'success': True, 'message': message})

    except Exception as e:
        error_msg = str(e)
        if 'Requested format is not available' in error_msg:
            error_msg = 'Requested quality not available. Try login to BiliBili or use lower quality.'
        elif 'login' in error_msg.lower():
            error_msg = 'Higher quality requires BiliBili login. Try using lower quality or login to BiliBili.'
        return jsonify({'error': error_msg}), 500

@app.route('/api/download-audio', methods=['POST'])
def download_audio():
    """Download audio directly from URL"""
    data = request.get_json()
    url = data.get('url')
    audio_format = data.get('audio_format', 'mp3')
    audio_quality = data.get('audio_quality', '192')
    upload_to_drive = data.get('upload_to_drive', False)

    if not url:
        return jsonify({'error': 'URL is required'}), 400

    try:
        # Download audio directly
        audio_result = audio_extractor.download_audio_directly(
            url,
            str(DOWNLOAD_FOLDER),
            format=audio_format,
            quality=audio_quality
        )

        if not audio_result.get('success'):
            return jsonify({'error': audio_result.get('error')}), 500

        audio_file = audio_result.get('audio_path')
        message = f'Audio downloaded successfully: {Path(audio_file).name}'

        # Upload to Google Drive if requested
        if upload_to_drive:
            try:
                upload_result = drive_uploader.upload_file(audio_file)
                if upload_result.get('success'):
                    message += f' File uploaded to Google Drive: {upload_result.get("file_name")}'
                else:
                    if 'auth_required' in upload_result.get('error', ''):
                        return jsonify({
                            'success': False,
                            'error': 'Google Drive authentication required',
                            'auth_required': True,
                            'auth_url': upload_result.get('auth_url')
                        })
                    else:
                        message += f' Warning: Upload to Google Drive failed: {upload_result.get("error")}'
            except Exception as upload_error:
                message += f' Warning: Upload to Google Drive failed: {str(upload_error)}'

        return jsonify({'success': True, 'message': message})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/google-drive-auth', methods=['GET'])
def google_drive_auth():
    """Initialize Google Drive authentication"""
    try:
        auth_result = drive_uploader.authenticate()
        return jsonify(auth_result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/google-drive-callback', methods=['GET', 'POST'])
def google_drive_callback():
    """Handle OAuth callback for Google Drive"""
    # Handle both GET (OAuth redirect) and POST (AJAX) requests
    if request.method == 'GET':
        # OAuth callback comes as GET request with code in URL parameter
        auth_code = request.args.get('code')
        error = request.args.get('error')

        if error:
            return f"""
            <html><body>
                <h2>Authentication Failed</h2>
                <p>Error: {error}</p>
                <script>
                    window.close();
                </script>
            </body></html>
            """

        if not auth_code:
            return """
            <html><body>
                <h2>Authentication Failed</h2>
                <p>No authorization code received</p>
                <script>
                    window.close();
                </script>
            </body></html>
            """

        try:
            success = drive_uploader.complete_oauth(auth_code)
            if success:
                return """
                <html><body>
                    <h2>Google Drive Authentication Successful!</h2>
                    <p>You can now close this window and return to the application.</p>
                    <script>
                        window.close();
                    </script>
                </body></html>
                """
            else:
                return """
                <html><body>
                    <h2>Authentication Failed</h2>
                    <p>Failed to complete authentication process</p>
                    <script>
                        window.close();
                    </script>
                </body></html>
                """
        except Exception as e:
            return f"""
            <html><body>
                <h2>Authentication Failed</h2>
                <p>Error: {str(e)}</p>
                <script>
                    window.close();
                </script>
            </body></html>
            """

    else:  # POST request (for AJAX calls)
        data = request.get_json()
        auth_code = data.get('code')

        if not auth_code:
            return jsonify({'error': 'Authorization code required'}), 400

        try:
            success = drive_uploader.complete_oauth(auth_code)
            if success:
                return jsonify({'success': True, 'message': 'Google Drive authentication completed successfully!'})
            else:
                return jsonify({'error': 'Authentication failed'}), 500
        except Exception as e:
            return jsonify({'error': str(e)}), 500

@app.route('/api/google-drive-status', methods=['GET'])
def google_drive_status():
    """Check Google Drive authentication status"""
    try:
        auth_result = drive_uploader.authenticate()
        if auth_result.get('auth_required'):
            return jsonify({'authenticated': False, 'auth_url': auth_result.get('auth_url')})
        else:
            return jsonify({'authenticated': True})
    except Exception as e:
        return jsonify({'authenticated': False, 'error': str(e)})

@app.route('/api/process-video-complete', methods=['POST'])
def process_video_complete():
    """Complete video processing pipeline: download -> transcribe -> generate docs -> upload to drive"""
    if not pipeline:
        return jsonify({
            'error': 'Complete pipeline not available. Please set OPENROUTER_API_KEY environment variable.'
        }), 400

    data = request.get_json()
    video_url = data.get('url')
    document_formats = data.get('document_formats', ['txt', 'docx'])
    upload_to_drive = data.get('upload_to_drive', True)
    language = data.get('language', 'zh')
    audio_quality = data.get('audio_quality', '192')
    keep_intermediate_files = data.get('keep_intermediate_files', False)

    if not video_url:
        return jsonify({'error': 'URL is required'}), 400

    try:
        result = pipeline.process_video_complete(
            video_url=video_url,
            document_formats=document_formats,
            upload_to_drive=upload_to_drive,
            language=language,
            audio_quality=audio_quality,
            keep_intermediate_files=keep_intermediate_files
        )

        return jsonify(result)

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Processing failed: {str(e)}'
        }), 500


@app.route('/api/upload', methods=['POST'])
def upload_audio_for_transcription():
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file part'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No selected file'}), 400

    if file:
        task_id = str(uuid.uuid4())
        transcription_tasks[task_id] = {
            'status': 'pending',
            'progress': 0,
            'message': 'File received, waiting to process...',
            'result': None,
            'error': None,
            'file_path': None
        }

        # Save the uploaded file temporarily
        file_extension = Path(file.filename).suffix
        temp_file_path = DOWNLOAD_FOLDER / f"{task_id}{file_extension}"
        file.save(temp_file_path)
        transcription_tasks[task_id]['file_path'] = str(temp_file_path)

        # Get transcription parameters
        language = request.form.get('language', 'zh')
        model = request.form.get('model', 'openai/gpt-4o-audio-preview') # This seems to be unused now
        segment_length = int(request.form.get('segment_length', 300)) # This seems to be unused now

        # Start transcription in a new thread
        threading.Thread(target=run_transcription_task,
                         args=(task_id, str(temp_file_path), language)).start()

        return jsonify({'success': True, 'task_id': task_id})
    return jsonify({'success': False, 'error': 'Unknown error during upload'}), 500

def run_transcription_task(task_id, audio_file_path, language):
    task = transcription_tasks[task_id]
    task['status'] = 'in_progress'
    task['message'] = 'Starting transcription...'

    if not pipeline:
        task['status'] = 'error'
        task['error'] = 'Audio transcription pipeline not available. Please set OPENROUTER_API_KEY environment variable.'
        task['message'] = task['error']
        return

    try:
        def progress_callback(current, total, message):
            progress_percent = int((current / total) * 100)
            task['progress'] = progress_percent
            task['message'] = message
            print(f"Task {task_id}: Progress {progress_percent}% - {message}")

        # Call the new transcribe_audio_file method in the pipeline
        transcription_result = pipeline.transcribe_audio_file(
            audio_path=audio_file_path,
            language=language,
            progress_callback=progress_callback
        )

        if transcription_result.get('success'):
            task['status'] = 'completed'
            task['progress'] = 100
            task['message'] = 'Transcription completed successfully!'
            task['result'] = {
                'text': transcription_result['text'],
                'model': transcription_result.get('model_used', 'unknown'),
                'stats': { # Basic stats for now, can be expanded
                    'total_segments': transcription_result.get('segments_processed', 1),
                    'successful_segments': transcription_result.get('segments_processed', 1) - len(transcription_result.get('failed_segments', [])),
                    'success_rate': ( (transcription_result.get('segments_processed', 1) - len(transcription_result.get('failed_segments', []))) / transcription_result.get('segments_processed', 1) ) * 100 if transcription_result.get('segments_processed', 1) > 0 else 0,
                    'char_count': len(transcription_result['text'])
                }
            }
            # Save transcription result to a file
            result_file_base = TRANSCRIPTION_RESULTS_DIR / task_id
            with open(f"{result_file_base}.txt", 'w', encoding='utf-8') as f:
                f.write(transcription_result['text'])
            with open(f"{result_file_base}.json", 'w', encoding='utf-8') as f:
                json.dump(task['result'], f, ensure_ascii=False, indent=2)
        else:
            task['status'] = 'error'
            task['error'] = transcription_result.get('error', 'Unknown transcription error.')
            task['message'] = f"Transcription failed: {task['error']}"

    except Exception as e:
        task['status'] = 'error'
        task['error'] = str(e)
        task['message'] = f"An unexpected error occurred: {str(e)}"
    finally:
        # Clean up the intermediate audio file
        if Path(audio_file_path).exists():
            os.remove(audio_file_path)
            print(f"Cleaned up temporary audio file: {audio_file_path}")


@app.route('/api/status/<task_id>', methods=['GET'])
def get_transcription_status(task_id):
    task = transcription_tasks.get(task_id)
    if not task:
        return jsonify({'success': False, 'error': 'Task not found'}), 404
    return jsonify({
        'status': task['status'],
        'progress': task['progress'],
        'message': task['message'],
        'error': task['error']
    })

@app.route('/api/check-pipeline-status', methods=['GET'])
def check_pipeline_status():
    """Check pipeline dependencies and status"""
    if not pipeline:
        return jsonify({
            'pipeline_available': False,
            'error': 'OPENROUTER_API_KEY not configured'
        })

    try:
        dependencies = pipeline.check_dependencies()
        supported_formats = pipeline.get_supported_formats()

        return jsonify({
            'pipeline_available': True,
            'dependencies': dependencies,
            'supported_formats': supported_formats
        })

    except Exception as e:
        return jsonify({
            'pipeline_available': False,
            'error': str(e)
        }), 500

@app.route('/api/result/<task_id>', methods=['GET'])
def get_transcription_result(task_id):
    task = transcription_tasks.get(task_id)
    if not task:
        return jsonify({'success': False, 'error': 'Task not found'}), 404
    if task['status'] != 'completed':
        return jsonify({'success': False, 'error': 'Transcription not yet completed'}), 400
    return jsonify({'success': True, 'result': task['result']})

@app.route('/api/download/<task_id>/<format>', methods=['GET'])
def download_transcription_result(task_id, format):
    task = transcription_tasks.get(task_id)
    if not task:
        return jsonify({'success': False, 'error': 'Task not found'}), 404
    if task['status'] != 'completed':
        return jsonify({'success': False, 'error': 'Transcription not yet completed'}), 400

    result_file_base = TRANSCRIPTION_RESULTS_DIR / task_id
    if format == 'txt':
        file_path = f"{result_file_base}.txt"
        mimetype = 'text/plain'
        as_attachment = True
    elif format == 'json':
        file_path = f"{result_file_base}.json"
        mimetype = 'application/json'
        as_attachment = True
    else:
        return jsonify({'success': False, 'error': 'Invalid format requested. Supported formats are txt and json.'}), 400

    if not Path(file_path).exists():
        return jsonify({'success': False, 'error': 'Result file not found'}), 404

    return send_file(file_path, mimetype=mimetype, as_attachment=as_attachment, download_name=f"{task_id}.{format}")

@app.route('/api/supported-document-formats', methods=['GET'])
def supported_document_formats():
    """Get supported document formats"""
    if not pipeline:
        return jsonify({
            'formats': {'txt': True, 'json': True, 'docx': False, 'pdf': False},
            'message': 'Limited formats available without complete pipeline'
        })

    try:
        formats = pipeline.get_supported_formats()
        return jsonify({'formats': formats})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/config', methods=['GET'])
def get_config():
    supported_languages = [
        {'code': 'auto', 'name': '自动检测'},
        {'code': 'zh', 'name': '中文'},
        {'code': 'en', 'name': 'English'},
        {'code': 'ja', 'name': '日本語'},
        {'code': 'ko', 'name': '한국어'},
        {'code': 'es', 'name': 'Español'},
        {'code': 'fr', 'name': 'Français'},
        {'code': 'de', 'name': 'Deutsch'},
        {'code': 'ru', 'name': 'Русский'},
    ]
    available_models = ["local_whisper_base", "openai/gpt-4o-audio-preview", "google/gemini-pro"]
    return jsonify({
        'available_languages': supported_languages,
        'available_models': available_models,
        'max_file_size_mb': 100 # Placeholder for now, client-side limit
    })

if __name__ == '__main__':
    app.run(debug=True, port=5001)