#!/usr/bin/env python3
"""
Fixed audio converter that properly detects audio format
"""

import base64
import json
import time
from pathlib import Path
from typing import Optional, Union
import urllib.request
import urllib.error


class FixedFormatAudioConverter:
    """Fixed audio converter with proper format detection"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"

    def detect_audio_format(self, file_path: Path) -> str:
        """Detect audio format from file extension"""
        extension = file_path.suffix.lower()

        format_map = {
            '.mp3': 'mp3',
            '.wav': 'wav',
            '.m4a': 'm4a',
            '.aac': 'aac',
            '.flac': 'flac',
            '.ogg': 'ogg'
        }

        return format_map.get(extension, 'm4a')  # Default to m4a

    def encode_audio_file(self, file_path: Union[str, Path]) -> tuple[str, str]:
        """Encode audio file and return base64 data and format"""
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
        model: str = "openai/gpt-4o-audio-preview",
        language: Optional[str] = None
    ) -> dict:
        """Convert audio to text with proper format detection"""
        try:
            audio_path = Path(audio_path)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"正在转录音频: {audio_path.name} ({file_size_mb:.2f}MB)")

            # Encode audio file and detect format
            audio_base64, audio_format = self.encode_audio_file(audio_path)

            print(f"检测到音频格式: {audio_format}")

            # Build correct request format
            prompt = "请将这段音频转录成文本。只输出转录的文字内容，不要添加任何其他说明。"
            if language == 'zh':
                prompt = "请将这段中文音频转录成文本。只输出转录的文字内容，不要添加任何其他说明。"
            elif language == 'en':
                prompt = "Please transcribe this English audio to text. Only output the transcribed text content without any additional explanation."

            request_data = {
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "input_audio",
                                "input_audio": {
                                    "data": audio_base64,
                                    "format": audio_format  # Use detected format
                                }
                            }
                        ]
                    }
                ],
                "max_tokens": 1000,
                "temperature": 0.0
            }

            print(f"使用模型: {model}")
            print(f"音频格式: {audio_format}")
            print("正在发送API请求...")

            # Create request
            json_data = json.dumps(request_data).encode('utf-8')

            req = urllib.request.Request(self.base_url)
            req.add_header("Authorization", f"Bearer {self.api_key}")
            req.add_header("Content-Type", "application/json")
            req.data = json_data

            # Make request
            with urllib.request.urlopen(req, timeout=120) as response:
                if response.getcode() == 200:
                    result = json.loads(response.read().decode())

                    try:
                        text = result["choices"][0]["message"]["content"].strip()
                        return {
                            "success": True,
                            "text": text,
                            "model_used": model,
                            "audio_format": audio_format,
                            "file_name": audio_path.name,
                            "file_size_mb": file_size_mb
                        }
                    except (KeyError, IndexError) as e:
                        return {
                            "success": False,
                            "error": f"解析API响应失败: {str(e)}",
                            "response": str(result)[:500],
                            "file_name": audio_path.name
                        }

        except urllib.error.HTTPError as e:
            error_data = e.read().decode()
            return {
                "success": False,
                "error": f"API请求失败 (状态码: {e.code}): {error_data}",
                "status_code": e.code,
                "file_name": audio_path.name if 'audio_path' in locals() else "unknown"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"转录过程出错: {str(e)}",
                "file_name": audio_path.name if 'audio_path' in locals() else "unknown"
            }


def test_single_segment():
    """Test transcription with a single segment"""
    api_key = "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"
    converter = FixedFormatAudioConverter(api_key)

    # Find a test audio file (M4A preferred, WAV as fallback)
    import glob
    audio_files = glob.glob("./results/**/segments/*.m4a", recursive=True)
    if not audio_files:
        audio_files = glob.glob("./results/**/segments/*.wav", recursive=True)

    if not audio_files:
        print("❌ 未找到M4A或WAV文件进行测试")
        return

    test_file = audio_files[0]
    print(f"🧪 测试文件: {test_file}")

    result = converter.transcribe_audio(test_file, language='zh')

    if result['success']:
        print("🎉 转录成功!")
        print(f"结果: {result['text'][:100]}...")
    else:
        print(f"❌ 转录失败: {result['error']}")

    return result


if __name__ == "__main__":
    test_single_segment()