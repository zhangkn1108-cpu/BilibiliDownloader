"""
Gemini音频转文字处理器
使用Google Gemini 3 Flash Preview通过OpenRouter进行音频转录
"""

import base64
import json
import time
import tempfile
from pathlib import Path
from typing import Optional, Union, List, Dict, Any
import requests

from simple_large_audio_handler import SimpleLargeAudioHandler


class GeminiAudioToTextConverter:
    """使用Gemini 3 Flash Preview的音频转文字转换器"""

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
        self.max_file_size_mb = 25  # 单个文件最大大小
        self.segment_length_seconds = 300  # 分割段长度（5分钟）
        self.large_audio_handler = SimpleLargeAudioHandler()

        # 使用支持音频的Gemini模型
        self.model = "google/gemini-3-flash-preview"

    def detect_audio_format(self, file_path: Path) -> str:
        """检测音频格式"""
        extension = file_path.suffix.lower()

        # Gemini支持的音频格式的MIME类型
        format_map = {
            '.mp3': 'audio/mpeg',
            '.wav': 'audio/wav',
            '.m4a': 'audio/mp4',
            '.aac': 'audio/aac',
            '.flac': 'audio/flac',
            '.ogg': 'audio/ogg'
        }

        return format_map.get(extension, 'audio/mp4')  # 默认为mp4

    def encode_audio_file(self, file_path: Union[str, Path]) -> tuple[str, str]:
        """编码音频文件为base64并返回MIME类型"""
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {file_path}")

        with open(file_path, "rb") as audio_file:
            audio_data = audio_file.read()

        file_size_mb = len(audio_data) / (1024 * 1024)
        if file_size_mb > self.max_file_size_mb:
            raise ValueError(f"文件太大: {file_size_mb:.2f}MB, 请使用transcribe_large_audio方法")

        mime_type = self.detect_audio_format(file_path)
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')

        return audio_base64, mime_type

    def transcribe_single_file(
        self,
        audio_path: Union[str, Path],
        model: str = None,
        language: Optional[str] = None,
        prompt: Optional[str] = None,
        response_format: str = "json",
        temperature: float = 0.0
    ) -> dict:
        """转录单个音频文件（使用Gemini通过chat completions）"""
        try:
            audio_path = Path(audio_path)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"正在转录音频: {audio_path.name} ({file_size_mb:.2f}MB)")

            # 检查文件大小
            if file_size_mb > self.max_file_size_mb:
                raise ValueError(f"文件太大: {file_size_mb:.2f}MB. 请使用小于{self.max_file_size_mb}MB的文件")

            # 编码音频文件
            audio_base64, mime_type = self.encode_audio_file(audio_path)

            # 构建transcription prompt
            transcription_prompt = "Please transcribe this audio file. Return only the transcribed text without any additional commentary."

            # 如果指定了语言，添加到prompt中
            if language:
                if language == 'zh':
                    transcription_prompt = "请转录这个音频文件。只返回转录的文本，不要添加任何额外的评论。"
                elif language == 'en':
                    transcription_prompt = "Please transcribe this audio file in English. Return only the transcribed text without any additional commentary."

            if prompt:
                transcription_prompt += f" Additional context: {prompt}"

            # 准备聊天完成请求 - 尝试类似OpenAI的格式
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": transcription_prompt},
                        {
                            "type": "audio",
                            "audio": f"data:{mime_type};base64,{audio_base64}"
                        }
                    ]
                }
            ]

            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": 4000,  # 给足够的token用于长转录
            }

            print(f"使用模型: {self.model}")
            print("正在发送API请求...")

            # 发送API请求
            response = requests.post(
                url=self.base_url,
                headers=self.headers,
                json=payload,
                timeout=300  # 5分钟超时
            )

            if response.status_code == 200:
                result = response.json()

                if 'choices' in result and len(result['choices']) > 0:
                    transcribed_text = result['choices'][0]['message']['content'].strip()

                    return {
                        'success': True,
                        'text': transcribed_text,
                        'file_size_mb': file_size_mb,
                        'model': self.model,
                        'segments_processed': 1,
                        'language': language or "auto"
                    }
                else:
                    return {
                        'success': False,
                        'error': f"无效的API响应格式: {result}"
                    }
            else:
                error_msg = f"API请求失败 (状态码: {response.status_code}): {response.text}"
                try:
                    error_detail = response.json()
                    if "error" in error_detail:
                        error_msg = f"API请求失败 (状态码: {response.status_code}): {json.dumps(error_detail)}"
                except:
                    pass

                return {
                    'success': False,
                    'error': error_msg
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
        model: str = None,
        language: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> dict:
        """
        转录大音频文件（自动分割处理）

        Args:
            audio_path: 音频文件路径
            model: 模型（Gemini固定使用google/gemini-3-flash-preview）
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
                    time.sleep(2)  # 稍微长一点的延迟，因为Gemini可能有不同的限制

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
        model: str = None,  # 忽略model参数，始终使用Gemini
        language: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> dict:
        """
        智能转录音频文件（自动判断是否需要分割）

        Args:
            audio_path: 音频文件路径
            model: 模型（忽略，始终使用Gemini）
            language: 语言设置
            progress_callback: 进度回调函数

        Returns:
            转录结果字典
        """
        try:
            audio_path = Path(audio_path)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"🎯 开始智能转录 (使用Gemini 3 Flash): {audio_path.name} ({file_size_mb:.2f}MB)")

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