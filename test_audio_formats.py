#!/usr/bin/env python3
"""
Test different audio formats to find the working one
"""

import os
import json
import base64
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def test_multiple_audio_formats():
    """Test various audio formatting approaches"""

    api_key = os.environ.get('OPENROUTER_API_KEY')
    test_file = Path("test_small.wav")  # Use our known working small file

    if not test_file.exists():
        print("❌ Small test file not found")
        return False

    # Encode audio
    with open(test_file, "rb") as f:
        audio_data = f.read()
    audio_base64 = base64.b64encode(audio_data).decode('utf-8')

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/bilibili-downloader",
        "X-Title": "Bilibili Audio Transcription"
    }

    print("🧪 Testing multiple audio format configurations...")

    # Test configurations
    configs = [
        # Config 1: Minimal GPT-4o Audio (working one from small test)
        {
            "name": "GPT-4o Minimal",
            "model": "openai/gpt-4o-audio-preview",
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": "Transcribe this audio."},
                    {"type": "input_audio", "input_audio": {"data": audio_base64, "format": "wav"}}
                ]
            }],
            "modalities": ["text", "audio"]
        },

        # Config 2: Without modalities
        {
            "name": "GPT-4o No Modalities",
            "model": "openai/gpt-4o-audio-preview",
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": "Transcribe this audio."},
                    {"type": "input_audio", "input_audio": {"data": audio_base64, "format": "wav"}}
                ]
            }]
        },

        # Config 3: Different input audio format
        {
            "name": "GPT-4o Audio URL",
            "model": "openai/gpt-4o-audio-preview",
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": "Transcribe this audio."},
                    {"type": "audio_url", "audio_url": {"url": f"data:audio/wav;base64,{audio_base64}"}}
                ]
            }],
            "modalities": ["text", "audio"]
        },

        # Config 4: Simple audio field
        {
            "name": "GPT-4o Simple Audio",
            "model": "openai/gpt-4o-audio-preview",
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": "Transcribe this audio."},
                    {"type": "audio", "audio": audio_base64}
                ]
            }],
            "modalities": ["text", "audio"]
        }
    ]

    successful_configs = []

    for config in configs:
        print(f"\n🔄 Testing: {config['name']}")

        payload = {
            "model": config["model"],
            "messages": config["messages"],
            "temperature": 0.0,
            "max_tokens": 500
        }

        # Add modalities if specified
        if "modalities" in config:
            payload["modalities"] = config["modalities"]

        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )

            print(f"   Status: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                if 'choices' in result and result['choices']:
                    text = result['choices'][0]['message']['content']
                    print(f"   ✅ SUCCESS! Text: {text[:100]}...")
                    successful_configs.append(config['name'])
                else:
                    print(f"   ❌ Unexpected response: {result}")
            else:
                error = response.text
                print(f"   ❌ Error: {error[:200]}...")

        except Exception as e:
            print(f"   ❌ Exception: {str(e)[:100]}")

    return successful_configs


if __name__ == "__main__":
    print("🔧 Testing Audio Format Configurations")
    print("=" * 60)

    working_configs = test_multiple_audio_formats()

    print("\n" + "=" * 60)
    if working_configs:
        print("🎉 Found working configurations:")
        for config in working_configs:
            print(f"   ✅ {config}")
        print("\n💡 Use one of these configurations in the main code")
    else:
        print("💥 No working configurations found")
        print("🔧 May need to investigate OpenRouter's audio support further")
    print("=" * 60)