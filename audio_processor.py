"""
修复的音频处理器
专门解决大文件转录问题
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional, Union
import wave
import json
import logging

logger = logging.getLogger(__name__)

class FixedAudioProcessor:
    """修复的音频处理器，确保生成的分段文件足够小"""

    def __init__(self):
        self.supported_formats = {'.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac', '.mp4', '.webm'}

    def check_ffmpeg(self) -> bool:
        """检查系统是否安装了ffmpeg"""
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True, timeout=5)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def get_audio_info(self, audio_path: Union[str, Path]) -> dict:
        """获取音频文件信息"""
        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")

        if not self.check_ffmpeg():
            # 如果没有ffmpeg，使用简单的文件信息
            try:
                if audio_path.suffix.lower() == '.wav':
                    with wave.open(str(audio_path), 'rb') as wav_file:
                        frames = wav_file.getnframes()
                        sample_rate = wav_file.getframerate()
                        duration = frames / float(sample_rate)

                        return {
                            "filename": audio_path.name,
                            "format": "wav",
                            "duration": duration,
                            "sample_rate": sample_rate,
                            "channels": wav_file.getnchannels(),
                            "size_mb": audio_path.stat().st_size / (1024 * 1024)
                        }
            except wave.Error:
                pass

            return {
                "filename": audio_path.name,
                "size_mb": audio_path.stat().st_size / (1024 * 1024),
                "error": "无法获取详细音频信息，请安装ffmpeg"
            }

        try:
            # 使用ffprobe获取音频信息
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
                    "size_mb": audio_path.stat().st_size / (1024 * 1024),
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
                "size_mb": audio_path.stat().st_size / (1024 * 1024),
                "size_bytes": audio_path.stat().st_size
            }

        except subprocess.TimeoutExpired:
            return {
                "filename": audio_path.name,
                "size_mb": audio_path.stat().st_size / (1024 * 1024),
                "error": "获取音频信息超时，文件可能过大或损坏"
            }
        except subprocess.CalledProcessError as e:
            return {
                "filename": audio_path.name,
                "size_mb": audio_path.stat().st_size / (1024 * 1024),
                "error": f"无法读取音频文件: {e.stderr}"
            }
        except json.JSONDecodeError:
            return {
                "filename": audio_path.name,
                "size_mb": audio_path.stat().st_size / (1024 * 1024),
                "error": "音频文件信息格式错误"
            }
        except Exception as e:
            return {
                "filename": audio_path.name,
                "size_mb": audio_path.stat().st_size / (1024 * 1024),
                "error": f"未知错误: {str(e)}"
            }

    def split_audio_optimized(
        self,
        input_path: Union[str, Path],
        output_dir: Union[str, Path],
        target_size_mb: float = 20.0,  # 目标文件大小
        max_segment_seconds: int = 180  # 最大分段长度(3分钟)
    ) -> List[Path]:
        """
        优化的音频分割，确保每个段都小于目标大小

        Args:
            input_path: 输入文件路径
            output_dir: 输出目录
            target_size_mb: 目标文件大小(MB)
            max_segment_seconds: 最大分段长度(秒)

        Returns:
            分割后的文件路径列表
        """
        if not self.check_ffmpeg():
            raise RuntimeError("需要安装ffmpeg才能分割音频")

        input_path = Path(input_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # 获取音频信息
        audio_info = self.get_audio_info(input_path)
        if 'error' in audio_info:
            raise RuntimeError(f"获取音频信息失败: {audio_info['error']}")

        duration = audio_info.get('duration', 0)
        if duration == 0:
            raise RuntimeError("无法获取音频时长")

        # 计算最优分段长度
        # 估算每秒的数据量 (以字节为单位)
        file_size_bytes = audio_info.get('size_bytes', 0)
        bytes_per_second = file_size_bytes / duration if duration > 0 else 0

        # 目标文件大小对应的秒数
        target_bytes = target_size_mb * 1024 * 1024
        optimal_seconds = int(target_bytes / bytes_per_second) if bytes_per_second > 0 else max_segment_seconds

        # 确保不超过最大分段长度
        segment_length = min(optimal_seconds, max_segment_seconds)
        # 确保至少30秒
        segment_length = max(segment_length, 30)

        logger.info(f"计算的最优分段长度: {segment_length} 秒")

        # 分段处理
        segments = []
        total_segments = int((duration + segment_length - 1) // segment_length)

        for i in range(total_segments):
            start_time = i * segment_length
            end_time = min((i + 1) * segment_length, duration)

            # 生成输出文件名 (使用M4A格式减小文件大小)
            output_file = output_dir / f"{input_path.stem}_segment_{i+1:03d}.m4a"

            # FFmpeg命令 - 使用高压缩设置
            cmd = [
                'ffmpeg',
                '-i', str(input_path),
                '-ss', str(start_time),      # 开始时间
                '-to', str(end_time),        # 结束时间
                '-acodec', 'aac',            # AAC编码器 (for M4A)
                '-ab', '64k',                # 低比特率(64kbps)
                '-ar', '16000',              # 16kHz采样率（语音识别推荐）
                '-ac', '1',                  # 单声道
                '-map', '0:a',               # 只处理音频流
                '-avoid_negative_ts', 'make_zero',
                '-y',                        # 覆盖输出文件
                str(output_file)
            ]

            try:
                logger.info(f"处理第 {i+1}/{total_segments} 段: {start_time:.1f}s - {end_time:.1f}s")

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=300
                )

                if output_file.exists():
                    file_size_mb = output_file.stat().st_size / (1024 * 1024)
                    logger.info(f"生成文件: {output_file.name} ({file_size_mb:.2f}MB)")

                    # 检查文件大小是否合理
                    if file_size_mb > target_size_mb:
                        logger.warning(f"警告: 文件 {output_file.name} 大小 {file_size_mb:.2f}MB 超过目标大小")

                    segments.append(output_file)
                else:
                    logger.error(f"段 {i+1} 处理失败: 输出文件不存在")

            except subprocess.TimeoutExpired:
                logger.error(f"段 {i+1} 处理超时")
                continue
            except subprocess.CalledProcessError as e:
                logger.error(f"段 {i+1} 处理失败: {e.stderr}")
                continue

        logger.info(f"分割完成，共生成 {len(segments)} 个文件")
        return segments

    def convert_format(
        self,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
        target_format: str = 'm4a',
        quality: str = 'medium'
    ) -> bool:
        """
        转换音频格式并优化大小

        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径
            target_format: 目标格式
            quality: 质量级别 ('low', 'medium', 'high')

        Returns:
            转换是否成功
        """
        if not self.check_ffmpeg():
            return False

        input_path = Path(input_path)
        output_path = Path(output_path)

        # 质量设置
        quality_settings = {
            'low': {'bitrate': '32k', 'sample_rate': '16000'},
            'medium': {'bitrate': '64k', 'sample_rate': '22050'},
            'high': {'bitrate': '128k', 'sample_rate': '44100'}
        }

        settings = quality_settings.get(quality, quality_settings['medium'])

        try:
            # Choose codec based on target format
            if target_format == 'mp3':
                codec = 'libmp3lame'
            elif target_format == 'm4a':
                codec = 'aac'
            elif target_format == 'wav':
                codec = 'pcm_s16le'
            else:
                codec = 'aac'  # Default to AAC for M4A

            cmd = [
                'ffmpeg', '-i', str(input_path),
                '-acodec', codec,
                '-ab', settings['bitrate'],
                '-ar', settings['sample_rate'],
                '-ac', '1',  # 单声道
                '-y',
                str(output_path)
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=120)
            return output_path.exists()

        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            logger.error(f"格式转换失败: {e}")
            return False

# 为了保持兼容性，创建一个包装器
class AudioProcessor(FixedAudioProcessor):
    """兼容性包装器"""

    def split_audio(self, input_path, output_dir, segment_length=300):
        """保持原有接口，但使用优化的分割方法"""
        return self.split_audio_optimized(
            input_path,
            output_dir,
            target_size_mb=20.0,  # 比25MB更安全的限制
            max_segment_seconds=min(segment_length, 180)  # 最多3分钟
        )