#!/usr/bin/env python3
"""
Test the enhanced audio converter with format detection fix
"""

import os
import sys
from pathlib import Path

# Add the current directory to the path for imports
sys.path.append('.')

from enhanced_audio_to_text import EnhancedAudioToTextConverter

def test_enhanced_converter():
    """Test the enhanced converter with M4A files"""
    api_key = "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"
    converter = EnhancedAudioToTextConverter(api_key)

    # Find a test M4A file (also check for legacy WAV files)
    import glob
    audio_files = glob.glob("./results/**/segments/*.m4a", recursive=True)
    if not audio_files:
        audio_files = glob.glob("./results/**/segments/*.wav", recursive=True)

    if not audio_files:
        print("❌ 未找到M4A或WAV文件进行测试")
        return False

    test_file = audio_files[0]
    print(f"🧪 测试文件: {test_file}")

    # Test single file transcription
    result = converter.transcribe_single_file(test_file, language='zh')

    if result['success']:
        print("🎉 单文件转录成功!")
        print(f"文件: {result.get('file_size_mb', 'unknown')}MB")
        print(f"结果: {result['text'][:100]}...")
        return True
    else:
        print(f"❌ 单文件转录失败: {result['error']}")
        return False


if __name__ == "__main__":
    print("🔧 测试修复后的增强音频转换器...")
    print("=" * 50)

    success = test_enhanced_converter()

    print("=" * 50)
    if success:
        print("✅ 测试通过! 格式检测修复成功!")
    else:
        print("❌ 测试失败!")