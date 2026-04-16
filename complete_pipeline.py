"""
完整的bilibili视频处理管道
从视频链接到文档生成并上传Google云盘的完整流程
"""

import os
import json
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
import traceback

from google_drive_uploader import GoogleDriveUploader
from audio_extractor import AudioExtractor
from enhanced_audio_to_text import EnhancedAudioToTextConverter
from fixed_openrouter_audio import FixedOpenRouterAudioConverter
from local_whisper_audio_to_text import LocalWhisperAudioToTextConverter
from document_generator import DocumentGenerator


class BilibiliCompletePipeline:
    """bilibili视频处理完整管道"""

    def __init__(
        self,
        openrouter_api_key: Optional[str] = None, # Make optional
        download_dir: str = "downloads",
        documents_dir: str = "documents",
        results_dir: str = "results",
        use_local_whisper: bool = True, # New parameter
        whisper_model_size: str = "base" # New parameter for whisper model size
    ):
        """
        初始化管道

        Args:
            openrouter_api_key: OpenRouter API密钥。如果 use_local_whisper 为 True，则可以为 None。
            download_dir: 下载目录
            documents_dir: 文档生成目录
            results_dir: 结果保存目录
            use_local_whisper: 是否使用本地Whisper模型进行音频转文字。
            whisper_model_size: 本地Whisper模型的大小（例如："tiny"、"base"、"small"、"medium"、"large"）。
        """
        self.openrouter_api_key = openrouter_api_key
        self.download_dir = Path(download_dir)
        self.documents_dir = Path(documents_dir)
        self.results_dir = Path(results_dir)

        # 创建目录
        self.download_dir.mkdir(exist_ok=True)
        self.documents_dir.mkdir(exist_ok=True)
        self.results_dir.mkdir(exist_ok=True)

        # 初始化组件
        self.drive_uploader = GoogleDriveUploader()
        self.audio_extractor = AudioExtractor()

        if use_local_whisper:
            self.audio_to_text = LocalWhisperAudioToTextConverter(model_size=whisper_model_size)
            print(f"正在使用本地Whisper模型进行音频转文字 (模型大小: {whisper_model_size})。")
        else:
            if not openrouter_api_key:
                raise ValueError("未提供OpenRouter API密钥。请提供API密钥或设置 use_local_whisper 为 True。")
            self.audio_to_text = FixedOpenRouterAudioConverter(openrouter_api_key)
            print("正在使用OpenRouter API进行音频转文字。")

        self.document_generator = DocumentGenerator(str(self.documents_dir))

    def process_video_complete(
        self,
        video_url: str,
        document_formats: Optional[List[str]] = None,
        upload_to_drive: bool = True,
        language: str = "zh",
        audio_quality: str = "192",
        keep_intermediate_files: bool = False
    ) -> Dict[str, Any]:
        """
        处理视频的完整流程

        Args:
            video_url: bilibili视频URL
            document_formats: 文档格式列表 ['txt', 'docx', 'pdf', 'json']
            upload_to_drive: 是否上传到Google云盘
            language: 语言 ('zh', 'en', None)
            audio_quality: 音频质量
            keep_intermediate_files: 是否保留中间文件

        Returns:
            处理结果
        """
        if document_formats is None:
            document_formats = ['txt', 'docx']

        result = {
            "success": False,
            "video_url": video_url,
            "steps": {
                "download_audio": {"status": "pending"},
                "transcribe_audio": {"status": "pending"},
                "generate_documents": {"status": "pending"},
                "upload_to_drive": {"status": "pending"}
            },
            "files": {
                "audio_file": None,
                "documents": [],
                "drive_files": []
            },
            "errors": []
        }

        intermediate_files = []

        try:
            # 步骤1: 下载音频
            result["steps"]["download_audio"]["status"] = "running"

            audio_result = self.audio_extractor.download_audio_directly(
                video_url,
                str(self.download_dir),
                format="mp3",
                quality=audio_quality
            )

            if not audio_result.get("success"):
                result["steps"]["download_audio"]["status"] = "failed"
                result["steps"]["download_audio"]["error"] = audio_result.get("error")
                result["errors"].append(f"音频下载失败: {audio_result.get('error')}")
                return result

            audio_file = audio_result.get("audio_path")
            intermediate_files.append(audio_file)
            result["files"]["audio_file"] = audio_file
            result["steps"]["download_audio"]["status"] = "completed"
            result["steps"]["download_audio"]["file"] = Path(audio_file).name

            # 步骤2: 音频转文字
            result["steps"]["transcribe_audio"]["status"] = "running"

            # 使用增强版转录器，支持大文件自动分割
            transcribe_result = self.audio_to_text.transcribe_audio(
                audio_file,
                language=language
            )

            if not transcribe_result.get("success"):
                result["steps"]["transcribe_audio"]["status"] = "failed"
                result["steps"]["transcribe_audio"]["error"] = transcribe_result.get("error")
                result["errors"].append(f"音频转文字失败: {transcribe_result.get('error')}")
                return result

            transcript_text = transcribe_result.get("text", "")
            result["steps"]["transcribe_audio"]["status"] = "completed"
            result["steps"]["transcribe_audio"]["text_length"] = len(transcript_text)
            result["steps"]["transcribe_audio"]["model_used"] = transcribe_result.get("model")
            result["steps"]["transcribe_audio"]["file_size_mb"] = transcribe_result.get("file_size_mb")
            result["steps"]["transcribe_audio"]["segments_processed"] = transcribe_result.get("segments_processed", 1)

            # 如果有失败的片段，记录警告
            failed_segments = transcribe_result.get("failed_segments", [])
            if failed_segments:
                result["steps"]["transcribe_audio"]["warnings"] = f"部分片段转录失败: {len(failed_segments)} 个片段"

            # 获取视频标题（尝试从文件名提取）
            video_title = Path(audio_file).stem
            if "_" in video_title:
                # 移除时间戳后缀
                video_title = "_".join(video_title.split("_")[:-1])

            # 步骤3: 生成文档
            result["steps"]["generate_documents"]["status"] = "running"
            documents_generated = []

            metadata = {
                "source_file": Path(audio_file).name,
                "file_size_mb": round(Path(audio_file).stat().st_size / (1024 * 1024), 2),
                "model_used": transcribe_result.get("model_used"),
                "video_url": video_url,
                "language": language,
                "audio_quality": audio_quality
            }

            for doc_format in document_formats:
                try:
                    doc_result = self.document_generator.generate_document(
                        transcript_text,
                        title=video_title,
                        format=doc_format,
                        metadata=metadata
                    )

                    if doc_result.get("success"):
                        documents_generated.append(doc_result)
                        intermediate_files.append(doc_result["file_path"])
                    else:
                        result["errors"].append(f"生成{doc_format.upper()}文档失败: {doc_result.get('error')}")

                except Exception as e:
                    result["errors"].append(f"生成{doc_format.upper()}文档异常: {str(e)}")

            result["files"]["documents"] = documents_generated
            result["steps"]["generate_documents"]["status"] = "completed"
            result["steps"]["generate_documents"]["count"] = len(documents_generated)

            # 步骤4: 上传到Google云盘
            if upload_to_drive and documents_generated:
                result["steps"]["upload_to_drive"]["status"] = "running"
                uploaded_files = []
                upload_errors = []

                for doc_info in documents_generated:
                    try:
                        upload_result = self.drive_uploader.upload_file(doc_info["file_path"])

                        if upload_result.get("success"):
                            uploaded_files.append({
                                "filename": upload_result.get("file_name"),
                                "format": doc_info["format"],
                                "size_bytes": doc_info["size_bytes"]
                            })
                        else:
                            if 'auth_required' in upload_result.get('error', ''):
                                result["steps"]["upload_to_drive"]["auth_required"] = True
                                result["steps"]["upload_to_drive"]["auth_url"] = upload_result.get('auth_url')
                                upload_errors.append("需要Google Drive认证")
                            else:
                                upload_errors.append(f"{doc_info['filename']}: {upload_result.get('error')}")

                    except Exception as e:
                        upload_errors.append(f"{doc_info['filename']}: {str(e)}")

                result["files"]["drive_files"] = uploaded_files
                result["steps"]["upload_to_drive"]["status"] = "completed" if uploaded_files else "failed"
                result["steps"]["upload_to_drive"]["uploaded_count"] = len(uploaded_files)

                if upload_errors:
                    result["errors"].extend(upload_errors)

            # 清理中间文件
            if not keep_intermediate_files:
                self._cleanup_files([audio_file])

            # 保存结果到文件
            self._save_result_summary(result, video_title)

            result["success"] = True
            return result

        except Exception as e:
            result["errors"].append(f"处理过程异常: {str(e)}")
            result["traceback"] = traceback.format_exc()

            # 清理中间文件
            if not keep_intermediate_files:
                self._cleanup_files(intermediate_files)

            return result

    def _cleanup_files(self, file_paths: List[str]):
        """
        清理文件

        Args:
            file_paths: 要删除的文件路径列表
        """
        for file_path in file_paths:
            try:
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f"清理文件失败 {file_path}: {e}")

    def _save_result_summary(self, result: Dict[str, Any], title: str):
        """
        保存结果摘要

        Args:
            result: 处理结果
            title: 视频标题
        """
        try:
            from datetime import datetime

            summary = {
                "title": title,
                "processed_at": datetime.now().isoformat(),
                "success": result["success"],
                "video_url": result["video_url"],
                "steps_summary": {
                    step: info.get("status", "unknown")
                    for step, info in result["steps"].items()
                },
                "files_generated": len(result["files"]["documents"]),
                "files_uploaded": len(result["files"]["drive_files"]),
                "errors_count": len(result["errors"])
            }

            summary_file = self.results_dir / f"summary_{title}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)

        except Exception as e:
            print(f"保存结果摘要失败: {e}")


    def _save_result_summary(self, result: Dict[str, Any], title: str):
        """
        保存结果摘要

        Args:
            result: 处理结果
            title: 视频标题
        """
        try:
            from datetime import datetime

            summary = {
                "title": title,
                "processed_at": datetime.now().isoformat(),
                "success": result["success"],
                "video_url": result["video_url"],
                "steps_summary": {
                    step: info.get("status", "unknown")
                    for step, info in result["steps"].items()
                },
                "files_generated": len(result["files"]["documents"]),
                "files_uploaded": len(result["files"]["drive_files"]),
                "errors_count": len(result["errors"])
            }

            summary_file = self.results_dir / f"summary_{title}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)

        except Exception as e:
            print(f"保存结果摘要失败: {e}")

    def transcribe_audio_file(
        self,
        audio_path: Union[str, Path],
        language: str = "zh",
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        将本地音频文件转录为文本。

        Args:
            audio_path: 音频文件的本地路径。
            language: 音频的语言。
            progress_callback: 进度回调函数。

        Returns:
            转录结果字典。
        """
        try:
            print(f"开始转录本地音频文件: {audio_path}")
            transcribe_result = self.audio_to_text.transcribe_audio(
                audio_path,
                language=language,
                progress_callback=progress_callback
            )
            if transcribe_result.get("success"):
                return {"success": True, "text": transcribe_result["text"], "model_used": transcribe_result.get("model")}
            else:
                return {"success": False, "error": transcribe_result.get("error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def transcribe_audio_url(
        self,
        audio_url: str,
        language: str = "zh",
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        从URL下载音频并转录。

        Args:
            audio_url: 音频的URL。
            language: 音频的语言。
            progress_callback: 进度回调函数。

        Returns:
            转录结果字典。
        """
        temp_audio_file = None
        try:
            print(f"开始从URL下载和转录音频: {audio_url}")
            # 使用audio_extractor下载音频
            audio_result = self.audio_extractor.download_audio_directly(
                audio_url,
                str(self.download_dir),
                format="mp3", # 默认为mp3
                quality="192" # 默认质量
            )

            if not audio_result.get("success"):
                return {"success": False, "error": audio_result.get("error")}

            temp_audio_file = audio_result["audio_path"]
            return self.transcribe_audio_file(temp_audio_file, language, progress_callback)
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            # 清理临时文件
            if temp_audio_file and os.path.exists(temp_audio_file):
                os.remove(temp_audio_file)
                print(f"已删除临时音频文件: {temp_audio_file}")

    def get_supported_formats(self) -> Dict[str, bool]:
        """
        获取支持的文档格式

        Returns:
            格式支持状态
        """
        return self.document_generator.get_supported_formats()

    def check_dependencies(self) -> Dict[str, Any]:
        """
        检查依赖状态

        Returns:
            依赖检查结果
        """
        dependencies = {
            "openrouter_api_key": bool(self.openrouter_api_key),
            "google_drive": False,
            "supported_formats": self.get_supported_formats()
        }

        # 检查Google Drive认证状态
        try:
            auth_result = self.drive_uploader.authenticate()
            dependencies["google_drive"] = not auth_result.get('auth_required', True)
        except Exception as e:
            dependencies["google_drive_error"] = str(e)

        return dependencies