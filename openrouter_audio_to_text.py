"""
OpenRouter音频转文本转换器
通过聊天API处理音频转录
"""

import base64
import json
import time
from pathlib import Path
from typing import Optional, Union

import requests


class OpenRouterAudioToTextConverter:
    """OpenRouter音频转文本转换器"""

    def __init__(self, api_key: str):
        """
        初始化转换器

        Args:
            api_key: OpenRouter API密钥
        """
        self.api_key = api_key
        # 使用聊天完成API
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/bilibili-downloader",
            "X-Title": "Bilibili Audio Transcription"
        }

    def encode_audio_file(self, file_path: Union[str, Path]) -> str:
        """
        编码音频文件为base64

        Args:
            file_path: 音频文件路径

        Returns:
            base64编码的音频数据
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {file_path}")

        with open(file_path, "rb") as audio_file:
            audio_data = audio_file.read()

        # 检查文件大小
        file_size_mb = len(audio_data) / (1024 * 1024)
        if file_size_mb > 25:
            raise ValueError(f"文件太大: {file_size_mb:.2f}MB. 请使用小于25MB的文件")

        return base64.b64encode(audio_data).decode('utf-8')

    def transcribe_audio(
        self,
        audio_path: Union[str, Path],
        model: str = "openai/whisper-1",
        language: Optional[str] = None,
        prompt: Optional[str] = None
    ) -> dict:
        """
        将音频转换为文本

        Args:
            audio_path: 音频文件路径
            model: 使用的模型
            language: 音频语言代码
            prompt: 提示文本

        Returns:
            包含转录结果的字典
        """
        try:
            audio_path = Path(audio_path)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"正在转录音频: {audio_path.name} ({file_size_mb:.2f}MB)")

            # 编码音频文件
            audio_base64 = self.encode_audio_file(audio_path)

            # 构建基础消息
            base_text = "请将这段音频转录成文本。直接输出转录结果，不需要其他说明。"
            if language:
                base_text += f" 音频语言是: {language}。"
            if prompt:
                base_text += f" 提示: {prompt}"

            # 根据模型构建不同的请求格式
            if "whisper" in model.lower():
                # Whisper模型 - 使用音频输入格式
                request_data = {
                    "model": model,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": base_text
                                },
                                {
                                    "type": "audio",
                                    "audio_url": {
                                        "url": f"data:audio/mpeg;base64,{audio_base64}"
                                    }
                                }
                            ]
                        }
                    ],
                    "max_tokens": 1000,
                    "temperature": 0.0
                }
            else:
                # 其他模型 - 使用文本描述
                request_data = {
                    "model": model,
                    "messages": [
                        {
                            "role": "user",
                            "content": f"{base_text}\n\n[音频文件: {audio_path.name}, 大小: {file_size_mb:.2f}MB, 格式: {audio_path.suffix[1:]}]"
                        }
                    ],
                    "max_tokens": 1000,
                    "temperature": 0.0
                }

            print(f"使用模型: {model}")
            print("正在发送API请求...")

            # 发送API请求
            response = requests.post(
                url=self.base_url,
                headers=self.headers,
                json=request_data,
                timeout=120
            )

            print(f"API响应状态: {response.status_code}")

            if response.status_code == 200:
                result = response.json()

                # 提取转录文本
                try:
                    text = result["choices"][0]["message"]["content"].strip()
                    return {
                        "success": True,
                        "text": text,
                        "model_used": model,
                        "file_name": audio_path.name,
                        "file_size_mb": file_size_mb,
                        "usage": result.get("usage", {})
                    }
                except (KeyError, IndexError) as e:
                    return {
                        "success": False,
                        "error": f"解析API响应失败: {str(e)}",
                        "response": str(result)[:500],
                        "file_name": audio_path.name
                    }

            else:
                error_msg = f"API请求失败: {response.status_code}"
                try:
                    error_detail = response.json()
                    if "error" in error_detail:
                        error_msg += f" - {error_detail['error'].get('message', 'Unknown error')}"
                except:
                    error_msg += f" - {response.text[:200]}"

                print(f"API错误: {error_msg}")

                return {
                    "success": False,
                    "error": error_msg,
                    "status_code": response.status_code,
                    "file_name": audio_path.name,
                    "response_text": response.text[:500]
                }

        except Exception as e:
            error_msg = f"转录过程出错: {str(e)}"
            print(f"错误: {error_msg}")
            return {
                "success": False,
                "error": error_msg,
                "file_name": audio_path.name if 'audio_path' in locals() else "unknown"
            }

    def test_simple_chat(self) -> dict:
        """
        测试简单的聊天API

        Returns:
            测试结果
        """
        try:
            request_data = {
                "model": "openai/gpt-3.5-turbo",
                "messages": [
                    {
                        "role": "user",
                        "content": "Hello, this is a test message. Please respond with 'API connection successful'."
                    }
                ],
                "max_tokens": 50
            }

            response = requests.post(
                url=self.base_url,
                headers=self.headers,
                json=request_data,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                return {
                    "success": True,
                    "message": "API测试成功",
                    "response": result["choices"][0]["message"]["content"]
                }
            else:
                return {
                    "success": False,
                    "error": f"API测试失败: {response.status_code}",
                    "response": response.text[:200]
                }

        except Exception as e:
            return {
                "success": False,
                "error": f"测试过程出错: {str(e)}"
            }

# 为保持兼容性创建别名
AudioToTextConverter = OpenRouterAudioToTextConverter