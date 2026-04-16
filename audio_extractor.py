"""
Audio extraction module for Bilibili downloader
Handles extracting audio from video files or directly downloading audio
"""

import os
import subprocess
import shutil
from pathlib import Path
import yt_dlp
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AudioExtractor:
    def __init__(self):
        self.supported_formats = ['mp3', 'wav', 'aac', 'm4a', 'ogg', 'flac']

    def check_ffmpeg_available(self):
        """Check if ffmpeg is available on the system"""
        return shutil.which('ffmpeg') is not None

    def extract_audio_from_video(self, video_path, output_format='m4a', quality='192'):
        """
        Extract audio from a video file using ffmpeg

        Args:
            video_path (str): Path to the input video file
            output_format (str): Audio format (mp3, wav, aac, m4a, ogg, flac)
            quality (str): Audio quality (bitrate for mp3/aac, or 'best')

        Returns:
            dict: Result with audio file path or error
        """
        try:
            video_path = Path(video_path)
            if not video_path.exists():
                return {'success': False, 'error': f'Video file not found: {video_path}'}

            if not self.check_ffmpeg_available():
                return {'success': False, 'error': 'ffmpeg not found. Please install ffmpeg to extract audio from video files.'}

            # Generate output filename
            output_path = video_path.parent / f"{video_path.stem}.{output_format}"

            # Build ffmpeg command
            cmd = ['ffmpeg', '-i', str(video_path), '-y']  # -y to overwrite existing files

            if output_format in ['mp3', 'aac']:
                cmd.extend(['-vn', '-acodec', output_format, '-ab', f'{quality}k'])
            elif output_format == 'wav':
                cmd.extend(['-vn', '-acodec', 'pcm_s16le'])
            elif output_format == 'm4a':
                cmd.extend(['-vn', '-acodec', 'aac', '-ab', f'{quality}k'])
            elif output_format == 'ogg':
                cmd.extend(['-vn', '-acodec', 'libvorbis', '-aq', '4'])
            elif output_format == 'flac':
                cmd.extend(['-vn', '-acodec', 'flac'])
            else:
                return {'success': False, 'error': f'Unsupported audio format: {output_format}'}

            cmd.append(str(output_path))

            logger.info(f"Extracting audio from {video_path.name} to {output_format}")

            # Run ffmpeg command
            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode == 0:
                logger.info(f"Audio extraction completed: {output_path.name}")
                return {
                    'success': True,
                    'audio_path': str(output_path),
                    'format': output_format,
                    'message': f'Audio extracted successfully to {output_path.name}'
                }
            else:
                logger.error(f"ffmpeg error: {result.stderr}")
                return {'success': False, 'error': f'Audio extraction failed: {result.stderr}'}

        except Exception as e:
            logger.error(f"Audio extraction error: {e}")
            return {'success': False, 'error': str(e)}

    def download_audio_directly(self, url, output_dir, format='m4a', quality='192'):
        """
        Download audio directly from URL using yt-dlp

        Args:
            url (str): Video URL
            output_dir (str): Output directory
            format (str): Audio format
            quality (str): Audio quality

        Returns:
            dict: Result with audio file path or error
        """
        try:
            output_dir = Path(output_dir)
            output_dir.mkdir(exist_ok=True)

            # Configure yt-dlp for audio-only download
            ydl_opts = {
                'format': 'bestaudio/best',  # Download best available audio
                'outtmpl': str(output_dir / '%(title)s.%(ext)s'),
                'quiet': True,
                'no_warnings': True,
            }

            # Add post-processor for format conversion if needed
            if format != 'best':
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': format,
                    'preferredquality': quality,
                }]

            logger.info(f"Downloading audio from {url}")

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Get video info first
                info = ydl.extract_info(url, download=False)
                if 'error' in str(info):
                    return {'success': False, 'error': 'Failed to get video information'}

                title = info.get('title', 'Unknown')
                sanitized_title = self._sanitize_filename(title)

                # Update output template with sanitized filename
                ydl_opts['outtmpl'] = str(output_dir / f'{sanitized_title}.%(ext)s')

                # Download audio
                with yt_dlp.YoutubeDL(ydl_opts) as ydl_download:
                    ydl_download.download([url])

                # Find the downloaded audio file
                expected_extensions = [format] if format != 'best' else ['mp3', 'm4a', 'webm', 'ogg']
                audio_file = None

                for ext in expected_extensions:
                    potential_file = output_dir / f"{sanitized_title}.{ext}"
                    if potential_file.exists():
                        audio_file = potential_file
                        break

                if not audio_file:
                    # Try to find any audio file with the title
                    for file in output_dir.glob(f"{sanitized_title}.*"):
                        if file.suffix.lower() in ['.mp3', '.m4a', '.webm', '.ogg', '.aac', '.flac']:
                            audio_file = file
                            break

                if audio_file and audio_file.exists():
                    logger.info(f"Audio download completed: {audio_file.name}")
                    return {
                        'success': True,
                        'audio_path': str(audio_file),
                        'format': audio_file.suffix[1:],  # Remove the dot
                        'title': title,
                        'message': f'Audio downloaded successfully: {audio_file.name}'
                    }
                else:
                    return {'success': False, 'error': 'Downloaded audio file not found'}

        except Exception as e:
            logger.error(f"Audio download error: {e}")
            return {'success': False, 'error': str(e)}

    def _sanitize_filename(self, title):
        """Sanitize title for use as filename"""
        import re
        # Remove invalid characters for filenames
        sanitized = re.sub(r'[<>:"|?*\\/]', '_', title)
        # Remove control characters
        sanitized = re.sub(r'[\x00-\x1f]', '', sanitized)
        # Replace multiple spaces/underscores with single underscore
        sanitized = re.sub(r'[_\s]+', '_', sanitized)
        # Remove leading/trailing underscores and dots
        sanitized = sanitized.strip('_. ')
        # Limit length
        if len(sanitized) > 200:
            sanitized = sanitized[:200].rstrip('_. ')
        # Fallback if empty
        if not sanitized:
            sanitized = 'audio'
        return sanitized

    def get_audio_info(self, audio_path):
        """Get information about an audio file"""
        try:
            from mutagen import File

            audio_path = Path(audio_path)
            if not audio_path.exists():
                return {'success': False, 'error': f'Audio file not found: {audio_path}'}

            audio_file = File(audio_path)
            if audio_file is None:
                return {'success': False, 'error': 'Could not read audio file metadata'}

            info = {
                'success': True,
                'filename': audio_path.name,
                'size': audio_path.stat().st_size,
                'format': audio_path.suffix[1:],
                'duration': getattr(audio_file.info, 'length', 0),
                'bitrate': getattr(audio_file.info, 'bitrate', 0),
            }

            # Add metadata if available
            if hasattr(audio_file, 'tags') and audio_file.tags:
                info['title'] = audio_file.tags.get('TITLE', [None])[0] if audio_file.tags.get('TITLE') else None
                info['artist'] = audio_file.tags.get('ARTIST', [None])[0] if audio_file.tags.get('ARTIST') else None
                info['album'] = audio_file.tags.get('ALBUM', [None])[0] if audio_file.tags.get('ALBUM') else None

            return info

        except ImportError:
            return {'success': False, 'error': 'mutagen library required for audio metadata'}
        except Exception as e:
            return {'success': False, 'error': str(e)}