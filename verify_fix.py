#!/usr/bin/env python3
"""
验证音频转文本API修复
检查是否正确配置为使用Whisper API而非GPT-4o chat API
"""

import sys
from pathlib import Path

# 添加项目目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from audio_to_text import WorkingAudioToTextConverter
from working_audio_to_text import WorkingAudioToTextConverter as WorkingConverter2
from fixed_audio_to_text import FixedAudioToTextConverter


def verify_api_configuration():
    """验证API配置是否正确修复"""

    print("🔍 验证API配置修复状态...")
    print("=" * 60)

    issues_found = []
    fixes_verified = []

    # 测试主文件 audio_to_text.py
    print("\n1. 检查 audio_to_text.py:")
    try:
        converter1 = WorkingAudioToTextConverter("test-key")

        # 检查API端点
        if "transcriptions" in converter1.base_url:
            print("   ✅ API端点: 正确使用 /audio/transcriptions")
            fixes_verified.append("audio_to_text.py - 正确的API端点")
        else:
            print(f"   ❌ API端点: {converter1.base_url} (应该包含 'transcriptions')")
            issues_found.append("audio_to_text.py - 错误的API端点")

        # 检查请求头
        if "Content-Type" not in converter1.headers or converter1.headers.get("Content-Type") != "application/json":
            print("   ✅ 请求头: 正确移除了 Content-Type: application/json")
            fixes_verified.append("audio_to_text.py - 正确的请求头")
        else:
            print("   ❌ 请求头: 仍然使用 application/json (应该移除以支持multipart)")
            issues_found.append("audio_to_text.py - 错误的请求头")

        # 检查方法签名
        import inspect
        sig = inspect.signature(converter1.transcribe_audio)
        params = list(sig.parameters.keys())

        if 'model' in params and sig.parameters['model'].default == "openai/whisper-1":
            print("   ✅ 默认模型: 正确使用 openai/whisper-1")
            fixes_verified.append("audio_to_text.py - 正确的默认模型")
        else:
            print(f"   ❌ 默认模型: {sig.parameters.get('model', {}).default} (应该是 openai/whisper-1)")
            issues_found.append("audio_to_text.py - 错误的默认模型")

    except Exception as e:
        print(f"   ❌ 导入或初始化失败: {e}")
        issues_found.append(f"audio_to_text.py - 导入错误: {e}")

    # 测试工作文件 working_audio_to_text.py
    print("\n2. 检查 working_audio_to_text.py:")
    try:
        converter2 = WorkingConverter2("test-key")

        if "transcriptions" in converter2.base_url:
            print("   ✅ API端点: 正确使用 /audio/transcriptions")
            fixes_verified.append("working_audio_to_text.py - 正确的API端点")
        else:
            print(f"   ❌ API端点: {converter2.base_url}")
            issues_found.append("working_audio_to_text.py - 错误的API端点")

        # 检查方法签名
        sig2 = inspect.signature(converter2.transcribe_audio)
        if sig2.parameters['model'].default == "openai/whisper-1":
            print("   ✅ 默认模型: 正确使用 openai/whisper-1")
            fixes_verified.append("working_audio_to_text.py - 正确的默认模型")
        else:
            print(f"   ❌ 默认模型: {sig2.parameters['model'].default}")
            issues_found.append("working_audio_to_text.py - 错误的默认模型")

    except Exception as e:
        print(f"   ❌ 检查失败: {e}")
        issues_found.append(f"working_audio_to_text.py - 错误: {e}")

    # 对比修复版本
    print("\n3. 对比修复版本 fixed_audio_to_text.py:")
    try:
        fixed_converter = FixedAudioToTextConverter("test-key")
        print(f"   ✅ 参考实现API端点: {fixed_converter.base_url}")
        fixes_verified.append("fixed_audio_to_text.py - 参考实现可用")
    except Exception as e:
        print(f"   ⚠️  参考实现问题: {e}")

    # 总结
    print("\n" + "=" * 60)
    print("📊 修复验证总结:")
    print(f"✅ 成功修复: {len(fixes_verified)} 项")
    print(f"❌ 仍有问题: {len(issues_found)} 项")

    if fixes_verified:
        print("\n🎉 已修复的问题:")
        for fix in fixes_verified:
            print(f"   • {fix}")

    if issues_found:
        print("\n🔥 仍需解决的问题:")
        for issue in issues_found:
            print(f"   • {issue}")
        return False

    print("\n✨ 所有修复验证通过!")
    return True


def check_error_patterns():
    """检查是否还有旧API模式的残余"""

    print("\n🔍 检查代码中是否还有错误模式...")

    # 检查文件中是否还有有问题的代码
    files_to_check = [
        "audio_to_text.py",
        "working_audio_to_text.py",
        "enhanced_audio_to_text.py"
    ]

    error_patterns = [
        '"modalities"',
        '"voice"',
        '"alloy"',
        'gpt-4o-audio-preview',
        'chat/completions',
        'input_audio',
        '"audio": {'
    ]

    issues_found = []

    for file_path in files_to_check:
        if Path(file_path).exists():
            print(f"\n   检查 {file_path}...")
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            for pattern in error_patterns:
                if pattern in content:
                    print(f"   ❌ 发现问题模式: {pattern}")
                    issues_found.append(f"{file_path}: {pattern}")
                else:
                    print(f"   ✅ 已移除问题模式: {pattern}")

    if issues_found:
        print(f"\n🔥 发现 {len(issues_found)} 个残余问题:")
        for issue in issues_found:
            print(f"   • {issue}")
        return False
    else:
        print(f"\n✨ 所有错误模式已清理!")
        return True


if __name__ == "__main__":
    print("🔧 音频转文本API修复验证")
    print("检查是否正确从GPT-4o音频API切换到Whisper API")

    # 验证配置
    config_ok = verify_api_configuration()

    # 检查错误模式
    patterns_ok = check_error_patterns()

    print("\n" + "=" * 60)
    if config_ok and patterns_ok:
        print("🎉 修复验证完全通过!")
        print("✨ API配置已正确修复，应该可以解决原来的错误")
        print("\n💡 现在您可以重新运行音频转录，应该不会再出现")
        print("   'This model requires that either input content or output modality contain audio' 错误")
    else:
        print("⚠️  修复验证未完全通过，可能需要进一步调整")

    print("=" * 60)