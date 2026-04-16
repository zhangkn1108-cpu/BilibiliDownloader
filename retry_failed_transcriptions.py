#!/usr/bin/env python3
"""
重试失败的音频转录任务
使用修复后的格式检测功能
"""

import os
import sys
import glob
from pathlib import Path

# Add the current directory to the path
sys.path.append('.')

from enhanced_audio_to_text import EnhancedAudioToTextConverter

def find_failed_segments():
    """查找可能失败的音频片段"""
    # 查找所有音频分段文件 (M4A优先, WAV作为备用)
    audio_files = glob.glob("./results/**/segments/*.m4a", recursive=True)
    if not audio_files:
        audio_files = glob.glob("./results/**/segments/*.wav", recursive=True)

    # 查找包含中文名称的文件（如微分中值定理相关的）
    chinese_files = [f for f in audio_files if '微分' in f or 'segment' in f]

    return audio_files, chinese_files

def retry_transcriptions(file_list, converter, language='zh'):
    """重试转录指定的文件列表"""
    results = []

    for i, file_path in enumerate(file_list):
        print(f"\n🔄 处理文件 {i+1}/{len(file_list)}: {Path(file_path).name}")

        result = converter.transcribe_single_file(file_path, language=language)

        if result['success']:
            print(f"✅ 转录成功: {result['text'][:50]}...")
            results.append({
                'file': file_path,
                'status': 'success',
                'text': result['text']
            })
        else:
            print(f"❌ 转录失败: {result['error']}")
            results.append({
                'file': file_path,
                'status': 'failed',
                'error': result['error']
            })

        # 短暂延迟避免API限制
        import time
        time.sleep(2)

    return results

def main():
    """主函数"""
    print("🔧 重试失败的音频转录任务...")
    print("=" * 60)

    # 初始化转换器
    api_key = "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"
    converter = EnhancedAudioToTextConverter(api_key)

    # 查找文件
    all_audio_files, chinese_files = find_failed_segments()

    print(f"📁 找到 {len(all_audio_files)} 个音频文件")
    print(f"🀄 其中 {len(chinese_files)} 个可能是中文内容")

    if not all_audio_files:
        print("❌ 未找到音频文件")
        return

    # 让用户选择处理方式
    print("\n选择处理方式:")
    print("1. 只处理包含中文内容的文件")
    print("2. 处理所有音频文件")
    print("3. 只处理前5个文件（测试）")

    choice = input("\n请输入选择 (1/2/3): ").strip()

    if choice == '1':
        files_to_process = chinese_files[:10]  # 限制最多10个避免过多API调用
        print(f"📋 将处理 {len(files_to_process)} 个中文文件")
    elif choice == '2':
        files_to_process = all_audio_files[:10]  # 限制最多10个
        print(f"📋 将处理 {len(files_to_process)} 个文件")
    elif choice == '3':
        files_to_process = all_audio_files[:5]
        print(f"📋 测试模式: 处理前 {len(files_to_process)} 个文件")
    else:
        print("❌ 无效选择")
        return

    if not files_to_process:
        print("❌ 没有文件需要处理")
        return

    # 开始处理
    print("\n🚀 开始重试转录...")
    print("=" * 60)

    results = retry_transcriptions(files_to_process, converter)

    # 统计结果
    success_count = len([r for r in results if r['status'] == 'success'])
    failed_count = len([r for r in results if r['status'] == 'failed'])

    print("\n" + "=" * 60)
    print("📊 转录结果统计:")
    print(f"✅ 成功: {success_count} 个文件")
    print(f"❌ 失败: {failed_count} 个文件")

    if success_count > 0:
        print("\n🎉 成功的转录片段:")
        for result in results:
            if result['status'] == 'success':
                filename = Path(result['file']).name
                text_preview = result['text'][:80] + "..." if len(result['text']) > 80 else result['text']
                print(f"  📄 {filename}: {text_preview}")

    if failed_count > 0:
        print("\n💥 失败的文件:")
        for result in results:
            if result['status'] == 'failed':
                filename = Path(result['file']).name
                print(f"  📄 {filename}: {result['error']}")

if __name__ == "__main__":
    main()