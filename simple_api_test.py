#!/usr/bin/env python3
"""
Simple API key test without external dependencies
"""

import urllib.request
import urllib.error
import json

def test_openrouter_api():
    """Test OpenRouter API key"""
    api_key = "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"

    print(f"✅ API密钥: {api_key[:20]}...")

    # Create request
    url = "https://openrouter.ai/api/v1/models"

    # Create request object
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Bearer {api_key}")
    req.add_header("Content-Type", "application/json")

    try:
        # Make the request
        with urllib.request.urlopen(req, timeout=10) as response:
            if response.getcode() == 200:
                data = json.loads(response.read().decode())
                models = data.get('data', [])
                print(f"🎉 API连接成功! 找到 {len(models)} 个可用模型")

                # Check for audio models
                audio_models = [m for m in models if 'gpt-4o-audio' in m.get('id', '') or 'whisper' in m.get('id', '') or 'audio' in m.get('id', '').lower()]
                if audio_models:
                    print(f"🎵 可用的音频模型:")
                    for model in audio_models:  # Show all audio models
                        print(f"  - {model.get('id', 'unknown')}")
                else:
                    print("⚠️  警告: 未找到音频处理模型")

                return True
            else:
                print(f"❌ API连接失败: {response.getcode()}")
                return False

    except urllib.error.HTTPError as e:
        error_data = e.read().decode()
        print(f"❌ HTTP错误 {e.code}: {error_data}")
        return False
    except urllib.error.URLError as e:
        print(f"❌ 网络连接错误: {e}")
        return False
    except Exception as e:
        print(f"❌ 未知错误: {e}")
        return False

if __name__ == "__main__":
    print("🔑 测试OpenRouter API密钥连接...")
    print("=" * 50)

    success = test_openrouter_api()

    print("=" * 50)
    if success:
        print("✅ 测试完成!")
    else:
        print("❌ 测试失败!")