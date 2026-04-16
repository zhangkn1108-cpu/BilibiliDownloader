"""
简化的大音频文件处理工具
不依赖psutil，适用于权限受限环境
"""

import os
import subprocess
import shutil
from pathlib import Path
from typing import List, Optional, Union, Callable
import wave
import json
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleLargeAudioHandler:
    """简化的大音频文件处理器"""

    def __init__(self):
        self.supported_formats = {'.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac', '.mp4', '.webm'}
        self.max_file_size_mb = 500  # 最大处理文件大小 500MB
        self.chunk_size_seconds = 300  # 默认分块大小 5分钟

    def check_ffmpeg(self) -> bool:
        """检查系统是否安装了ffmpeg"""
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True, timeout=5)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def check_disk_space(self, path: Union[str, Path], required_gb: float = 2.0) -> tuple[bool, float]:
        """
        检查磁盘空间

        Args:
            path: 检查路径
            required_gb: 需要的空间(GB)

        Returns:
            (空间是否足够, 可用空间GB)
        """
        try:
            stat = shutil.disk_usage(path)
            free_gb = stat.free / (1024 ** 3)
            return free_gb >= required_gb, free_gb
        except:
            # 如果检查失败，假设空间足够
            return True, 0.0

    def get_audio_info(self, audio_path: Union[str, Path]) -> dict:
        """
        获取音频文件基本信息

        Args:
            audio_path: 音频文件路径

        Returns:
            包含音频信息的字典
        """
        audio_path = Path(audio_path)

        if not audio_path.exists():
            return {"error": f"文件不存在: {audio_path}"}

        if not self.check_ffmpeg():
            return {"error": "需要安装ffmpeg才能处理音频"}

        file_size_mb = audio_path.stat().st_size / (1024 * 1024)

        try:
            # 使用ffprobe获取详细信息
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', str(audio_path)
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            data = json.loads(result.stdout)

            # 提取音频流信息
            audio_stream = None
            for stream in data.get('streams', []):
                if stream.get('codec_type') == 'audio':
                    audio_stream = stream
                    break

            if audio_stream is None:
                return {
                    "filename": audio_path.name,
                    "size_mb": file_size_mb,
                    "error": "文件中未找到音频流"
                }

            format_info = data.get('format', {})
            duration = float(format_info.get('duration', 0))

            return {
                "filename": audio_path.name,
                "format": audio_stream.get('codec_name', 'unknown'),
                "duration": duration,
                "duration_formatted": f"{int(duration//3600):02d}:{int((duration%3600)//60):02d}:{int(duration%60):02d}",
                "sample_rate": int(audio_stream.get('sample_rate', 0)),
                "channels": int(audio_stream.get('channels', 0)),
                "bitrate": int(format_info.get('bit_rate', 0)),
                "size_mb": file_size_mb,
                "size_bytes": audio_path.stat().st_size
            }

        except subprocess.TimeoutExpired:
            return {
                "filename": audio_path.name,
                "size_mb": file_size_mb,
                "error": "获取音频信息超时"
            }
        except subprocess.CalledProcessError as e:
            return {
                "filename": audio_path.name,
                "size_mb": file_size_mb,
                "error": f"无法读取音频文件: {e.stderr}"
            }
        except json.JSONDecodeError:
            return {
                "filename": audio_path.name,
                "size_mb": file_size_mb,
                "error": "音频文件信息格式错误"
            }
        except Exception as e:
            return {
                "filename": audio_path.name,
                "size_mb": file_size_mb,
                "error": f"未知错误: {str(e)}"
            }

    def split_audio_simple(
        self,
        input_path: Union[str, Path],
        output_dir: Union[str, Path],
        segment_length: int = 300,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> tuple[bool, List[Path], str]:
        """
        简单的音频分割功能

        Args:
            input_path: 输入文件路径
            output_dir: 输出目录
            segment_length: 每段长度（秒）
            progress_callback: 进度回调函数

        Returns:
            (成功状态, 分割后的文件列表, 错误信息)
        """
        input_path = Path(input_path)
        output_dir = Path(output_dir)

        # 基本验证
        if not input_path.exists():
            return False, [], f"输入文件不存在: {input_path}"

        if not self.check_ffmpeg():
            return False, [], "需要安装ffmpeg才能分割音频"

        # 检查磁盘空间
        has_space, free_gb = self.check_disk_space(output_dir.parent)
        if not has_space:
            return False, [], f"磁盘空间不足，可用: {free_gb:.1f}GB"

        try:
            # 确保输出目录存在
            output_dir.mkdir(parents=True, exist_ok=True)

            # 获取音频信息
            audio_info = self.get_audio_info(input_path)
            if 'error' in audio_info:
                return False, [], audio_info['error']

            duration = audio_info.get('duration', 0)
            if duration == 0:
                return False, [], "无法获取音频时长"

            # 计算分段数量
            total_segments = int((duration + segment_length - 1) // segment_length)
            segments = []

            print(f"开始分割音频，共 {total_segments} 段...")

            # 分段处理
            for i in range(total_segments):
                start_time = i * segment_length
                end_time = min((i + 1) * segment_length, duration)

                # 生成输出文件名
                output_file = output_dir / f"{input_path.stem}_segment_{i+1:03d}.m4a"

                # FFmpeg命令 - 使用简单参数
                cmd = [
                    'ffmpeg', '-i', str(input_path),
                    '-ss', str(start_time),
                    '-to', str(end_time),
                    '-acodec', 'aac',
                    '-ar', '16000',  # 16kHz采样率
                    '-ac', '1',      # 单声道
                    '-y',            # 覆盖输出文件
                    str(output_file)
                ]

                print(f"处理第 {i+1}/{total_segments} 段...")

                try:
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        check=True,
                        timeout=300  # 5分钟超时
                    )

                    if output_file.exists() and output_file.stat().st_size > 0:
                        segments.append(output_file)
                    else:
                        print(f"警告: 第 {i+1} 段处理失败")

                except subprocess.TimeoutExpired:
                    print(f"错误: 第 {i+1} 段处理超时")
                    return False, segments, f"处理第 {i+1} 段时超时"

                except subprocess.CalledProcessError as e:
                    print(f"错误: 第 {i+1} 段处理失败")
                    return False, segments, f"处理第 {i+1} 段时出错"

                # 调用进度回调
                if progress_callback:
                    progress_callback(i + 1, total_segments)

            if not segments:
                return False, [], "分割失败: 没有生成任何音频段"

            print(f"分割完成，生成 {len(segments)} 个文件")
            return True, segments, ""

        except Exception as e:
            return False, [], f"分割过程中发生错误: {str(e)}"

    def cleanup_segments(self, segments: List[Path]) -> None:
        """清理分段文件"""
        for segment in segments:
            try:
                if segment.exists():
                    segment.unlink()
                    print(f"已删除: {segment.name}")
            except Exception as e:
                print(f"删除失败 {segment.name}: {str(e)}")

def main():
    """简单测试"""
    import sys

    if len(sys.argv) != 2:
        print("使用方法: python simple_large_audio_handler.py <音频文件>")
        sys.exit(1)

    audio_file = Path(sys.argv[1])
    if not audio_file.exists():
        print(f"错误: 文件不存在 - {audio_file}")
        sys.exit(1)

    handler = SimpleLargeAudioHandler()

    # 获取音频信息
    print("分析音频文件...")
    info = handler.get_audio_info(audio_file)

    if 'error' in info:
        print(f"错误: {info['error']}")
        sys.exit(1)

    print(f"文件: {info['filename']}")
    print(f"时长: {info['duration_formatted']}")
    print(f"大小: {info['size_mb']:.1f} MB")
    print(f"格式: {info['format']}")

    # 判断是否需要分割
    if info['size_mb'] <= 25 and info['duration'] <= 300:
        print("文件较小，无需分割")
    else:
        print("文件较大，建议分割处理")

        response = input("是否执行分割？(y/N): ").strip().lower()
        if response in ['y', 'yes']:
            output_dir = audio_file.parent / f"{audio_file.stem}_segments"

            def progress(current, total):
                print(f"进度: {current}/{total}")

            success, segments, error = handler.split_audio_simple(
                audio_file, output_dir, progress_callback=progress
            )

            if success:
                print(f"分割成功! 生成 {len(segments)} 个文件")
                print(f"输出目录: {output_dir}")
            else:
                print(f"分割失败: {error}")

if __name__ == "__main__":
    main()