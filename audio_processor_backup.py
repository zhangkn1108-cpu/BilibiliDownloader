"""
音频处理工具类
支持音频格式转换、分割、合并等功能
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional, Union
import wave
import json

class AudioProcessor:
    """音频文件处理器"""

    def __init__(self):
        self.supported_formats = {'.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac', '.mp4', '.webm'}

    def check_ffmpeg(self) -> bool:
        """检查系统是否安装了ffmpeg"""
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def get_audio_info(self, audio_path: Union[str, Path]) -> dict:
        """
        获取音频文件信息

        Args:
            audio_path: 音频文件路径

        Returns:
            包含音频信息的字典
        """
        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")

        try:
            # 使用ffprobe获取音频信息
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', '-show_streams', str(audio_path)
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)

            # 提取音频流信息
            audio_stream = None
            for stream in info.get('streams', []):
                if stream.get('codec_type') == 'audio':
                    audio_stream = stream
                    break

            if not audio_stream:
                raise ValueError("文件中没有找到音频流")

            format_info = info.get('format', {})

            return {
                "filename": audio_path.name,
                "format": audio_stream.get('codec_name'),
                "duration": float(format_info.get('duration', 0)),
                "sample_rate": int(audio_stream.get('sample_rate', 0)),
                "channels": int(audio_stream.get('channels', 0)),
                "bitrate": int(format_info.get('bit_rate', 0)),
                "size_mb": audio_path.stat().st_size / (1024 * 1024)
            }

        except subprocess.CalledProcessError:
            # 如果ffprobe不可用，尝试使用wave模块（仅适用于WAV文件）
            if audio_path.suffix.lower() == '.wav':
                try:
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

    def convert_format(
        self,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
        target_format: str = 'wav',
        quality: str = 'high'
    ) -> bool:
        """
        转换音频格式

        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径
            target_format: 目标格式
            quality: 质量级别 ('low', 'medium', 'high')

        Returns:
            转换是否成功
        """
        if not self.check_ffmpeg():
            raise RuntimeError("需要安装ffmpeg才能进行格式转换")

        input_path = Path(input_path)
        output_path = Path(output_path)

        if not input_path.exists():
            raise FileNotFoundError(f"输入文件不存在: {input_path}")

        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # 根据质量级别设置参数
        quality_params = {
            'low': ['-b:a', '64k'],
            'medium': ['-b:a', '128k'],
            'high': ['-b:a', '320k']
        }

        cmd = [
            'ffmpeg', '-i', str(input_path),
            '-y',  # 覆盖输出文件
        ] + quality_params.get(quality, quality_params['high']) + [
            str(output_path)
        ]

        try:
            subprocess.run(cmd, capture_output=True, check=True)
            return True
        except subprocess.CalledProcessError as e:
            print(f"转换失败: {e}")
            return False

    def split_audio(
        self,
        input_path: Union[str, Path],
        output_dir: Union[str, Path],
        segment_length: int = 300
    ) -> List[Path]:
        """
        分割音频文件

        Args:
            input_path: 输入文件路径
            output_dir: 输出目录
            segment_length: 每段长度（秒）

        Returns:
            分割后的文件路径列表
        """
        if not self.check_ffmpeg():
            raise RuntimeError("需要安装ffmpeg才能分割音频")

        input_path = Path(input_path)
        output_dir = Path(output_dir)

        if not input_path.exists():
            raise FileNotFoundError(f"输入文件不存在: {input_path}")

        output_dir.mkdir(parents=True, exist_ok=True)

        # 获取文件信息
        audio_info = self.get_audio_info(input_path)
        duration = audio_info.get('duration', 0)

        if duration <= segment_length:
            # 如果文件长度小于分割长度，直接复制
            output_file = output_dir / f"{input_path.stem}_001{input_path.suffix}"
            cmd = ['ffmpeg', '-i', str(input_path), '-c', 'copy', str(output_file)]
            subprocess.run(cmd, capture_output=True, check=True)
            return [output_file]

        # 分割文件
        base_name = input_path.stem
        extension = input_path.suffix
        output_pattern = output_dir / f"{base_name}_%03d{extension}"

        cmd = [
            'ffmpeg', '-i', str(input_path),
            '-f', 'segment', '-segment_time', str(segment_length),
            '-c', 'copy', str(output_pattern)
        ]

        try:
            subprocess.run(cmd, capture_output=True, check=True)

            # 收集生成的文件
            segment_files = []
            counter = 1
            while True:
                segment_file = output_dir / f"{base_name}_{counter:03d}{extension}"
                if segment_file.exists():
                    segment_files.append(segment_file)
                    counter += 1
                else:
                    break

            return segment_files

        except subprocess.CalledProcessError as e:
            print(f"分割失败: {e}")
            return []

    def extract_audio_from_video(
        self,
        video_path: Union[str, Path],
        output_path: Union[str, Path],
        audio_format: str = 'wav'
    ) -> bool:
        """
        从视频文件提取音频

        Args:
            video_path: 视频文件路径
            output_path: 输出音频文件路径
            audio_format: 音频格式

        Returns:
            提取是否成功
        """
        if not self.check_ffmpeg():
            raise RuntimeError("需要安装ffmpeg才能提取音频")

        video_path = Path(video_path)
        output_path = Path(output_path)

        if not video_path.exists():
            raise FileNotFoundError(f"视频文件不存在: {video_path}")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            'ffmpeg', '-i', str(video_path),
            '-vn',  # 不包含视频
            '-acodec', 'pcm_s16le' if audio_format == 'wav' else 'libmp3lame',
            '-y',  # 覆盖输出文件
            str(output_path)
        ]

        try:
            subprocess.run(cmd, capture_output=True, check=True)
            return True
        except subprocess.CalledProcessError as e:
            print(f"提取音频失败: {e}")
            return False

    def reduce_noise(
        self,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
        noise_reduction: float = 0.5
    ) -> bool:
        """
        降噪处理（简单的音量归一化）

        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径
            noise_reduction: 降噪强度 (0.0-1.0)

        Returns:
            处理是否成功
        """
        if not self.check_ffmpeg():
            raise RuntimeError("需要安装ffmpeg才能进行降噪处理")

        input_path = Path(input_path)
        output_path = Path(output_path)

        if not input_path.exists():
            raise FileNotFoundError(f"输入文件不存在: {input_path}")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # 使用ffmpeg的音频滤镜进行简单的音频增强
        cmd = [
            'ffmpeg', '-i', str(input_path),
            '-af', f'dynaudnorm=p={noise_reduction}',  # 动态音频归一化
            '-y',
            str(output_path)
        ]

        try:
            subprocess.run(cmd, capture_output=True, check=True)
            return True
        except subprocess.CalledProcessError as e:
            print(f"降噪处理失败: {e}")
            return False


def demo():
    """演示音频处理功能"""
    processor = AudioProcessor()

    # 检查依赖
    if not processor.check_ffmpeg():
        print("警告: 未检测到ffmpeg，某些功能可能不可用")
        print("请访问 https://ffmpeg.org/ 下载安装")

    # 示例文件路径（请替换为实际文件）
    sample_audio = "sample.mp3"

    if os.path.exists(sample_audio):
        print(f"处理文件: {sample_audio}")

        # 获取音频信息
        try:
            info = processor.get_audio_info(sample_audio)
            print(f"音频信息: {json.dumps(info, indent=2, ensure_ascii=False)}")

            # 转换格式
            wav_output = "converted_sample.wav"
            if processor.convert_format(sample_audio, wav_output):
                print(f"格式转换成功: {wav_output}")

            # 分割音频
            segments_dir = "audio_segments"
            segments = processor.split_audio(sample_audio, segments_dir, segment_length=60)
            print(f"分割成 {len(segments)} 个片段")

        except Exception as e:
            print(f"处理出错: {e}")
    else:
        print(f"示例文件不存在: {sample_audio}")
        print("请将音频文件重命名为 'sample.mp3' 或修改代码中的文件路径")


if __name__ == "__main__":
    demo()