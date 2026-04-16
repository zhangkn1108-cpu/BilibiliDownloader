#!/usr/bin/env python3
"""
Quick test to verify the transcription fix
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from working_audio_to_text import WorkingAudioToTextConverter


def test_transcription_fix():
    """Test the fixed transcription functionality"""

    print("🔧 Testing Transcription Fix")
    print("=" * 50)

    # Get API key
    api_key = os.environ.get('OPENROUTER_API_KEY')
    if not api_key:
        print("❌ Error: OPENROUTER_API_KEY not found")
        return False

    print(f"✅ API Key loaded: {api_key[:10]}...{api_key[-10:]}")

    # Use our small test file
    test_file = Path("test_small.wav")
    if not test_file.exists():
        print("❌ Test file not found: test_small.wav")
        return False

    file_size_mb = test_file.stat().st_size / (1024 * 1024)
    print(f"🎵 Testing with: {test_file.name}")
    print(f"📏 File size: {file_size_mb:.2f}MB")

    # Initialize converter
    print("\n🔧 Initializing converter...")
    converter = WorkingAudioToTextConverter(api_key)

    print(f"🌐 API Endpoint: {converter.base_url}")
    print("📤 This should be /audio/transcriptions (not /chat/completions)")

    # Test transcription
    print("\n🚀 Starting transcription test...")
    print("-" * 40)

    try:
        result = converter.transcribe_audio(
            audio_path=test_file,
            language='zh',
            response_format='json'
        )

        print("-" * 40)
        print("📊 Result:")

        if result.get('success', False):
            print("✅ SUCCESS! Transcription completed!")
            print(f"🤖 Model: {result.get('model_used', 'unknown')}")
            print(f"🌍 Language: {result.get('language', 'unknown')}")
            print(f"📄 Text length: {len(result.get('text', ''))} characters")
            print(f"📝 First 200 chars: {result.get('text', '')[:200]}...")
            return True
        else:
            print("❌ FAILED! Transcription error:")
            error = result.get('error', 'Unknown error')
            print(f"🔥 Error: {error}")

            # Check for specific error messages
            if "没有上传或提供音频文件" in error:
                print("\n💥 This is the original error - fix not working!")
                print("🔧 The API still doesn't recognize the audio file")
                return False
            elif "file too large" in error.lower():
                print("\n💡 File size issue - try smaller file")
                return False
            else:
                print("\n💡 Different error - may need further investigation")
                return False

    except Exception as e:
        print(f"❌ Exception during test: {str(e)}")
        return False


if __name__ == "__main__":
    success = test_transcription_fix()

    print("\n" + "=" * 50)
    if success:
        print("🎉 FIX SUCCESSFUL!")
        print("✨ The transcription error has been resolved!")
        print("💡 The complete pipeline should now work properly.")
    else:
        print("💥 FIX FAILED!")
        print("🔧 Further debugging may be required.")
    print("=" * 50)