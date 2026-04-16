"""
增强版音频转文字处理器
支持大文件自动分割处理
"""

import base64
import json
import time
import tempfile
from pathlib import Path
from typing import Optional, Union, List, Dict, Any
import requests

from simple_large_audio_handler import SimpleLargeAudioHandler


class EnhancedAudioToTextConverter:
    """增强版音频转文字转换器，支持大文件智能分割处理"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1/audio/transcriptions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://github.com/bilibili-downloader",
            "X-Title": "Bilibili Audio Transcription"
        }

        # 音频处理配置
        self.max_file_size_mb = 25  # 单个文件最大大小
        self.segment_length_seconds = 300  # 分割段长度（5分钟）
        self.large_audio_handler = SimpleLargeAudioHandler()

    def detect_audio_format(self, file_path: Path) -> str:
        """检测音频格式"""
        extension = file_path.suffix.lower()

        format_map = {
            '.mp3': 'mp3',
            '.wav': 'wav',
            '.m4a': 'm4a',
            '.aac': 'aac',
            '.flac': 'flac',
            '.ogg': 'ogg'
        }

        return format_map.get(extension, 'm4a')  # 默认为m4a

    def encode_audio_file(self, file_path: Union[str, Path]) -> tuple[str, str]:
        """编码音频文件为base64并返回格式"""
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {file_path}")

        with open(file_path, "rb") as audio_file:
            audio_data = audio_file.read()

        file_size_mb = len(audio_data) / (1024 * 1024)
        if file_size_mb > self.max_file_size_mb:
            raise ValueError(f"文件太大: {file_size_mb:.2f}MB, 请使用transcribe_large_audio方法")

        audio_format = self.detect_audio_format(file_path)
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')

        return audio_base64, audio_format

    def transcribe_single_file(
        self,
        audio_path: Union[str, Path],
        model: str = "openai/whisper-1",
        language: Optional[str] = None,
        prompt: Optional[str] = None,
        response_format: str = "json",
        temperature: float = 0.0
    ) -> dict:
        """转录单个音频文件（文件大小需小于限制）"""
        try:
            audio_path = Path(audio_path)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"正在转录音频: {audio_path.name} ({file_size_mb:.2f}MB)")

            # 检查文件大小
            if file_size_mb > self.max_file_size_mb:
                raise ValueError(f"文件太大: {file_size_mb:.2f}MB. 请使用小于{self.max_file_size_mb}MB的文件")

            # 准备multipart/form-data格式的请求
            files = {
                'file': (audio_path.name, open(audio_path, 'rb'), 'audio/mpeg')
            }

            data = {
                'model': model,
                'response_format': response_format,
                'temperature': str(temperature)
            }

            # 添加可选参数
            if language:
                data['language'] = language
            if prompt:
                data['prompt'] = prompt

            print(f"使用模型: {model}")
            print("正在发送API请求...")

            # 发送API请求
            response = requests.post(
                url=self.base_url,
                headers=self.headers,
                files=files,
                data=data,
                timeout=300  # 5分钟超时
            )

            # 关闭文件
            files['file'][1].close()

            if response.status_code == 200:
                result = response.json()

                if response_format == "json":
                    return {
                        'success': True,
                        'text': result.get("text", ""),
                        'file_size_mb': file_size_mb,
                        'duration_seconds': result.get("duration", 0),
                        'model': model,
                        'segments_processed': 1,
                        'language': result.get("language", "unknown")
                    }
                else:
                    return {
                        'success': True,
                        'text': result if isinstance(result, str) else str(result),
                        'file_size_mb': file_size_mb,
                        'model': model,
                        'segments_processed': 1
                    }
            else:
                return {
                    'success': False,
                    'error': f"API请求失败 (状态码: {response.status_code}): {response.text}"
                }

        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': "API请求超时"
            }
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f"网络请求错误: {e}"
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"转录过程出错: {e}"
            }

    def transcribe_large_audio(
        self,
        audio_path: Union[str, Path],
        model: str = "openai/whisper-1",
        language: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> dict:
        """
        转录大音频文件（自动分割处理）

        Args:
            audio_path: 音频文件路径
            model: 使用的模型
            language: 语言设置
            progress_callback: 进度回调函数 callback(current, total, message)

        Returns:
            转录结果字典
        """
        try:
            audio_path = Path(audio_path)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"🎵 开始处理大音频文件: {audio_path.name} ({file_size_mb:.2f}MB)")

            if progress_callback:
                progress_callback(0, 100, "初始化音频处理...")

            # 1. 检查系统资源
            if not self.large_audio_handler.check_ffmpeg():
                return {
                    'success': False,
                    'error': "系统未安装ffmpeg，无法处理音频分割。请安装ffmpeg后重试。"
                }

            # 2. 获取音频信息
            audio_info = self.large_audio_handler.get_audio_info(audio_path)
            if 'error' in audio_info:
                return {
                    'success': False,
                    'error': f"获取音频信息失败: {audio_info['error']}"
                }

            duration = audio_info.get('duration', 0)
            if duration == 0:
                return {
                    'success': False,
                    'error': "无法获取音频时长信息"
                }

            print(f"📊 音频信息: {audio_info['duration_formatted']}, {audio_info['format']}, {audio_info['bitrate']}bps")

            if progress_callback:
                progress_callback(10, 100, "开始音频分割...")

            # 3. 创建临时目录用于存放分割后的文件
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                segments_dir = temp_path / "segments"
                segments_dir.mkdir(exist_ok=True)

                # 4. 分割音频
                success, segment_files, error_msg = self.large_audio_handler.split_audio_simple(
                    input_path=audio_path,
                    output_dir=segments_dir,
                    segment_length=self.segment_length_seconds,
                    progress_callback=lambda current, total: progress_callback(
                        10 + (current / total) * 30, 100, f"分割音频 ({current}/{total})..."
                    ) if progress_callback else None
                )

                if not success:
                    return {
                        'success': False,
                        'error': f"音频分割失败: {error_msg}"
                    }

                print(f"✂️ 音频已分割为 {len(segment_files)} 个片段")

                if progress_callback:
                    progress_callback(40, 100, "开始转录音频片段...")

                # 5. 逐个转录分割后的文件
                transcriptions = []
                failed_segments = []

                for i, segment_file in enumerate(segment_files):
                    if progress_callback:
                        progress = 40 + ((i + 1) / len(segment_files)) * 50
                        progress_callback(progress, 100, f"转录片段 {i+1}/{len(segment_files)}...")

                    print(f"🔄 转录片段 {i+1}/{len(segment_files)}: {segment_file.name}")

                    # 转录单个片段
                    result = self.transcribe_single_file(
                        segment_file,
                        model=model,
                        language=language
                    )

                    if result['success']:
                        transcriptions.append({
                            'segment': i + 1,
                            'file': segment_file.name,
                            'text': result['text'],
                            'file_size_mb': result['file_size_mb']
                        })
                        print(f"✅ 片段 {i+1} 转录完成")
                    else:
                        failed_segments.append({
                            'segment': i + 1,
                            'file': segment_file.name,
                            'error': result['error']
                        })
                        print(f"❌ 片段 {i+1} 转录失败: {result['error']}")

                    # 短暂延迟避免API限制
                    time.sleep(1)

                if progress_callback:
                    progress_callback(90, 100, "合并转录结果...")

                # 6. 合并转录结果
                if transcriptions:
                    combined_text = "\n\n".join([t['text'] for t in transcriptions])

                    if progress_callback:
                        progress_callback(100, 100, "转录完成!")

                    return {
                        'success': True,
                        'text': combined_text,
                        'file_size_mb': file_size_mb,
                        'duration_seconds': duration,
                        'model': model,
                        'segments_processed': len(transcriptions),
                        'failed_segments': failed_segments,
                        'transcriptions': transcriptions,
                        'audio_info': audio_info
                    }
                else:
                    return {
                        'success': False,
                        'error': f"所有片段转录都失败了。失败详情: {failed_segments}"
                    }

        except Exception as e:
            return {
                'success': False,
                'error': f"大文件处理过程出错: {str(e)}"
            }

    def transcribe_audio(
        self,
        audio_path: Union[str, Path],
        model: str = "openai/whisper-1",
        language: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> dict:
        """
        智能转录音频文件（自动判断是否需要分割）

        Args:
            audio_path: 音频文件路径
            model: 使用的模型
            language: 语言设置
            progress_callback: 进度回调函数

        Returns:
            转录结果字典
        """
        try:
            audio_path = Path(audio_path)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"🎯 开始智能转录: {audio_path.name} ({file_size_mb:.2f}MB)")

            # 判断文件大小，选择处理方式
            if file_size_mb <= self.max_file_size_mb:
                print("📝 使用直接转录方式")
                return self.transcribe_single_file(audio_path, model, language)
            else:
                print("🔄 文件较大，使用分割转录方式")
                return self.transcribe_large_audio(audio_path, model, language, progress_callback)

        except Exception as e:
            return {
                'success': False,
                'error': f"转录过程出错: {str(e)}"
            }