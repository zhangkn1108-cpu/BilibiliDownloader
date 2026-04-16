#!/usr/bin/env python3
"""
增强的完整音频转文本示例
集成改进的音频处理功能，更好地处理大文件
"""

import os
import sys
import argparse
import json
from pathlib import Path
from typing import Optional, List, Union
import time
import logging

# 导入我们创建的模块
from audio_to_text import AudioToTextConverter
from improved_audio_processor import ImprovedAudioProcessor

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('audio_processing.log')
    ]
)
logger = logging.getLogger(__name__)

class EnhancedAudioToTextPipeline:
    """增强的音频转文本处理管道"""

    def __init__(self, api_key: str):
        """
        初始化管道

        Args:
            api_key: OpenRouter API密钥
        """
        self.converter = AudioToTextConverter(api_key)
        self.processor = ImprovedAudioProcessor()

    def process_large_audio_file(
        self,
        audio_path: Union[str, Path],
        output_dir: Optional[Union[str, Path]] = None,
        segment_length: int = 300,
        model: str = "openai/whisper-1",
        language: Optional[str] = None,
        cleanup_segments: bool = True
    ) -> dict:
        """
        处理大音频文件

        Args:
            audio_path: 输入音频文件路径
            output_dir: 输出目录（如果为None，将在音频文件同目录下创建）
            segment_length: 分段长度（秒）
            model: 使用的转录模型
            language: 音频语言（可选）
            cleanup_segments: 是否清理分段文件

        Returns:
            处理结果字典
        """
        audio_path = Path(audio_path)

        if output_dir is None:
            output_dir = audio_path.parent / f"{audio_path.stem}_transcription"
        else:
            output_dir = Path(output_dir)

        result = {
            "success": False,
            "input_file": str(audio_path),
            "output_dir": str(output_dir),
            "transcriptions": [],
            "combined_text": "",
            "processing_stats": {},
            "error": None
        }

        try:
            logger.info(f"开始处理音频文件: {audio_path.name}")

            # 1. 验证文件和系统资源
            logger.info("步骤 1: 验证处理条件...")
            can_process, error_msg = self.processor.validate_processing_conditions(audio_path)
            if not can_process:
                result["error"] = error_msg
                logger.error(f"验证失败: {error_msg}")
                return result

            # 2. 获取音频信息
            logger.info("步骤 2: 分析音频文件...")
            audio_info = self.processor.get_audio_info_safe(audio_path)
            if 'error' in audio_info:
                result["error"] = audio_info['error']
                logger.error(f"音频分析失败: {audio_info['error']}")
                return result

            result["processing_stats"]["audio_info"] = audio_info
            logger.info(f"音频信息: {audio_info['duration_formatted']}, {audio_info['size_mb']:.1f}MB")

            # 3. 确定处理策略
            file_size_mb = audio_info['size_mb']
            duration = audio_info.get('duration', 0)

            if file_size_mb <= 25 and duration <= 300:
                # 直接处理小文件
                logger.info("文件较小，直接处理...")
                result["processing_stats"]["strategy"] = "direct"

                transcription_result = self.converter.transcribe_audio(
                    audio_path, model=model, language=language
                )

                if transcription_result["success"]:
                    result["success"] = True
                    result["transcriptions"] = [transcription_result]
                    result["combined_text"] = transcription_result["text"]

                    # 保存结果
                    output_dir.mkdir(parents=True, exist_ok=True)
                    output_file = output_dir / "transcription.json"
                    with open(output_file, 'w', encoding='utf-8') as f:
                        json.dump(result, f, ensure_ascii=False, indent=2)

                    logger.info("转录完成")
                else:
                    result["error"] = transcription_result["error"]
                    logger.error(f"转录失败: {transcription_result['error']}")

            else:
                # 处理大文件 - 需要分段
                logger.info("文件较大，开始分段处理...")
                result["processing_stats"]["strategy"] = "segmented"
                result["processing_stats"]["segment_length"] = segment_length

                # 创建输出目录
                output_dir.mkdir(parents=True, exist_ok=True)
                segments_dir = output_dir / "segments"

                # 分割音频
                start_time = time.time()

                def progress_callback(current: int, total: int):
                    percentage = (current / total) * 100
                    logger.info(f"分割进度: {current}/{total} ({percentage:.1f}%)")

                logger.info("步骤 3: 分割音频文件...")
                success, segments, error_msg = self.processor.split_audio_with_progress(
                    audio_path,
                    segments_dir,
                    segment_length,
                    progress_callback
                )

                if not success:
                    result["error"] = f"音频分割失败: {error_msg}"
                    logger.error(result["error"])
                    return result

                split_time = time.time() - start_time
                logger.info(f"分割完成，用时 {split_time:.1f} 秒，生成 {len(segments)} 个片段")
                result["processing_stats"]["split_time"] = split_time
                result["processing_stats"]["segments_count"] = len(segments)

                # 转录每个片段
                logger.info("步骤 4: 转录音频片段...")
                transcription_start = time.time()

                transcriptions = []
                combined_texts = []

                for i, segment_path in enumerate(segments, 1):
                    logger.info(f"转录片段 {i}/{len(segments)}: {segment_path.name}")

                    try:
                        segment_result = self.converter.transcribe_audio(
                            segment_path, model=model, language=language
                        )

                        segment_result["segment_index"] = i
                        segment_result["segment_file"] = str(segment_path)
                        transcriptions.append(segment_result)

                        if segment_result["success"]:
                            combined_texts.append(segment_result["text"])
                            logger.info(f"片段 {i} 转录成功")
                        else:
                            logger.warning(f"片段 {i} 转录失败: {segment_result['error']}")

                        # API调用间隔，避免请求过于频繁
                        time.sleep(1)

                    except Exception as e:
                        logger.error(f"处理片段 {i} 时出错: {str(e)}")
                        transcriptions.append({
                            "segment_index": i,
                            "segment_file": str(segment_path),
                            "success": False,
                            "error": str(e),
                            "text": ""
                        })

                transcription_time = time.time() - transcription_start
                result["processing_stats"]["transcription_time"] = transcription_time

                # 合并转录结果
                result["transcriptions"] = transcriptions
                result["combined_text"] = "\n\n".join(combined_texts)

                successful_transcriptions = sum(1 for t in transcriptions if t["success"])
                result["processing_stats"]["successful_segments"] = successful_transcriptions
                result["success"] = successful_transcriptions > 0

                logger.info(f"转录完成: {successful_transcriptions}/{len(segments)} 片段成功")

                # 清理分段文件
                if cleanup_segments:
                    logger.info("清理临时分段文件...")
                    self.processor.cleanup_temp_files(segments, keep_originals=False)
                    # 如果segments目录为空，也删除它
                    try:
                        if segments_dir.exists() and not any(segments_dir.iterdir()):
                            segments_dir.rmdir()
                    except:
                        pass

            # 保存最终结果
            if result["success"]:
                output_file = output_dir / "transcription_result.json"
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)

                # 单独保存纯文本
                text_file = output_dir / "transcription.txt"
                with open(text_file, 'w', encoding='utf-8') as f:
                    f.write(result["combined_text"])

                logger.info(f"结果已保存到: {output_dir}")

            return result

        except Exception as e:
            error_msg = f"处理过程中出现错误: {str(e)}"
            result["error"] = error_msg
            logger.error(error_msg, exc_info=True)
            return result

