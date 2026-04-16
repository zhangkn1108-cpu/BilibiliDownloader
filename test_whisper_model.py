#!/usr/bin/env python3
"""
Test Whisper model as alternative to GPT-4O Audio
"""

import base64
import json
import urllib.request
import urllib.error
from pathlib import Path

def test_whisper_model():
    """Test Whisper model for audio transcription"""
    api_key = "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"

    # First check if whisper models are available
    url = "https://openrouter.ai/api/v1/models"

    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.getcode() == 200:
                data = json.loads(response.read().decode())
                models = data.get('data', [])

                # Check for Whisper models
                whisper_models = [m for m in models if 'whisper' in m.get('id', '').lower()]
                if whisper_models:
                    print(f"🎵 可用的Whisper模型:")
                    for model in whisper_models[:5]:
                        print(f"  - {model.get('id', 'unknown')}")

                    # Test with first available Whisper model
                    whisper_model = whisper_models[0]['id']
                    return test_whisper_transcription(api_key, whisper_model)
                else:
                    print("⚠️  未找到Whisper模型")
                    return False

    except Exception as e:
        print(f"❌ 检查模型时出错: {e}")
        return False


def test_whisper_transcription(api_key, model):
    """Test transcription with Whisper model using file upload format"""
    # Find a test audio file (M4A preferred, WAV as fallback)
    import glob
    audio_files = glob.glob("./results/**/segments/*.m4a", recursive=True)
    if not audio_files:
        audio_files = glob.glob("./results/**/segments/*.wav", recursive=True)

    if not audio_files:
        print("❌ 未找到M4A或WAV文件进行测试")
        return False

    test_file = audio_files[0]
    print(f"🧪 测试文件: {test_file}")
    print(f"🤖 使用模型: {model}")

    # For Whisper, we use the audio transcriptions endpoint
    url = "https://openrouter.ai/api/v1/audio/transcriptions"

    # Read the audio file
    file_path = Path(test_file)
    with open(file_path, "rb") as audio_file:
        audio_data = audio_file.read()

    # Prepare form data for multipart upload
    boundary = "----WebKitFormBoundary" + "12345678901234567890"

    # Build form data
    form_data = []
    form_data.append(f'--{boundary}')
    form_data.append(f'Content-Disposition: form-data; name="model"')
    form_data.append('')
    form_data.append(model)

    form_data.append(f'--{boundary}')
    form_data.append(f'Content-Disposition: form-data; name="file"; filename="{file_path.name}"')
    form_data.append(f'Content-Type: audio/{file_path.suffix[1:]}')
    form_data.append('')

    # Convert to bytes
    form_str = '\r\n'.join(form_data) + '\r\n'
    form_bytes = form_str.encode('utf-8')

    # Add audio data and closing boundary
    closing_boundary = f'\r\n--{boundary}--\r\n'.encode('utf-8')
    full_data = form_bytes + audio_data + closing_boundary

    # Create request
    req = urllib.request.Request(url, data=full_data)
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")

    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            if response.getcode() == 200:
                result = json.loads(response.read().decode())
                print("🎉 Whisper转录成功!")
                print(f"结果: {result.get('text', 'No text')[:100]}...")
                return True
            else:
                print(f"❌ Whisper转录失败: {response.getcode()}")
                return False

    except urllib.error.HTTPError as e:
        error_data = e.read().decode()
        print(f"❌ Whisper API错误: {e.code} - {error_data}")
        return False
    except Exception as e:
        print(f"❌ Whisper转录过程出错: {e}")
        return False


if __name__ == "__main__":
    print("🔍 测试Whisper模型作为备选方案...")
    print("=" * 50)

    success = test_whisper_model()

    print("=" * 50)
    if success:
        print("✅ Whisper模型测试成功!")
    else:
        print("❌ Whisper模型测试失败!")