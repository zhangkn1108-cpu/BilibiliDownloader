import requests
import json
import base64
import os
from typing import Optional, Union
from pathlib import Path

class AudioToTextConverter:
    """音频转文本转换器，使用OpenRouter API"""

    def __init__(self, api_key: str):
        """
        初始化转换器

        Args:
            api_key: OpenRouter API密钥
        """
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    def encode_audio_file(self, file_path: Union[str, Path]) -> str:
        """
        将音频文件编码为base64格式

        Args:
            file_path: 音频文件路径

        Returns:
            base64编码的音频数据
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {file_path}")

        # 检查文件格式
        supported_formats = {'.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac'}
        if file_path.suffix.lower() not in supported_formats:
            raise ValueError(f"不支持的音频格式: {file_path.suffix}. 支持的格式: {supported_formats}")

        with open(file_path, "rb") as audio_file:
            audio_data = audio_file.read()

        # 检查文件大小 (OpenRouter通常有文件大小限制)
        file_size_mb = len(audio_data) / (1024 * 1024)
        if file_size_mb > 25:  # 假设限制为25MB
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
            model: 使用的模型，默认为whisper-1
            language: 音频语言代码 (如 'zh', 'en')
            prompt: 提示文本，帮助模型更好地识别

        Returns:
            包含转录结果的字典
        """
        try:
            # 编码音频文件
            audio_base64 = self.encode_audio_file(audio_path)

            # 构建请求数据
            request_data = {
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "请将这段音频转换为文本。"
                            },
                            {
                                "type": "audio",
                                "audio": {
                                    "data": audio_base64,
                                    "format": Path(audio_path).suffix[1:]  # 去掉点号
                                }
                            }
                        ]
                    }
                ]
            }

            # 添加可选参数
            if language:
                request_data["language"] = language
            if prompt:
                request_data["prompt"] = prompt

            # 发送API请求
            response = requests.post(
                url=self.base_url,
                headers=self.headers,
                data=json.dumps(request_data),
                timeout=120  # 音频处理可能需要较长时间
            )

            response.raise_for_status()
            result = response.json()

            # 提取转录结果
            if 'choices' in result and len(result['choices']) > 0:
                transcribed_text = result['choices'][0]['message']['content']

                return {
                    "success": True,
                    "text": transcribed_text,
                    "audio_file": str(audio_path),
                    "model": model,
                    "raw_response": result
                }
            else:
                return {
                    "success": False,
                    "error": "API响应中没有找到转录结果",
                    "raw_response": result
                }

        except FileNotFoundError as e:
            return {
                "success": False,
                "error": f"文件错误: {str(e)}"
            }
        except ValueError as e:
            return {
                "success": False,
                "error": f"参数错误: {str(e)}"
            }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "error": f"网络请求错误: {str(e)}"
            }
        except json.JSONDecodeError as e:
            return {
                "success": False,
                "error": f"JSON解析错误: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"未知错误: {str(e)}"
            }

    def transcribe_with_reasoning(
        self,
        audio_path: Union[str, Path],
        model: str = "google/gemini-3-flash-preview",
        custom_instructions: Optional[str] = None
    ) -> dict:
        """
        使用推理功能进行音频转文本，类似于你提供的示例代码

        Args:
            audio_path: 音频文件路径
            model: 使用的模型
            custom_instructions: 自定义指令

        Returns:
            包含转录结果和推理过程的字典
        """
        try:
            audio_base64 = self.encode_audio_file(audio_path)

            instructions = custom_instructions or "请仔细听这段音频，准确转录为文本。如果有多个说话者，请标明。"

            # 第一次API调用，启用推理
            request_data = {
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": instructions
                            },
                            {
                                "type": "audio",
                                "audio": {
                                    "data": audio_base64,
                                    "format": Path(audio_path).suffix[1:]
                                }
                            }
                        ]
                    }
                ],
                "reasoning": {"enabled": True}
            }

            response = requests.post(
                url=self.base_url,
                headers=self.headers,
                data=json.dumps(request_data),
                timeout=120
            )

            response.raise_for_status()
            result = response.json()

            if 'choices' in result and len(result['choices']) > 0:
                message = result['choices'][0]['message']

                return {
                    "success": True,
                    "text": message.get('content'),
                    "reasoning_details": message.get('reasoning_details'),
                    "audio_file": str(audio_path),
                    "model": model,
                    "raw_response": result
                }
            else:
                return {
                    "success": False,
                    "error": "API响应中没有找到转录结果",
                    "raw_response": result
                }

        except Exception as e:
            return {
                "success": False,
                "error": f"转录失败: {str(e)}"
            }


def main():
    """示例用法"""
    # 从环境变量获取API密钥
    api_key = os.getenv('OPENROUTER_API_KEY')
    if not api_key:
        print("错误: 请设置OPENROUTER_API_KEY环境变量")
        return

    # 创建转换器实例
    converter = AudioToTextConverter(api_key)

    # 示例1: 基本音频转文本
    audio_file = "example_audio.mp3"  # 替换为实际的音频文件路径

    if os.path.exists(audio_file):
        print("正在转录音频...")
        result = converter.transcribe_audio(audio_file, language="zh")

        if result["success"]:
            print(f"转录成功!")
            print(f"文本内容: {result['text']}")
        else:
            print(f"转录失败: {result['error']}")

        # 示例2: 使用推理功能
        print("\n使用推理功能转录...")
        reasoning_result = converter.transcribe_with_reasoning(
            audio_file,
            custom_instructions="请转录这段音频，并标注说话者的情绪和语调"
        )

        if reasoning_result["success"]:
            print(f"转录文本: {reasoning_result['text']}")
            if reasoning_result.get('reasoning_details'):
                print(f"推理过程: {reasoning_result['reasoning_details']}")
    else:
        print(f"音频文件不存在: {audio_file}")
        print("请将音频文件放在当前目录或修改文件路径")


if __name__ == "__main__":
    main()