def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description="增强的音频转文本工具")
    parser.add_argument("audio_file", help="输入音频文件路径")
    parser.add_argument("--api-key", help="OpenRouter API密钥（也可使用环境变量 OPENROUTER_API_KEY）")
    parser.add_argument("--output-dir", help="输出目录")
    parser.add_argument("--segment-length", type=int, default=300, help="分段长度（秒），默认300")
    parser.add_argument("--model", default="openai/whisper-1", help="转录模型")
    parser.add_argument("--language", help="音频语言代码（如 zh, en）")
    parser.add_argument("--keep-segments", action="store_true", help="保留分段文件")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # 获取API密钥
    api_key = args.api_key or os.getenv('OPENROUTER_API_KEY')
    if not api_key:
        print("错误: 请提供 OpenRouter API 密钥")
        print("使用 --api-key 参数或设置环境变量 OPENROUTER_API_KEY")
        sys.exit(1)

    # 验证输入文件
    audio_file = Path(args.audio_file)
    if not audio_file.exists():
        print(f"错误: 文件不存在 - {audio_file}")
        sys.exit(1)

    # 创建处理管道
    pipeline = EnhancedAudioToTextPipeline(api_key)

    # 开始处理
    print(f"开始处理: {audio_file.name}")

    start_time = time.time()
    result = pipeline.process_large_audio_file(
        audio_file,
        output_dir=args.output_dir,
        segment_length=args.segment_length,
        model=args.model,
        language=args.language,
        cleanup_segments=not args.keep_segments
    )

    total_time = time.time() - start_time

    # 输出结果
    if result["success"]:
        print(f"\n✓ 处理成功！")
        print(f"总用时: {total_time:.1f} 秒")

        stats = result.get("processing_stats", {})
        if "segments_count" in stats:
            print(f"分段数量: {stats['segments_count']}")
            print(f"成功转录: {stats.get('successful_segments', 0)}")

        print(f"输出目录: {result['output_dir']}")
        print(f"转录长度: {len(result['combined_text'])} 字符")
    else:
        print(f"\n✗ 处理失败: {result['error']}")
        sys.exit(1)

if __name__ == "__main__":
    main()