"""
文档生成器 - 将转录文本生成为各种格式的文档
支持 TXT, DOCX, PDF 等格式
"""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
import re

try:
    from docx import Document
    from docx.shared import Inches
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.pdfbase import pdfutils
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfbase import pdfmetrics
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False


class DocumentGenerator:
    """文档生成器类"""

    def __init__(self, output_dir: str = "documents"):
        """
        初始化文档生成器

        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def generate_filename(self, title: str, format: str) -> str:
        """
        生成安全的文件名

        Args:
            title: 原始标题
            format: 文件格式

        Returns:
            安全的文件名
        """
        # 清理标题
        safe_title = re.sub(r'[<>:"|?*\\/]', '_', title)
        safe_title = re.sub(r'[_\s]+', '_', safe_title)
        safe_title = safe_title.strip('_. ')

        if len(safe_title) > 100:
            safe_title = safe_title[:100]

        if not safe_title:
            safe_title = "video_transcript"

        # 添加时间戳确保唯一性
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{safe_title}_{timestamp}.{format.lower()}"

        return filename

    def generate_txt(
        self,
        text: str,
        title: str = "Video Transcript",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成TXT文档

        Args:
            text: 转录文本
            title: 文档标题
            metadata: 元数据信息

        Returns:
            生成结果
        """
        try:
            filename = self.generate_filename(title, "txt")
            file_path = self.output_dir / filename

            # 构建文档内容
            content = []
            content.append(f"标题: {title}")
            content.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

            if metadata:
                content.append(f"源文件: {metadata.get('source_file', 'Unknown')}")
                content.append(f"文件大小: {metadata.get('file_size_mb', 'Unknown')} MB")
                if metadata.get('model_used'):
                    content.append(f"转录模型: {metadata.get('model_used')}")

            content.append("=" * 50)
            content.append("")
            content.append(text)

            # 写入文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(content))

            return {
                "success": True,
                "file_path": str(file_path),
                "filename": filename,
                "format": "txt",
                "size_bytes": file_path.stat().st_size
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"生成TXT文档失败: {str(e)}"
            }

    def generate_docx(
        self,
        text: str,
        title: str = "Video Transcript",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成DOCX文档

        Args:
            text: 转录文本
            title: 文档标题
            metadata: 元数据信息

        Returns:
            生成结果
        """
        if not DOCX_AVAILABLE:
            return {
                "success": False,
                "error": "python-docx 包未安装，无法生成DOCX文档"
            }

        try:
            filename = self.generate_filename(title, "docx")
            file_path = self.output_dir / filename

            # 创建文档
            doc = Document()

            # 添加标题
            title_para = doc.add_heading(title, 0)

            # 添加元数据
            info_table = doc.add_table(rows=1, cols=2)
            info_table.style = 'Table Grid'

            # 基本信息
            hdr_cells = info_table.rows[0].cells
            hdr_cells[0].text = '属性'
            hdr_cells[1].text = '值'

            info_data = [
                ('生成时间', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
            ]

            if metadata:
                if metadata.get('source_file'):
                    info_data.append(('源文件', metadata.get('source_file')))
                if metadata.get('file_size_mb'):
                    info_data.append(('文件大小', f"{metadata.get('file_size_mb')} MB"))
                if metadata.get('model_used'):
                    info_data.append(('转录模型', metadata.get('model_used')))

            for key, value in info_data:
                row_cells = info_table.add_row().cells
                row_cells[0].text = key
                row_cells[1].text = str(value)

            # 添加分隔符
            doc.add_paragraph()
            doc.add_heading('转录内容', level=1)

            # 添加主要文本内容
            # 按段落分割文本
            paragraphs = text.split('\n\n')
            for para in paragraphs:
                if para.strip():
                    doc.add_paragraph(para.strip())

            # 保存文档
            doc.save(str(file_path))

            return {
                "success": True,
                "file_path": str(file_path),
                "filename": filename,
                "format": "docx",
                "size_bytes": file_path.stat().st_size
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"生成DOCX文档失败: {str(e)}"
            }

    def generate_pdf(
        self,
        text: str,
        title: str = "Video Transcript",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成PDF文档 (简单版本，不依赖复杂的中文字体)

        Args:
            text: 转录文本
            title: 文档标题
            metadata: 元数据信息

        Returns:
            生成结果
        """
        if not PDF_AVAILABLE:
            return {
                "success": False,
                "error": "reportlab 包未安装，无法生成PDF文档"
            }

        try:
            filename = self.generate_filename(title, "pdf")
            file_path = self.output_dir / filename

            # 创建PDF文档
            doc = SimpleDocTemplate(
                str(file_path),
                pagesize=A4,
                leftMargin=72,
                rightMargin=72,
                topMargin=72,
                bottomMargin=72
            )

            # 构建内容
            story = []
            styles = getSampleStyleSheet()

            # 标题
            title_style = styles['Heading1']
            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 12))

            # 元数据
            normal_style = styles['Normal']
            story.append(Paragraph(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", normal_style))

            if metadata:
                if metadata.get('source_file'):
                    story.append(Paragraph(f"源文件: {metadata.get('source_file')}", normal_style))
                if metadata.get('file_size_mb'):
                    story.append(Paragraph(f"文件大小: {metadata.get('file_size_mb')} MB", normal_style))
                if metadata.get('model_used'):
                    story.append(Paragraph(f"转录模型: {metadata.get('model_used')}", normal_style))

            story.append(Spacer(1, 20))

            # 分隔线
            story.append(Paragraph("转录内容", styles['Heading2']))
            story.append(Spacer(1, 12))

            # 主要文本内容
            # 处理文本，避免中文字符问题
            try:
                # 尝试使用UTF-8编码
                text_lines = text.split('\n')
                for line in text_lines:
                    if line.strip():
                        # 对于可能包含中文的文本，使用简单的处理方式
                        try:
                            para = Paragraph(line.strip(), normal_style)
                            story.append(para)
                        except Exception:
                            # 如果有编码问题，转为ASCII表示
                            ascii_line = line.encode('ascii', 'ignore').decode('ascii')
                            if ascii_line.strip():
                                para = Paragraph(ascii_line.strip(), normal_style)
                                story.append(para)
                        story.append(Spacer(1, 6))
            except Exception:
                # 最后的备用方案：将文本转为ASCII
                ascii_text = text.encode('ascii', 'ignore').decode('ascii')
                story.append(Paragraph(ascii_text, normal_style))

            # 构建PDF
            doc.build(story)

            return {
                "success": True,
                "file_path": str(file_path),
                "filename": filename,
                "format": "pdf",
                "size_bytes": file_path.stat().st_size
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"生成PDF文档失败: {str(e)}"
            }

    def generate_json(
        self,
        text: str,
        title: str = "Video Transcript",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成JSON格式的结构化文档

        Args:
            text: 转录文本
            title: 文档标题
            metadata: 元数据信息

        Returns:
            生成结果
        """
        try:
            filename = self.generate_filename(title, "json")
            file_path = self.output_dir / filename

            # 构建JSON数据
            json_data = {
                "title": title,
                "generated_at": datetime.now().isoformat(),
                "transcript": {
                    "text": text,
                    "word_count": len(text.split()),
                    "char_count": len(text)
                },
                "metadata": metadata or {},
                "format_version": "1.0"
            }

            # 写入JSON文件
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)

            return {
                "success": True,
                "file_path": str(file_path),
                "filename": filename,
                "format": "json",
                "size_bytes": file_path.stat().st_size
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"生成JSON文档失败: {str(e)}"
            }

    def generate_document(
        self,
        text: str,
        title: str = "Video Transcript",
        format: str = "txt",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成指定格式的文档

        Args:
            text: 转录文本
            title: 文档标题
            format: 文档格式 (txt, docx, pdf, json)
            metadata: 元数据信息

        Returns:
            生成结果
        """
        format = format.lower()

        if format == "txt":
            return self.generate_txt(text, title, metadata)
        elif format == "docx":
            return self.generate_docx(text, title, metadata)
        elif format == "pdf":
            return self.generate_pdf(text, title, metadata)
        elif format == "json":
            return self.generate_json(text, title, metadata)
        else:
            return {
                "success": False,
                "error": f"不支持的文档格式: {format}"
            }

    def get_supported_formats(self) -> Dict[str, bool]:
        """
        获取支持的文档格式

        Returns:
            格式支持状态
        """
        return {
            "txt": True,
            "json": True,
            "docx": DOCX_AVAILABLE,
            "pdf": PDF_AVAILABLE
        }