"""
测试OpenRouter API密钥是否工作正常
"""

import os
import requests
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def test_api_key():
    """测试API密钥连接"""
    api_key = os.getenv('OPENROUTER_API_KEY')

    if not api_key:
        print("❌ 错误: 未找到OPENROUTER_API_KEY环境变量")
        return False

    print(f"✅ API密钥已找到: {api_key[:20]}...")

    # 测试API连接
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    # 简单的测试请求 - 获取可用模型列表
    try:
        response = requests.get(
            "https://openrouter.ai/api/v1/models",
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            models = response.json()
            print(f"🎉 API连接成功! 找到 {len(models.get('data', []))} 个可用模型")

            # 检查是否有gpt-4o-audio模型
            audio_models = [m for m in models.get('data', []) if 'gpt-4o-audio' in m.get('id', '')]
            if audio_models:
                print(f"🎵 找到音频处理模型: {[m['id'] for m in audio_models]}")
            else:
                print("⚠️  警告: 未找到gpt-4o-audio模型")

            return True
        else:
            print(f"❌ API连接失败: {response.status_code} - {response.text}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"❌ 网络连接错误: {e}")
        return False

if __name__ == "__main__":
    print("🔑 测试OpenRouter API密钥连接...")
    print("=" * 50)

    success = test_api_key()

    print("=" * 50)
    if success:
        print("✅ 测试完成! API密钥工作正常，现在可以处理音频文件了!")
    else:
        print("❌ 测试失败! 请检查API密钥配置。")