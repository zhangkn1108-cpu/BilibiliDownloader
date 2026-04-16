import whisper
from pathlib import Path
from typing import Optional, Union
import time

class LocalWhisperAudioToTextConverter:
    """本地Whisper音频转文本转换器"""

    def __init__(self, model_size: str = "base"):
        """
        初始化转换器并加载Whisper模型。

        Args:
            model_size: 要使用的Whisper模型大小（例如："tiny"、"base"、"small"、"medium"、"large"）。
                        "base"是默认值，通常提供一个很好的平衡。
        """
        self.model_size = model_size
        print(f"正在加载本地Whisper模型 '{self.model_size}'，这可能需要一些时间...")
        self.model = whisper.load_model(self.model_size)
        print(f"Whisper模型 '{self.model_size}' 加载完成。")

    def transcribe_audio(
        self,
        audio_path: Union[str, Path],
        language: Optional[str] = None,
        prompt: Optional[str] = None
    ) -> dict:
        """
        使用本地Whisper模型将音频转换为文本。

        Args:
            audio_path: 音频文件路径。
            language: 音频语言代码（例如："zh"、"en"）。如果提供，将提高转录准确性。
            prompt: 提示文本，可用于指导转录模型的上下文或口音。

        Returns:
            包含转录结果的字典。
        """
        try:
            audio_path = Path(audio_path)

            if not audio_path.exists():
                raise FileNotFoundError(f"音频文件不存在: {audio_path}")

            file_size_mb = audio_path.stat().st_size / (1024 * 1024)
            print(f"正在使用Whisper转录音频: {audio_path.name} ({file_size_mb:.2f}MB)")

            start_time = time.time()
            # 执行转录
            result = self.model.transcribe(
                str(audio_path),
                language=language,
                initial_prompt=prompt,
                fp16=False # 禁用fp16以避免在某些CPU上出现错误，如果需要GPU加速可改为True
            )
            end_time = time.time()
            transcription_time = end_time - start_time

            transcribed_text = result["text"].strip()

            print(f"转录完成，耗时 {transcription_time:.2f} 秒。")

            return {
                "success": True,
                "text": transcribed_text,
                "model_used": f"local_whisper_{self.model_size}",
                "file_name": audio_path.name,
                "file_size_mb": file_size_mb,
                "transcription_time_sec": transcription_time
            }

        except Exception as e:
            error_msg = f"本地Whisper转录过程出错: {str(e)}"
            print(f"错误: {error_msg}")
            return {
                "success": False,
                "error": error_msg,
                "file_name": audio_path.name if 'audio_path' in locals() else "unknown"
            }

# 为了保持兼容性，提供别名
# 注意：如果您在 app.py 中直接引用 OpenRouterAudioToTextConverter，请确保更新为 LocalWhisperAudioToTextConverter
# 或者在 app.py 中根据某种配置选择实例化哪个类。
# 在当前的bilibili_downloader架构中，可能需要修改 app.py 以显式地选择使用此本地转换器。
