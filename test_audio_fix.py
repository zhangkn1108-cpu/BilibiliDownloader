#!/usr/bin/env python3
"""
测试修复后的音频转文本功能
"""

import os
import sys
from pathlib import Path

# 添加项目目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from audio_to_text import WorkingAudioToTextConverter


def test_audio_transcription():
    """测试音频转录功能"""

    # 获取API密钥
    api_key = os.environ.get('OPENROUTER_API_KEY')
    if not api_key:
        print("❌ 错误: 未找到OPENROUTER_API_KEY环境变量")
        print("请设置API密钥: export OPENROUTER_API_KEY='your-api-key'")
        return False

    # 找到测试音频文件
    audio_file = Path("uploads/a8ca567d-2233-4615-93d5-a92fd1091335_SOLIDWORKS__2024__B_NO.1_p15_5__BV1iw411Z7HZ_p15.f30280.m4a")
    if not audio_file.exists():
        print(f"❌ 错误: 测试音频文件不存在: {audio_file}")
        return False

    # 检查文件大小
    file_size_mb = audio_file.stat().st_size / (1024 * 1024)
    print(f"📁 测试文件: {audio_file.name}")
    print(f"📏 文件大小: {file_size_mb:.2f}MB")

    if file_size_mb > 25:
        print("⚠️  警告: 文件大于25MB，将被拒绝")
        return False

    # 创建转换器
    print("🔧 创建音频转文本转换器...")
    converter = WorkingAudioToTextConverter(api_key)

    # 测试转录
    print("🎤 开始转录测试...")
    result = converter.transcribe_audio(
        audio_path=audio_file,
        language='zh'  # 假设是中文音频
    )

    # 检查结果
    if result.get('success', False):
        print("✅ 转录成功!")
        print(f"📝 转录文本: {result.get('text', '')[:200]}...")  # 只显示前200字符
        print(f"🤖 使用模型: {result.get('model_used', 'unknown')}")
        print(f"🔄 处理时长: {result.get('duration', 'unknown')}秒")
        return True
    else:
        print("❌ 转录失败!")
        print(f"🔥 错误信息: {result.get('error', 'Unknown error')}")
        return False


def test_api_configuration():
    """测试API配置是否正确"""

    # 获取API密钥
    api_key = os.environ.get('OPENROUTER_API_KEY')
    if not api_key:
        print("❌ 错误: 未找到OPENROUTER_API_KEY环境变量")
        return False

    # 创建转换器
    converter = WorkingAudioToTextConverter(api_key)

    # 检查配置
    print("🔍 检查API配置...")
    print(f"🌐 API端点: {converter.base_url}")
    print(f"🔑 API密钥: {'已设置' if converter.api_key else '未设置'}")
    print(f"📋 请求头: {converter.headers}")

    # 验证是否使用正确的端点
    if "transcriptions" in converter.base_url:
        print("✅ API端点配置正确 (使用transcriptions端点)")
        return True
    else:
        print("❌ API端点配置错误 (应该使用transcriptions端点)")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("🎯 音频转文本修复测试")
    print("=" * 60)

    # 测试API配置
    print("\n1. 测试API配置...")
    config_ok = test_api_configuration()

    if config_ok:
        print("\n2. 测试音频转录...")
        transcription_ok = test_audio_transcription()

        if transcription_ok:
            print("\n🎉 所有测试通过! 修复成功!")
        else:
            print("\n💥 转录测试失败，可能需要进一步调试")
    else:
        print("\n💥 API配置测试失败")

    print("\n" + "=" * 60)