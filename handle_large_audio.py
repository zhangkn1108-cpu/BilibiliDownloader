"""
大音频文件处理示例
展示如何使用改进的音频处理器处理大文件
"""

import sys
import time
from pathlib import Path
from improved_audio_processor import ImprovedAudioProcessor

def progress_callback(current: int, total: int):
    """进度回调函数"""
    percentage = (current / total) * 100
    bar_length = 30
    filled_length = int(bar_length * current // total)
    bar = '█' * filled_length + '-' * (bar_length - filled_length)
    print(f'\r进度: |{bar}| {percentage:.1f}% ({current}/{total} 段)', end='', flush=True)
    if current == total:
        print()  # 完成时换行

def main():
    if len(sys.argv) != 2:
        print("使用方法: python handle_large_audio.py <音频文件路径>")
        sys.exit(1)

    audio_file = Path(sys.argv[1])
    if not audio_file.exists():
        print(f"错误: 文件不存在 - {audio_file}")
        sys.exit(1)

    processor = ImprovedAudioProcessor()

    print("=== 大音频文件处理工具 ===")
    print(f"处理文件: {audio_file.name}")
    print()

    # 1. 系统资源检查
    print("1. 检查系统资源...")
    resource_check = processor.check_system_resources(audio_file)

    print(f"   文件大小: {resource_check['file_size_mb']:.1f} MB")
    print(f"   可用内存: {resource_check['available_memory_gb']:.1f} GB")
    print(f"   可用磁盘: {resource_check['free_space_gb']:.1f} GB")
    print(f"   预计内存需求: {resource_check['estimated_memory_need_gb']:.1f} GB")

    # 显示资源状态
    status_indicators = []
    if resource_check['memory_sufficient']:
        status_indicators.append("✓ 内存充足")
    else:
        status_indicators.append("✗ 内存不足")

    if resource_check['disk_space_sufficient']:
        status_indicators.append("✓ 磁盘空间充足")
    else:
        status_indicators.append("✗ 磁盘空间不足")

    if resource_check['file_size_acceptable']:
        status_indicators.append("✓ 文件大小可接受")
    else:
        status_indicators.append("✗ 文件过大")

    print(f"   状态: {', '.join(status_indicators)}")
    print()

    # 2. 获取音频信息
    print("2. 分析音频文件...")
    audio_info = processor.get_audio_info_safe(audio_file)

    if 'error' in audio_info:
        print(f"   错误: {audio_info['error']}")
        return

    print(f"   格式: {audio_info.get('format', 'unknown')}")
    print(f"   时长: {audio_info.get('duration_formatted', 'unknown')}")
    print(f"   采样率: {audio_info.get('sample_rate', 0)} Hz")
    print(f"   声道数: {audio_info.get('channels', 0)}")
    print(f"   比特率: {audio_info.get('bitrate', 0)} bps")
    print()

    # 3. 确定处理策略
    file_size_mb = audio_info['size_mb']
    duration = audio_info.get('duration', 0)

    print("3. 确定处理策略...")
    if file_size_mb <= 25 and duration <= 300:
        print("   策略: 文件较小，可直接处理")
        print("   无需分割，可直接上传到API")
        return
    else:
        print("   策略: 文件较大，需要分割处理")

        # 计算最优分段长度
        if duration > 1800:  # 超过30分钟
            segment_length = 240  # 4分钟一段
        elif duration > 900:  # 超过15分钟
            segment_length = 300  # 5分钟一段
        else:
            segment_length = 180  # 3分钟一段

        estimated_segments = int((duration + segment_length - 1) // segment_length)
        estimated_time = processor.estimate_processing_time(file_size_mb)

        print(f"   分段长度: {segment_length} 秒")
        print(f"   预计段数: {estimated_segments}")
        print(f"   估算处理时间: {estimated_time}")
        print()

        # 4. 询问用户确认
        response = input("是否继续处理？(y/N): ").strip().lower()
        if response not in ['y', 'yes', '是']:
            print("已取消处理")
            return

        # 5. 执行分割处理
        print("\n4. 开始分割处理...")
        output_dir = audio_file.parent / f"{audio_file.stem}_segments"

        start_time = time.time()
        success, segments, error_msg = processor.split_audio_with_progress(
            audio_file,
            output_dir,
            segment_length,
            progress_callback
        )

        processing_time = time.time() - start_time

        if success:
            print(f"\n✓ 处理成功！")
            print(f"   生成段数: {len(segments)}")
            print(f"   输出目录: {output_dir}")
            print(f"   处理耗时: {processing_time:.1f} 秒")
            print()

            # 显示生成的文件列表
            print("生成的文件:")
            total_size = 0
            for i, segment in enumerate(segments[:5], 1):  # 只显示前5个
                size_mb = segment.stat().st_size / (1024 * 1024)
                total_size += size_mb
                print(f"   {i}. {segment.name} ({size_mb:.1f} MB)")

            if len(segments) > 5:
                remaining_size = sum(s.stat().st_size for s in segments[5:]) / (1024 * 1024)
                total_size += remaining_size
                print(f"   ... 还有 {len(segments) - 5} 个文件")

            print(f"\n总大小: {total_size:.1f} MB")
            print()

            # 6. 提供下一步建议
            print("下一步建议:")
            print("1. 使用生成的小文件分别调用转录API")
            print("2. 合并转录结果")
            print("3. 如不需要保留分割文件，可手动删除segments目录")

        else:
            print(f"\n✗ 处理失败: {error_msg}")

            # 清理可能的临时文件
            if segments:
                print("正在清理临时文件...")
                processor.cleanup_temp_files(segments, keep_originals=False)

if __name__ == "__main__":
    main()