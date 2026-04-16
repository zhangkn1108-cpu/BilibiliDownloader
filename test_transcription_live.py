#!/usr/bin/env python3
"""
测试修复后的音频转录功能
使用实际的音频文件
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加项目目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from audio_to_text import WorkingAudioToTextConverter


def test_live_transcription():
    """测试实际的音频转录"""

    print("🎯 测试修复后的音频转录功能")
    print("=" * 60)

    # 获取API密钥
    api_key = os.environ.get('OPENROUTER_API_KEY')
    if not api_key:
        print("❌ 错误: 未找到OPENROUTER_API_KEY环境变量")
        return False

    print(f"✅ API密钥已加载: {api_key[:10]}...{api_key[-10:]}")

    # 寻找测试音频文件
    test_files = list(Path("uploads").glob("*.m4a"))
    if not test_files:
        # 也检查其他音频格式
        for ext in ['*.mp3', '*.wav', '*.aac']:
            test_files.extend(Path("uploads").glob(ext))

    if not test_files:
        print("❌ 错误: 未找到测试音频文件")
        print("💡 请将音频文件放入 uploads/ 目录")
        return False

    # 选择文件大小最小的文件进行测试（避免超时）
    audio_file = min(test_files, key=lambda f: f.stat().st_size)
    file_size_mb = audio_file.stat().st_size / (1024 * 1024)

    print(f"🎵 测试文件: {audio_file.name}")
    print(f"📏 文件大小: {file_size_mb:.2f}MB")

    if file_size_mb > 25:
        print("❌ 错误: 测试文件超过25MB限制")
        return False

    # 创建转换器
    print("\n🔧 初始化音频转文本转换器...")
    converter = WorkingAudioToTextConverter(api_key)

    print(f"🌐 API端点: {converter.base_url}")
    print(f"📋 请求头: {list(converter.headers.keys())}")

    # 执行转录
    print("\n🚀 开始音频转录...")
    print("-" * 40)

    try:
        result = converter.transcribe_audio(
            audio_path=audio_file,
            language='zh',  # 假设是中文
            response_format='json'
        )

        print("-" * 40)
        print("📊 转录结果:")

        if result.get('success', False):
            print("✅ 转录成功!")
            print(f"🤖 使用模型: {result.get('model_used', 'unknown')}")
            print(f"🌍 检测语言: {result.get('language', 'unknown')}")
            print(f"⏱️  音频时长: {result.get('duration', 'unknown')}秒")
            print(f"📄 文字内容: {result.get('text', '')[:300]}...")

            if len(result.get('text', '')) > 300:
                print("   ... (内容已截断)")

            return True
        else:
            print("❌ 转录失败!")
            error = result.get('error', 'Unknown error')
            print(f"🔥 错误信息: {error}")

            # 检查是否仍然是旧的API错误
            if "modality contain audio" in error:
                print("\n💥 仍然存在API配置错误!")
                print("🔧 这表明代码可能没有正确更新")
                return False
            else:
                print("\n💡 这是一个新的错误，可能需要进一步调试")
                return False

    except Exception as e:
        print(f"❌ 转录过程异常: {str(e)}")
        return False


def test_api_endpoint():
    """测试API端点配置"""
    print("\n🔍 验证API端点配置...")

    try:
        converter = WorkingAudioToTextConverter("test-key")

        if "transcriptions" in converter.base_url:
            print("✅ API端点正确: 使用Whisper转录端点")
            print(f"   端点: {converter.base_url}")
            return True
        else:
            print("❌ API端点错误: 仍在使用chat/completions端点")
            print(f"   当前端点: {converter.base_url}")
            return False

    except Exception as e:
        print(f"❌ 配置检查失败: {e}")
        return False


if __name__ == "__main__":
    print("🔧 音频转录功能实时测试")
    print("测试修复后的OpenRouter Whisper API集成")
    print("=" * 60)

    # 首先验证配置
    config_ok = test_api_endpoint()

    if config_ok:
        print("\n继续进行实际转录测试...")
        transcription_ok = test_live_transcription()

        print("\n" + "=" * 60)
        if transcription_ok:
            print("🎉 测试完全成功!")
            print("✨ 音频转录功能已修复并正常工作!")
            print("\n💡 您现在可以使用修复后的功能:")
            print("   1. 通过Web界面: http://localhost:5001")
            print("   2. 直接使用Python代码调用转录功能")
        else:
            print("💥 转录测试失败")
            print("🔧 可能需要进一步调试")
    else:
        print("\n💥 API配置验证失败")
        print("🔧 请检查audio_to_text.py文件是否正确更新")

    print("=" * 60)