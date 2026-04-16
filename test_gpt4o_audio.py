#!/usr/bin/env python3
"""
Test GPT-4o Audio model for transcription
"""

import os
import json
import base64
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def test_gpt4o_audio_transcription():
    """Test using GPT-4o Audio model for transcription"""

    api_key = os.environ.get('OPENROUTER_API_KEY')
    test_file = Path("test_small.wav")

    if not test_file.exists():
        print("❌ Test file not found")
        return False

    print("🧪 Testing GPT-4o Audio for transcription...")

    # Encode audio file
    with open(test_file, "rb") as f:
        audio_data = f.read()

    audio_base64 = base64.b64encode(audio_data).decode('utf-8')
    file_size_mb = len(audio_data) / (1024 * 1024)

    print(f"🎵 File: {test_file.name} ({file_size_mb:.2f}MB)")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/bilibili-downloader",
        "X-Title": "Bilibili Audio Transcription"
    }

    # GPT-4o Audio model
    model = "openai/gpt-4o-audio-preview"

    message = {
        "role": "user",
        "content": [
            {"type": "text", "text": "Please transcribe this audio file. Return only the transcribed text."},
            {"type": "input_audio", "input_audio": {"data": audio_base64, "format": "wav"}}
        ]
    }

    payload = {
        "model": model,
        "messages": [message],
        "temperature": 0.0,
        "max_tokens": 1000,
        "modalities": ["text", "audio"]
    }

    print(f"🔄 Testing model: {model}")

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=60
        )

        print(f"📤 Status: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            if 'choices' in result and result['choices']:
                text = result['choices'][0]['message']['content']
                print(f"✅ Success!")
                print(f"📝 Transcription: {text}")

                # Return result in our expected format
                return {
                    'success': True,
                    'text': text,
                    'model': model,
                    'file_size_mb': file_size_mb
                }
            else:
                print(f"❌ Unexpected response format: {result}")
                return {'success': False, 'error': f'Unexpected response: {result}'}
        else:
            error_text = response.text
            print(f"❌ API Error: {error_text}")
            return {'success': False, 'error': error_text}

    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        return {'success': False, 'error': str(e)}


if __name__ == "__main__":
    print("🔧 GPT-4o Audio Transcription Test")
    print("=" * 50)

    result = test_gpt4o_audio_transcription()

    print("\n" + "=" * 50)
    if result and result.get('success'):
        print("🎉 GPT-4o Audio transcription works!")
        print("✨ We can use this for the fix!")
    else:
        print("💥 GPT-4o Audio transcription failed")
        print(f"🔥 Error: {result.get('error', 'Unknown') if result else 'No result'}")
    print("=" * 50)