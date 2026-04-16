# Bilibili视频完整处理管道

## 🚀 功能特性

这个完整的处理管道可以实现：

1. **📥 视频下载** - 从Bilibili下载视频并提取音频
2. **🎤 音频转文字** - 使用AI模型将音频转录为文本
3. **📄 文档生成** - 生成多种格式的文档（TXT、DOCX、PDF、JSON）
4. **☁️ 云盘上传** - 自动上传到Google云盘

## 🛠 安装和配置

### 1. 安装依赖

```bash
# 激活虚拟环境
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖包
pip install -r requirements.txt
```

### 2. 配置API密钥

```bash
# 复制配置模板
cp .env.example .env

# 编辑 .env 文件，填入你的API密钥
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

#### 获取OpenRouter API密钥：
1. 访问 [OpenRouter](https://openrouter.ai/)
2. 注册账户并获取API密钥
3. 将密钥填入 `.env` 文件

### 3. 配置Google云盘（可选）

如果需要自动上传到Google云盘：

1. 确保 `credentials.json` 文件已正确配置
2. 首次使用时会自动引导完成OAuth认证

## 🎯 使用方法

### Web界面使用

1. **启动应用**
```bash
python app.py
```

2. **访问完整流程页面**
```
http://localhost:5001/complete
```

3. **输入视频链接并开始处理**
   - 粘贴Bilibili视频链接
   - 选择需要生成的文档格式
   - 点击"开始完整处理"

### API直接调用

```python
from complete_pipeline import BilibiliCompletePipeline

# 初始化管道
pipeline = BilibiliCompletePipeline(
    openrouter_api_key="your_api_key",
    download_dir="downloads",
    documents_dir="documents"
)

# 处理视频
result = pipeline.process_video_complete(
    video_url="https://www.bilibili.com/video/BV1234567890",
    document_formats=['txt', 'docx', 'pdf'],
    upload_to_drive=True,
    language='zh'
)

if result['success']:
    print("处理成功！")
    print(f"生成文档: {len(result['files']['documents'])} 个")
    print(f"上传文件: {len(result['files']['drive_files'])} 个")
else:
    print(f"处理失败: {result['error']}")
```

## 📋 API接口

### POST /api/process-video-complete

完整的视频处理接口

**请求参数:**
```json
{
    "url": "https://www.bilibili.com/video/BV1234567890",
    "document_formats": ["txt", "docx", "pdf", "json"],
    "upload_to_drive": true,
    "language": "zh",
    "audio_quality": "192",
    "keep_intermediate_files": false
}
```

**响应示例:**
```json
{
    "success": true,
    "video_url": "https://www.bilibili.com/video/BV1234567890",
    "steps": {
        "download_audio": {"status": "completed", "file": "video.mp3"},
        "transcribe_audio": {"status": "completed", "text_length": 1500},
        "generate_documents": {"status": "completed", "count": 3},
        "upload_to_drive": {"status": "completed", "uploaded_count": 3}
    },
    "files": {
        "documents": [
            {
                "format": "txt",
                "filename": "video_20241222_123456.txt",
                "file_path": "/path/to/file.txt",
                "size_bytes": 2048
            }
        ],
        "drive_files": [
            {
                "filename": "video_20241222_123456.txt",
                "format": "txt",
                "size_bytes": 2048
            }
        ]
    },
    "errors": []
}
```

### GET /api/check-pipeline-status

检查系统状态和依赖

**响应示例:**
```json
{
    "pipeline_available": true,
    "dependencies": {
        "openrouter_api_key": true,
        "google_drive": true
    },
    "supported_formats": {
        "txt": true,
        "json": true,
        "docx": true,
        "pdf": true
    }
}
```

## 🔧 支持的文档格式

| 格式 | 扩展名 | 依赖包 | 说明 |
|------|--------|---------|------|
| TXT | .txt | 内置 | 纯文本格式 |
| JSON | .json | 内置 | 结构化数据格式 |
| DOCX | .docx | python-docx | Microsoft Word文档 |
| PDF | .pdf | reportlab | PDF文档 |

## 📁 目录结构

```
bilibili_downloader/
├── complete_pipeline.py      # 完整处理管道
├── document_generator.py     # 文档生成器
├── audio_to_text.py         # 音频转文字
├── google_drive_uploader.py # Google云盘上传
├── audio_extractor.py       # 音频提取
├── app.py                   # Flask Web应用
├── templates/
│   └── complete_pipeline.html # Web界面
├── downloads/               # 下载文件目录
├── documents/              # 生成文档目录
├── results/                # 处理结果目录
├── credentials.json        # Google API凭据
├── .env                   # 环境变量配置
└── requirements.txt       # Python依赖
```

## ⚠️ 注意事项

1. **API密钥安全**: 不要将API密钥提交到版本控制系统
2. **文件大小限制**: 音频文件大小不能超过25MB（OpenRouter限制）
3. **网络连接**: 需要稳定的网络连接来下载视频和调用API
4. **磁盘空间**: 确保有足够的磁盘空间存储临时文件
5. **ffmpeg依赖**: 音频提取需要ffmpeg，确保已正确安装

## 🐛 故障排除

### 常见问题

1. **"OPENROUTER_API_KEY not configured"**
   - 检查 `.env` 文件是否存在
   - 确认API密钥是否正确填写

2. **"python-docx 包未安装"**
   - 运行 `pip install python-docx`

3. **"reportlab 包未安装"**
   - 运行 `pip install reportlab`

4. **Google云盘认证失败**
   - 检查 `credentials.json` 文件
   - 重新完成OAuth认证流程

5. **音频下载失败**
   - 检查视频链接是否有效
   - 确认网络连接正常
   - 某些视频可能需要登录才能访问

### 调试模式

启用详细日志：
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 🔄 更新日志

### v1.0.0 (2024-12-22)
- 🎉 初始版本发布
- ✅ 实现完整的视频到文档处理管道
- ✅ 支持多种文档格式
- ✅ 集成Google云盘自动上传
- ✅ 提供Web界面和API接口

## 📄 许可证

MIT License - 请参考LICENSE文件了解详细信息。

## 🤝 贡献

欢迎提交Issue和Pull Request！

---

**快速开始**: 复制 `.env.example` 到 `.env`，填入API密钥，运行 `python app.py`，访问 `http://localhost:5001/complete` 🚀