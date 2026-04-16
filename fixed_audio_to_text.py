"""
修复的音频转文本转换器
使用正确的OpenRouter Whisper API格式
"""

import base64
import json
import time
from pathlib import Path
from typing import Optional, Union

import requests


class FixedAudioToTextConverter:
    """修复的音频转文本转换器"""

    def __init__(self, api_key: str):
        """
        初始化转换器

        Args:
            api_key: OpenRouter API密钥
        """
        self.api_key = api_key
        # OpenRouter的音频转录API端点
        self.base_url = "https://openrouter.ai/api/v1/audio/transcriptions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://github.com/your-project",  # 可选，用于分析
            "X-Title": "Bilibili Audio Transcription"  # 可选，用于分析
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
        prompt: Optional[str] = None,
        response_format: str = "json",
        temperature: float = 0.0
    ) -> dict:
        """
        将音频转换为文本 - 使用正确的API格式

        Args:
            audio_path: 音频文件路径
            model: 使用的模型
            language: 音频语言代码
            prompt: 提示文本
            response_format: 响应格式
            temperature: 随机性控制

        Returns:
            包含转录结果的字典
        """
        try:
            audio_path = Path(audio_path)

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

            print(f"正在转录音频: {audio_path.name}")
            print(f"使用模型: {model}")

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

            # 检查响应状态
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
                        "file_size_mb": audio_path.stat().st_size / (1024 * 1024)
                    }
                else:
                    return {
                        "success": True,
                        "text": result if isinstance(result, str) else str(result),
                        "model_used": model,
                        "file_name": audio_path.name,
                        "file_size_mb": audio_path.stat().st_size / (1024 * 1024)
                    }
            else:
                error_msg = f"API请求失败: {response.status_code}"
                try:
                    error_detail = response.json()
                    error_msg += f" - {error_detail.get('error', {}).get('message', 'Unknown error')}"
                except:
                    error_msg += f" - {response.text}"

                print(f"API错误: {error_msg}")

                return {
                    "success": False,
                    "error": error_msg,
                    "status_code": response.status_code,
                    "file_name": audio_path.name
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
            return {
                "success": False,
                "error": f"转录过程出错: {str(e)}",
                "file_name": audio_path.name if 'audio_path' in locals() else "unknown"
            }

    def test_api_connection(self) -> dict:
        """
        测试API连接

        Returns:
            连接测试结果
        """
        try:
            # 使用OpenRouter的模型列表API测试连接
            test_url = "https://openrouter.ai/api/v1/models"
            response = requests.get(
                test_url,
                headers=self.headers,
                timeout=10
            )

            if response.status_code == 200:
                models = response.json()
                whisper_models = [m for m in models.get('data', []) if 'whisper' in m.get('id', '').lower()]

                return {
                    "success": True,
                    "message": "API连接正常",
                    "available_whisper_models": [m.get('id') for m in whisper_models[:3]]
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
                "error": f"连接测试错误: {str(e)}"
            }

# 为保持兼容性创建别名
AudioToTextConverter = FixedAudioToTextConverter