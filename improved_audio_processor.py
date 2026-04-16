"""
改进的音频处理工具类
增强了大文件处理能力，添加了进度跟踪和更好的错误处理
"""

import os
import subprocess
import tempfile
import shutil
import psutil
from pathlib import Path
from typing import List, Optional, Union, Callable
import wave
import json
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ImprovedAudioProcessor:
    """改进的音频文件处理器，支持大文件处理"""

    def __init__(self):
        self.supported_formats = {'.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac', '.mp4', '.webm'}
        # 设置合理的默认值
        self.max_file_size_mb = 500  # 最大处理文件大小 500MB
        self.chunk_size_seconds = 300  # 默认分块大小 5分钟
        self.min_free_space_gb = 2  # 最小剩余磁盘空间 2GB

    def check_system_resources(self, file_path: Union[str, Path]) -> dict:
        """
        检查系统资源是否足够处理文件

        Args:
            file_path: 要处理的文件路径

        Returns:
            系统资源检查结果
        """
        file_path = Path(file_path)
        file_size_mb = file_path.stat().st_size / (1024 * 1024)

        # 检查可用内存
        memory = psutil.virtual_memory()
        available_memory_gb = memory.available / (1024 ** 3)

        # 检查磁盘空间
        disk_usage = psutil.disk_usage(file_path.parent)
        free_space_gb = disk_usage.free / (1024 ** 3)

        # 估算所需内存（音频处理通常需要文件大小的2-3倍内存）
        estimated_memory_need_gb = (file_size_mb * 3) / 1024

        return {
            "file_size_mb": file_size_mb,
            "available_memory_gb": available_memory_gb,
            "free_space_gb": free_space_gb,
            "estimated_memory_need_gb": estimated_memory_need_gb,
            "memory_sufficient": available_memory_gb > estimated_memory_need_gb,
            "disk_space_sufficient": free_space_gb > self.min_free_space_gb,
            "file_size_acceptable": file_size_mb <= self.max_file_size_mb
        }

    def validate_processing_conditions(self, file_path: Union[str, Path]) -> tuple[bool, str]:
        """
        验证是否可以处理文件

        Args:
            file_path: 文件路径

        Returns:
            (是否可以处理, 错误信息)
        """
        if not self.check_ffmpeg():
            return False, "需要安装 ffmpeg 才能处理音频文件"

        file_path = Path(file_path)
        if not file_path.exists():
            return False, f"文件不存在: {file_path}"

        if file_path.suffix.lower() not in self.supported_formats:
            return False, f"不支持的文件格式: {file_path.suffix}"

        resource_check = self.check_system_resources(file_path)

        if not resource_check["file_size_acceptable"]:
            return False, f"文件过大: {resource_check['file_size_mb']:.1f}MB，超过最大限制 {self.max_file_size_mb}MB"

        if not resource_check["disk_space_sufficient"]:
            return False, f"磁盘空间不足: {resource_check['free_space_gb']:.1f}GB，需要至少 {self.min_free_space_gb}GB"

        if not resource_check["memory_sufficient"]:
            return False, f"内存不足: 可用 {resource_check['available_memory_gb']:.1f}GB，预计需要 {resource_check['estimated_memory_need_gb']:.1f}GB"

        return True, ""

    def check_ffmpeg(self) -> bool:
        """检查系统是否安装了ffmpeg"""
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True, timeout=5)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def get_audio_info_safe(self, audio_path: Union[str, Path]) -> dict:
        """
        安全地获取音频文件信息

        Args:
            audio_path: 音频文件路径

        Returns:
            包含音频信息的字典
        """
        audio_path = Path(audio_path)

        try:
            # 验证处理条件
            can_process, error_msg = self.validate_processing_conditions(audio_path)
            if not can_process:
                return {
                    "filename": audio_path.name,
                    "size_mb": audio_path.stat().st_size / (1024 * 1024),
                    "error": error_msg
                }

            # 使用ffprobe获取详细信息
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', str(audio_path)
            ]

            logger.info(f"正在获取音频信息: {audio_path.name}")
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

    def split_audio_with_progress(
        self,
        input_path: Union[str, Path],
        output_dir: Union[str, Path],
        segment_length: int = 300,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> tuple[bool, List[Path], str]:
        """
        分割音频文件并提供进度反馈

        Args:
            input_path: 输入文件路径
            output_dir: 输出目录
            segment_length: 每段长度（秒）
            progress_callback: 进度回调函数 (当前段数, 总段数)

        Returns:
            (成功状态, 分割后的文件列表, 错误信息)
        """
        input_path = Path(input_path)
        output_dir = Path(output_dir)

        # 验证处理条件
        can_process, error_msg = self.validate_processing_conditions(input_path)
        if not can_process:
            return False, [], error_msg

        try:
            # 确保输出目录存在
            output_dir.mkdir(parents=True, exist_ok=True)

            # 获取音频信息
            logger.info("正在获取音频文件信息...")
            audio_info = self.get_audio_info_safe(input_path)

            if 'error' in audio_info:
                return False, [], audio_info['error']

            duration = audio_info.get('duration', 0)
            if duration == 0:
                return False, [], "无法获取音频时长"

            # 计算分段数量
            total_segments = int((duration + segment_length - 1) // segment_length)
            logger.info(f"将分割为 {total_segments} 段，每段 {segment_length} 秒")

            segments = []

            # 分段处理
            for i in range(total_segments):
                start_time = i * segment_length
                end_time = min((i + 1) * segment_length, duration)

                # 生成输出文件名
                output_file = output_dir / f"{input_path.stem}_segment_{i+1:03d}.wav"

                # FFmpeg命令
                cmd = [
                    'ffmpeg', '-i', str(input_path),
                    '-ss', str(start_time),
                    '-to', str(end_time),
                    '-acodec', 'pcm_s16le',  # 使用PCM编码确保兼容性
                    '-ar', '16000',  # 降采样到16kHz减少文件大小
                    '-ac', '1',  # 转为单声道
                    '-y',  # 覆盖输出文件
                    str(output_file)
                ]

                logger.info(f"正在处理第 {i+1}/{total_segments} 段...")

                try:
                    # 设置超时以避免卡死
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        check=True,
                        timeout=600  # 10分钟超时
                    )

                    if output_file.exists() and output_file.stat().st_size > 0:
                        segments.append(output_file)
                        logger.info(f"第 {i+1} 段处理完成: {output_file.name}")
                    else:
                        logger.warning(f"第 {i+1} 段处理失败: 输出文件为空或不存在")

                except subprocess.TimeoutExpired:
                    logger.error(f"第 {i+1} 段处理超时")
                    return False, segments, f"处理第 {i+1} 段时超时"

                except subprocess.CalledProcessError as e:
                    logger.error(f"第 {i+1} 段处理失败: {e.stderr}")
                    return False, segments, f"处理第 {i+1} 段时出错: {e.stderr}"

                # 调用进度回调
                if progress_callback:
                    progress_callback(i + 1, total_segments)

            if not segments:
                return False, [], "分割失败: 没有生成任何音频段"

            logger.info(f"音频分割完成，共生成 {len(segments)} 个文件")
            return True, segments, ""

        except Exception as e:
            logger.error(f"分割过程中发生未知错误: {str(e)}")
            return False, [], f"分割过程中发生错误: {str(e)}"

    def cleanup_temp_files(self, file_paths: List[Path], keep_originals: bool = True) -> None:
        """
        清理临时文件

        Args:
            file_paths: 要清理的文件路径列表
            keep_originals: 是否保留原始文件
        """
        for file_path in file_paths:
            try:
                if file_path.exists() and (not keep_originals or "_segment_" in file_path.name):
                    file_path.unlink()
                    logger.info(f"已清理临时文件: {file_path.name}")
            except Exception as e:
                logger.warning(f"清理文件失败 {file_path.name}: {str(e)}")

    def estimate_processing_time(self, file_size_mb: float) -> str:
        """
        估算处理时间

        Args:
            file_size_mb: 文件大小(MB)

        Returns:
            估算的处理时间描述
        """
        # 基于经验的粗略估算（每MB大约需要2-5秒处理时间）
        estimated_seconds = file_size_mb * 3

        if estimated_seconds < 60:
            return f"约 {int(estimated_seconds)} 秒"
        elif estimated_seconds < 3600:
            return f"约 {int(estimated_seconds//60)} 分钟"
        else:
            hours = int(estimated_seconds // 3600)
            minutes = int((estimated_seconds % 3600) // 60)
            return f"约 {hours} 小时 {minutes} 分钟"