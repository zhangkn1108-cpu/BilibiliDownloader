"""
修复的音频转文本转换器
使用正确的OpenRouter Whisper API格式
修复了"This model requires that either input content or output modality contain audio"错误
"""

import base64
import json
import time
from pathlib import Path
from typing import Optional, Union

import requests


class WorkingAudioToTextConverter:
    """工作的音频转文本转换器"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1/audio/transcriptions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://github.com/bilibili-downloader",
            "X-Title": "Bilibili Audio Transcription"
        }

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
        """编码音频文件为base64并返回格式 - 已弃用，新版本使用multipart上传"""
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {file_path}")

        with open(file_path, "rb") as audio_file:
            audio_data = audio_file.read()

        file_size_mb = len(audio_data) / (1024 * 1024)
        if file_size_mb > 25:
            raise ValueError(f"文件太大: {file_size_mb:.2f}MB")

        audio_format = self.detect_audio_format(file_path)
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')

        return audio_base64, audio_format

    def transcribe_audio(
        self,
        audio_path: Union[str, Path],
        model: str = "openai/whisper-1",
        language: Optional[str] = None,
        prompt: Optional[str] = None,
        response_format: str = "json",
        temperature: float = 0.0
    ) -> dict:
        """将音频转换为文本"""
        try:
            audio_path = Path(audio_path)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"正在转录音频: {audio_path.name} ({file_size_mb:.2f}MB)")

            # 检查文件大小
            if file_size_mb > 25:
                raise ValueError(f"文件太大: {file_size_mb:.2f}MB. 请使用小于25MB的文件")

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
                timeout=120
            )

            # 关闭文件
            files['file'][1].close()

            print(f"API响应状态: {response.status_code}")

            if response.status_code == 200:
                result = response.json()

                # 根据响应格式处理结果
                if response_format == "json":
                    return {
                        "success": True,
                        "text": result.get("text", ""),
                        "language": result.get("language", "unknown"),
                        "duration": result.get("duration", 0),
                        "model_used": model,
                        "file_name": audio_path.name,
                        "file_size_mb": file_size_mb,
                        "usage": result.get("usage", {})
                    }
                else:
                    return {
                        "success": True,
                        "text": result if isinstance(result, str) else str(result),
                        "model_used": model,
                        "file_name": audio_path.name,
                        "file_size_mb": file_size_mb
                    }
            else:
                error_msg = f"API请求失败 (状态码: {response.status_code}): {response.text}"
                try:
                    error_detail = response.json()
                    print(f"API错误详情: {error_detail}")
                    if "error" in error_detail:
                        error_msg = f"API请求失败 (状态码: {response.status_code}): {json.dumps(error_detail)}"
                except:
                    pass

                return {
                    "success": False,
                    "error": error_msg,
                    "status_code": response.status_code,
                    "file_name": audio_path.name,
                    "response_text": response.text[:500]
                }

        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error": "API请求超时",
                "file_name": audio_path.name if 'audio_path' in locals() else "unknown"
            }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "error": f"网络请求错误: {str(e)}",
                "file_name": audio_path.name if 'audio_path' in locals() else "unknown"
            }
        except Exception as e:
            error_msg = f"转录过程出错: {str(e)}"
            print(f"错误: {error_msg}")
            return {
                "success": False,
                "error": error_msg,
                "file_name": audio_path.name if 'audio_path' in locals() else "unknown"
            }

# 创建兼容性别名
AudioToTextConverter = WorkingAudioToTextConverter