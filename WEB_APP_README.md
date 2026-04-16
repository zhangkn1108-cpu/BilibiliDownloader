# 集成Web应用 - Bilibili下载器 + 音频转文本

这是一个集成了Bilibili视频下载和AI音频转文本功能的Web应用。

## 🌟 功能特性

### Bilibili视频下载器
- 📹 支持Bilibili视频下载
- 🎵 支持音频提取
- ☁️ Google云盘自动上传
- 📊 多格式支持

### AI音频转文本
- 🎤 支持多种音频格式 (MP3, WAV, M4A, OGG, FLAC, AAC)
- 🎬 支持从视频提取音频转录
- ✂️ 大文件自动分割处理
- 🌍 多语言支持
- 📊 详细统计报告
- 💾 结果下载 (TXT/JSON)

## 🚀 快速启动

### 1. 环境准备

```bash
# 安装Python依赖
pip install flask flask-cors requests pathlib

# 设置音频转文本API密钥 (可选)
export OPENROUTER_API_KEY="your-openrouter-api-key"

# 安装FFmpeg (推荐，用于高级音频处理)
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows: 下载并安装 https://ffmpeg.org/
```

### 2. 启动应用

```bash
# 使用启动脚本 (推荐)
python run_web_app.py

# 或直接启动Flask应用
```

### 3. 访问应用

- **主页**: http://localhost:5000/
- **Bilibili下载器**: http://localhost:5000/
- **音频转文本**: http://localhost:5000/audio-to-text

## 📁 项目结构

```
bilibili_downloader/
├── run_web_app.py              # 🚀 启动脚本
├── web_audio_to_text.py        # 🌐 Flask Web应用
├── audio_to_text.py            # 🎤 音频转文本核心模块
├── audio_processor.py          # 🎵 音频处理工具
├── complete_audio_to_text_example.py  # 📋 完整处理管道
├── templates/
│   ├── index.html              # 🏠 主页 (Bilibili下载器)
│   └── audio_to_text.html      # 🎤 音频转文本页面
├── uploads/                    # 📁 上传文件目录
├── results/                    # 📁 处理结果目录
└── WEB_APP_README.md          # 📖 本文件
```

## 🎯 使用说明

### Bilibili下载器使用

1. 访问主页 http://localhost:5000/
2. 输入Bilibili视频链接
3. 选择清晰度和格式
4. 点击下载

### 音频转文本使用

1. 访问 http://localhost:5000/audio-to-text
2. 上传音频或视频文件 (拖拽或点击选择)
3. 配置转录选项:
   - **语言**: 自动检测或指定语言
   - **AI模型**: Whisper 或 Gemini
   - **分段长度**: 大文件分割的片段长度
4. 点击"开始转录"
5. 等待处理完成
6. 查看结果并下载文件

## ⚙️ 配置选项

### 环境变量

- `OPENROUTER_API_KEY`: OpenRouter API密钥 (音频转文本必需)

### 支持的文件格式

**音频格式**:
- MP3, WAV, M4A, OGG, FLAC, AAC

**视频格式**:
- MP4, WebM, AVI, MOV, MKV

### API模型选择

- **OpenAI Whisper**: 推荐，准确度高，支持多语言
- **Google Gemini**: 支持推理功能，可提供更详细的分析

## 🔧 API接口

### 音频转文本API

- `POST /api/upload` - 上传音频文件
- `GET /api/status/<task_id>` - 查询处理状态
- `GET /api/result/<task_id>` - 获取转录结果
- `GET /api/download/<task_id>/<type>` - 下载结果文件
- `GET /api/config` - 获取配置信息

### 请求示例

```javascript
// 上传文件
const formData = new FormData();
formData.append('file', audioFile);
formData.append('language', 'zh');
formData.append('model', 'openai/whisper-1');

fetch('/api/upload', {
    method: 'POST',
    body: formData
});
```

## 🚨 故障排除

### 常见问题

1. **"未设置OPENROUTER_API_KEY"**
   ```bash
   export OPENROUTER_API_KEY="your-api-key"
   ```

2. **"需要安装ffmpeg"**
   - 安装FFmpeg或仅使用WAV格式文件

3. **"文件太大"**
   - 使用分段功能自动处理大文件
   - 调整分段长度设置

4. **"转录结果不准确"**
   - 尝试不同的AI模型
   - 确保音频质量清晰
   - 选择正确的语言

5. **"上传失败"**
   - 检查文件格式是否支持
   - 确保文件小于100MB
   - 检查网络连接

### 日志查看

启动时会显示详细的检查信息，包括：
- 依赖项检查结果
- API密钥状态
- FFmpeg安装状态
- 功能可用性总结

## 🔒 安全注意事项

1. **API密钥保护**: 不要在客户端暴露API密钥
2. **文件验证**: 应用会验证上传文件的类型和大小
3. **临时文件**: 上传的文件会存储在本地，请定期清理
4. **网络访问**: 默认监听所有接口，生产环境请修改为合适的主机地址

## 📈 性能优化

1. **大文件处理**: 自动分割成小段处理，避免内存不足
2. **并行处理**: 使用线程池处理多个音频段
3. **缓存机制**: 避免重复处理相同文件
4. **进度显示**: 实时显示处理进度

## 🤝 贡献

欢迎提交Issue和Pull Request来改进这个项目！

## 📄 许可证

基于原有项目许可证，请遵循相应的使用条款。

## 🆘 获取帮助

如果遇到问题：

1. 查看控制台输出的错误信息
2. 检查浏览器开发者工具的网络请求
3. 确认所有依赖项已正确安装
4. 验证API密钥设置正确

---

🎉 享受使用集成Web应用的便利！