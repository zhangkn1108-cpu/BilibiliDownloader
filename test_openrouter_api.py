#!/usr/bin/env python3
"""
Test OpenRouter API capabilities for audio transcription
"""

import os
import json
import base64
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def test_openrouter_models():
    """Check what models are available on OpenRouter"""

    api_key = os.environ.get('OPENROUTER_API_KEY')
    if not api_key:
        print("❌ OPENROUTER_API_KEY not found")
        return

    print("🔍 Checking OpenRouter available models...")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(
            "https://openrouter.ai/api/v1/models",
            headers=headers
        )

        if response.status_code == 200:
            models = response.json()

            # Look for audio/whisper models
            audio_models = []
            for model in models.get('data', []):
                model_id = model.get('id', '')
                if 'whisper' in model_id.lower() or 'audio' in model_id.lower():
                    audio_models.append({
                        'id': model_id,
                        'name': model.get('name', ''),
                        'description': model.get('description', '')
                    })

            print(f"✅ Found {len(audio_models)} audio-related models:")
            for model in audio_models:
                print(f"  - {model['id']}: {model['name']}")

            return audio_models
        else:
            print(f"❌ Failed to get models: {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ Error: {e}")
        return []


def test_chat_completions_with_audio():
    """Test using chat completions with audio (Gemini style)"""

    api_key = os.environ.get('OPENROUTER_API_KEY')
    test_file = Path("test_small.wav")

    if not test_file.exists():
        print("❌ Test file not found")
        return False

    print("\n🧪 Testing chat completions with audio...")

    # Encode audio file
    with open(test_file, "rb") as f:
        audio_data = f.read()

    audio_base64 = base64.b64encode(audio_data).decode('utf-8')

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/bilibili-downloader",
        "X-Title": "Bilibili Audio Transcription"
    }

    # Try different models that might support audio
    models_to_try = [
        "google/gemini-flash-1.5-8b",
        "google/gemini-pro-1.5",
        "google/gemini-flash-1.5",
        "openai/whisper-1"
    ]

    for model in models_to_try:
        print(f"\n🔄 Trying model: {model}")

        # Different message formats to try
        message_formats = [
            # Format 1: Direct audio in content
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Please transcribe this audio file."},
                    {"type": "audio_url", "audio_url": {"url": f"data:audio/wav;base64,{audio_base64}"}}
                ]
            },
            # Format 2: Different audio format
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Please transcribe this audio file."},
                    {"type": "audio", "audio": {"data": audio_base64, "mime_type": "audio/wav"}}
                ]
            }
        ]

        for i, message_format in enumerate(message_formats):
            print(f"  📝 Testing format {i+1}...")

            payload = {
                "model": model,
                "messages": [message_format],
                "temperature": 0.0,
                "max_tokens": 1000
            }

            try:
                response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=30
                )

                print(f"    Status: {response.status_code}")

                if response.status_code == 200:
                    result = response.json()
                    if 'choices' in result and result['choices']:
                        text = result['choices'][0]['message']['content']
                        print(f"    ✅ Success! Text: {text[:100]}...")
                        return True
                else:
                    error_text = response.text[:200]
                    print(f"    ❌ Error: {error_text}")

            except Exception as e:
                print(f"    ❌ Exception: {str(e)[:100]}")

    return False


if __name__ == "__main__":
    print("🔧 OpenRouter API Audio Transcription Test")
    print("=" * 60)

    # First check what models are available
    audio_models = test_openrouter_models()

    # Then try transcription
    success = test_chat_completions_with_audio()

    print("\n" + "=" * 60)
    if success:
        print("🎉 Found working audio transcription method!")
    else:
        print("💥 No working method found")
        print("💡 May need to use a different approach or service")
    print("=" * 60)