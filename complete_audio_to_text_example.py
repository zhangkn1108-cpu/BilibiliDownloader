#!/usr/bin/env python3
"""
完整的音频转文本示例
集成音频处理和API转录功能
"""

import os
import sys
import argparse
import json
from pathlib import Path
from typing import Optional, List
import time

# 导入我们创建的模块
from audio_to_text import AudioToTextConverter
from audio_processor import AudioProcessor


class CompleteAudioToTextPipeline:
    """完整的音频转文本处理管道"""

    def __init__(self, api_key: str):
        """
        初始化管道

        Args:
            api_key: OpenRouter API密钥
        """
        self.converter = AudioToTextConverter(api_key)
        self.processor = AudioProcessor()

    def process_large_audio_file(
        self,
        audio_path: str,
        output_dir: str = "output",
        segment_length: int = 300,
        language: Optional[str] = "zh",
        model: str = "openai/whisper-1"
    ) -> dict:
        """
        处理大音频文件：分割 -> 转录 -> 合并结果

        Args:
            audio_path: 音频文件路径
            output_dir: 输出目录
            segment_length: 分段长度（秒）
            language: 语言代码
            model: 使用的模型

        Returns:
            处理结果
        """
        audio_path = Path(audio_path)
        output_dir = Path(output_dir)

        print(f"开始处理音频文件: {audio_path}")

        # 1. 检查和预处理音频文件
        print("1. 检查音频文件信息...")
        try:
            audio_info = self.processor.get_audio_info(audio_path)
            print(f"   文件大小: {audio_info['size_mb']:.2f} MB")
            print(f"   时长: {audio_info.get('duration', 0):.2f} 秒")
            print(f"   格式: {audio_info.get('format', 'unknown')}")
        except Exception as e:
            return {"success": False, "error": f"音频信息获取失败: {e}"}

        # 2. 如果文件太大，进行预处理
        segments_dir = output_dir / "segments"
        segments_dir.mkdir(parents=True, exist_ok=True)

        processed_audio_path = audio_path

        # 如果文件大于25MB或时长超过segment_length，需要分割
        if audio_info['size_mb'] > 25 or audio_info.get('duration', 0) > segment_length:
            print("2. 文件较大，开始分割...")

            # 先转换为wav格式以确保兼容性
            if audio_path.suffix.lower() != '.wav':
                wav_path = segments_dir / f"{audio_path.stem}.wav"
                print("   转换为WAV格式...")
                if not self.processor.convert_format(audio_path, wav_path, 'wav'):
                    return {"success": False, "error": "格式转换失败"}
                processed_audio_path = wav_path

            # 分割音频
            segments = self.processor.split_audio(
                processed_audio_path, segments_dir, segment_length
            )

            if not segments:
                return {"success": False, "error": "音频分割失败"}

            print(f"   分割成 {len(segments)} 个片段")
        else:
            print("2. 文件大小适中，无需分割")
            segments = [processed_audio_path]

        # 3. 逐个转录音频片段
        print("3. 开始转录音频...")
        transcription_results = []
        total_segments = len(segments)

        for i, segment_path in enumerate(segments, 1):
            print(f"   转录片段 {i}/{total_segments}: {segment_path.name}")

            result = self.converter.transcribe_audio(
                segment_path,
                model=model,
                language=language
            )

            if result["success"]:
                transcription_results.append({
                    "segment": i,
                    "file": segment_path.name,
                    "text": result["text"],
                    "timestamp": time.time()
                })
                print(f"   ✓ 完成")
            else:
                print(f"   ✗ 失败: {result['error']}")
                transcription_results.append({
                    "segment": i,
                    "file": segment_path.name,
                    "text": "",
                    "error": result["error"]
                })

            # 添加延迟避免API限制
            if i < total_segments:
                time.sleep(1)

        # 4. 合并转录结果
        print("4. 合并转录结果...")
        full_text = ""
        successful_segments = 0

        for result in transcription_results:
            if result.get("text"):
                full_text += result["text"] + "\n\n"
                successful_segments += 1

        # 5. 保存结果
        results_file = output_dir / f"{audio_path.stem}_transcription.txt"
        json_file = output_dir / f"{audio_path.stem}_transcription.json"

        with open(results_file, 'w', encoding='utf-8') as f:
            f.write(f"音频文件: {audio_path.name}\n")
            f.write(f"处理时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"成功片段: {successful_segments}/{total_segments}\n")
            f.write("=" * 50 + "\n\n")
            f.write(full_text)

        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump({
                "audio_file": str(audio_path),
                "audio_info": audio_info,
                "segments": transcription_results,
                "full_text": full_text,
                "stats": {
                    "total_segments": total_segments,
                    "successful_segments": successful_segments,
                    "success_rate": successful_segments / total_segments * 100
                }
            }, f, ensure_ascii=False, indent=2)

        print(f"5. 转录完成!")
        print(f"   文本文件: {results_file}")
        print(f"   详细结果: {json_file}")
        print(f"   成功率: {successful_segments}/{total_segments} ({successful_segments/total_segments*100:.1f}%)")

        return {
            "success": True,
            "full_text": full_text,
            "results_file": str(results_file),
            "json_file": str(json_file),
            "stats": {
                "total_segments": total_segments,
                "successful_segments": successful_segments,
                "success_rate": successful_segments / total_segments * 100
            }
        }

    def process_video_audio(
        self,
        video_path: str,
        output_dir: str = "output"
    ) -> dict:
        """
        从视频提取音频并转录

        Args:
            video_path: 视频文件路径
            output_dir: 输出目录

        Returns:
            处理结果
        """
        video_path = Path(video_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        print(f"处理视频文件: {video_path}")

        # 1. 提取音频
        audio_path = output_dir / f"{video_path.stem}.wav"
        print("1. 提取音频...")

        if not self.processor.extract_audio_from_video(video_path, audio_path):
            return {"success": False, "error": "音频提取失败"}

        print(f"   音频已提取: {audio_path}")

        # 2. 转录音频
        print("2. 转录音频...")
        return self.process_large_audio_file(str(audio_path), output_dir)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="音频转文本工具")
    parser.add_argument("input_file", help="输入文件路径（音频或视频）")
    parser.add_argument("-o", "--output", default="output", help="输出目录")
    parser.add_argument("-l", "--language", default="zh", help="语言代码")
    parser.add_argument("-m", "--model", default="openai/whisper-1", help="使用的模型")
    parser.add_argument("-s", "--segment", type=int, default=300, help="分段长度（秒）")
    parser.add_argument("--video", action="store_true", help="输入是视频文件")

    args = parser.parse_args()

    # 检查API密钥
    api_key = os.getenv('OPENROUTER_API_KEY')
    if not api_key:
        print("错误: 请设置OPENROUTER_API_KEY环境变量")
        print("export OPENROUTER_API_KEY='your-api-key'")
        sys.exit(1)

    # 检查输入文件
    input_path = Path(args.input_file)
    if not input_path.exists():
        print(f"错误: 输入文件不存在: {input_path}")
        sys.exit(1)

    # 创建处理管道
    pipeline = CompleteAudioToTextPipeline(api_key)

    try:
        # 处理文件
        if args.video:
            result = pipeline.process_video_audio(args.input_file, args.output)
        else:
            result = pipeline.process_large_audio_file(
                args.input_file,
                args.output,
                args.segment,
                args.language,
                args.model
            )

        if result["success"]:
            print("\n" + "="*50)
            print("处理完成!")
            print(f"文本文件: {result.get('results_file', 'N/A')}")
            if result.get('stats'):
                stats = result['stats']
                print(f"成功率: {stats['success_rate']:.1f}%")
        else:
            print(f"处理失败: {result['error']}")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n用户取消操作")
        sys.exit(1)
    except Exception as e:
        print(f"未知错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # 如果没有提供命令行参数，显示使用示例
    if len(sys.argv) == 1:
        print("音频转文本工具")
        print("="*40)
        print("\n使用示例:")
        print("  python complete_audio_to_text_example.py audio.mp3")
        print("  python complete_audio_to_text_example.py video.mp4 --video")
        print("  python complete_audio_to_text_example.py audio.wav -l en -s 180")
        print("\n参数说明:")
        print("  input_file    : 输入的音频或视频文件")
        print("  -o, --output  : 输出目录 (默认: output)")
        print("  -l, --language: 语言代码 (默认: zh)")
        print("  -m, --model   : AI模型 (默认: openai/whisper-1)")
        print("  -s, --segment : 分段长度秒数 (默认: 300)")
        print("  --video       : 输入是视频文件")
        print("\n环境变量:")
        print("  OPENROUTER_API_KEY : OpenRouter API密钥")
        print("\n支持的音频格式: mp3, wav, m4a, ogg, flac, aac")
        print("支持的视频格式: mp4, webm, avi, mov 等")
    else:
        main()