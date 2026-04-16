"""
Fixed OpenRouter Audio Transcription
使用正确的 GPT-4o Audio Preview 模型进行音频转录
"""

import base64
import json
import time
import tempfile
from pathlib import Path
from typing import Optional, Union, List, Dict, Any
import requests

from simple_large_audio_handler import SimpleLargeAudioHandler


class FixedOpenRouterAudioConverter:
    """修复的 OpenRouter 音频转录器，使用 GPT-4o Audio Preview"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://github.com/bilibili-downloader",
            "X-Title": "Bilibili Audio Transcription",
            "Content-Type": "application/json"
        }

        # 音频处理配置
        self.max_file_size_mb = 10  # GPT-4o Audio 限制较小
        self.segment_length_seconds = 60  # 较短的片段(1分钟)
        self.large_audio_handler = SimpleLargeAudioHandler()

        self.model = "openai/gpt-4o-audio-preview" # <--- 修改点1: 使用GPT-4o Audio模型进行转录
        self.transcription_url = "https://openrouter.ai/api/v1/audio/transcriptions" # <--- 修改点2b: Whisper专用转录URL
        self.chat_completions_url = "https://openrouter.ai/api/v1/chat/completions" # <--- 修改点2a: 保留原聊天完成URL

    def encode_audio_file(self, file_path: Union[str, Path]) -> tuple[str, str]:
        """编码音频文件为base64并返回格式信息"""
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {file_path}")

        with open(file_path, "rb") as audio_file:
            audio_data = audio_file.read()

        file_size_mb = len(audio_data) / (1024 * 1024)
        if file_size_mb > self.max_file_size_mb:
            raise ValueError(f"文件太大: {file_size_mb:.2f}MB, 请使用transcribe_large_audio方法")

        # 检测音频格式
        extension = file_path.suffix.lower()
        format_map = {
            '.mp3': 'mp3',
            '.wav': 'wav',
            '.m4a': 'm4a',
            '.aac': 'aac',
            '.flac': 'flac',
            '.ogg': 'ogg'
        }

        audio_format = format_map.get(extension, 'mp3')  # 默认为mp3
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')

        return audio_base64, audio_format

    def transcribe_single_file(
        self,
        audio_path: Union[str, Path],
        language: Optional[str] = None,
        prompt: Optional[str] = None,
        temperature: float = 0.0 # 对于 Whisper 通常不适用，但保留以防OpenRouter支持
    ) -> dict:
        """转录单个音频文件（使用Whisper模型）"""
        try:
            audio_path = Path(audio_path)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"正在转录音频: {audio_path.name} ({file_size_mb:.2f}MB) using {self.model}")

            # Whisper API 接受的最大文件大小为 25MB，但为了保持与现有逻辑一致，我们沿用max_file_size_mb
            if file_size_mb > self.max_file_size_mb:
                raise ValueError(f"文件太大: {file_size_mb:.2f}MB. 请使用小于{self.max_file_size_mb}MB的文件")

            # 准备文件和数据Payload
            with open(audio_path, 'rb') as audio_file:
                # 编码音频文件为Base64
                audio_base64, audio_format = self.encode_audio_file(audio_path)

                # 构建请求体，使用 chat/completions 格式
                payload = {
                    "model": self.model, # 例如 "openai/whisper-1" 或 "openai/gpt-4o-audio-preview"
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "请将这段音频转录为文本。"},
                                {"type": "input_audio", "input_audio": {"data": audio_base64, "format": audio_format}}
                            ]
                        }
                    ],
                    "temperature": temperature,
                    "response_format": {"type": "text"} # 明确指定返回文本格式
                }

                # 包含语言和提示（如果提供）
                if language:
                    # 对于 chat/completions API，语言通常作为消息内容的一部分或模型参数
                    # 并非所有模型都直接支持 'language' 参数在此处，但 OpenRouter 可能会处理
                    additional_text = f" 音频语言是: {language}。"
                    payload["messages"][0]["content"][0]["text"] += additional_text

                if prompt:
                    additional_text = f" 提示: {prompt}"
                    payload["messages"][0]["content"][0]["text"] += additional_text

                print(f"使用模型: {self.model}")
                print("正在发送API请求到 chat/completions 端点...")
                # 对于 chat/completions，使用 JSON 作为请求体
                response = requests.post(
                    url=self.chat_completions_url,
                    headers=self.headers, # 使用初始化时定义的所有 headers
                    json=payload,
                    timeout=300
                )

                if response.status_code == 200:
                    transcribed_text = response.text.strip() # Whisper直接返回文本
                    return {
                        'success': True,
                        'text': transcribed_text,
                        'file_size_mb': file_size_mb,
                        'model': self.model,
                        'segments_processed': 1,
                        'language': language or "auto"
                    }
                else:
                    error_msg = f"API请求失败 (状态码: {response.status_code}): {response.text}"
                    try:
                        error_detail = response.json()
                        error_msg = f"API请求失败 (状态码: {response.status_code}): {json.dumps(error_detail)}"
                    except:
                        pass
                    return {
                        'success': False,
                        'error': error_msg
                    }

        except requests.exceptions.Timeout:
            return {'success': False, 'error': "API请求超时"}
        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f"网络请求错误: {e}"}
        except Exception as e:
            return {'success': False, 'error': f"转录过程出错: {e}"}

    def get_mime_type(self, suffix: str) -> str:
        """根据文件后缀获取 MIME Type"""
        mime_types = {
            '.mp3': 'audio/mpeg',
            '.wav': 'audio/wav',
            '.m4a': 'audio/mp4',
            '.aac': 'audio/aac',
            '.flac': 'audio/flac',
            '.ogg': 'audio/ogg',
        }
        return mime_types.get(suffix.lower(), 'application/octet-stream')


    def transcribe_large_audio(
        self,
        audio_path: Union[str, Path],
        language: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> dict:
        """
        转录大音频文件（自动分割处理）

        Args:
            audio_path: 音频文件路径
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

                # 4. 分割音频（使用更小的片段）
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
                    time.sleep(3)  # GPT-4o Audio 可能需要更长延迟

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
                        'model': self.model,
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
        language: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> dict:
        """
        智能转录音频文件（自动判断是否需要分割）

        Args:
            audio_path: 音频文件路径
            model: 模型（忽略，始终使用GPT-4o Audio）
            language: 语言设置
            progress_callback: 进度回调函数

        Returns:
            转录结果字典
        """
        try:
            audio_path = Path(audio_path)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"🎯 开始智能转录 (使用GPT-4o Audio): {audio_path.name} ({file_size_mb:.2f}MB)")

            # 判断文件大小，选择处理方式
            if file_size_mb <= self.max_file_size_mb:
                print("📝 使用直接转录方式")
                return self.transcribe_single_file(audio_path, language=language)
            else:
                print("🔄 文件较大，使用分割转录方式")
                return self.transcribe_large_audio(audio_path, language=language, progress_callback=progress_callback)

        except Exception as e:
            return {
                'success': False,
                'error': f"转录过程出错: {str(e)}"
            }