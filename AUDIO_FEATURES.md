# 音频提取功能说明

## 新增功能

本次更新为Bilibili视频下载器新增了强大的音频提取和处理功能：

### 1. 视频转音频
- 下载视频后自动提取音频文件
- 支持多种音频格式：MP3、AAC、WAV、M4A、OGG、FLAC
- 可选择音频质量：128k、192k、256k、320k

### 2. 直接音频下载
- 无需下载完整视频，直接提取音频
- 使用yt-dlp的最佳音频流
- 自动格式转换

### 3. Google云盘集成
- 音频文件自动上传到Google云盘
- 支持视频和音频文件同时上传
- OAuth 2.0安全认证

## 使用方法

### 前端界面操作

1. **音频提取选项**
   - 勾选"提取音频文件"复选框
   - 选择音频格式和质量
   - 点击"下载视频"会同时下载视频和提取音频

2. **仅下载音频**
   - 配置音频格式和质量
   - 点击"仅下载音频"按钮
   - 直接获取音频文件，无需下载视频

3. **Google云盘上传**
   - 勾选"自动上传到Google云盘"
   - 首次使用需要进行OAuth认证
   - 支持音频和视频文件自动上传

### API接口

#### 1. 下载视频（支持音频提取）
```
POST /api/download
Content-Type: application/json

{
    "url": "视频链接",
    "format_id": "视频格式ID",
    "upload_to_drive": true/false,
    "extract_audio": true/false,
    "audio_format": "mp3",
    "audio_quality": "192"
}
```

#### 2. 仅下载音频
```
POST /api/download-audio
Content-Type: application/json

{
    "url": "视频链接",
    "audio_format": "mp3",
    "audio_quality": "192",
    "upload_to_drive": true/false
}
```

## 技术实现

### 音频提取模块 (audio_extractor.py)
- **AudioExtractor类**：处理音频提取和下载
- **extract_audio_from_video()**：从视频文件提取音频
- **download_audio_directly()**：直接下载音频
- **支持的格式**：MP3、AAC、WAV、M4A、OGG、FLAC

### Google云盘上传 (google_drive_uploader.py)
- 新增音频文件MIME类型支持
- 支持音频文件上传
- 断点续传功能

### 依赖要求
- **ffmpeg**：用于音频格式转换（从视频提取音频时需要）
- **yt-dlp**：用于直接下载音频流
- **mutagen**：用于读取音频文件元数据
- **Google API库**：用于云盘上传

## 工作流程

### 标准流程（下载视频+提取音频+上传云盘）
1. 用户输入视频链接
2. 获取视频信息和可用格式
3. 用户选择视频格式和音频选项
4. 下载指定格式的视频
5. 使用ffmpeg提取音频（如果选择了音频提取）
6. 上传视频和音频文件到Google云盘（如果选择了上传）

### 音频优先流程（仅下载音频+上传云盘）
1. 用户输入视频链接
2. 配置音频格式和质量
3. 使用yt-dlp直接下载最佳音频流
4. 转换为指定格式（如需要）
5. 上传音频文件到Google云盘（如果选择了上传）

## 错误处理

- **ffmpeg未安装**：提示用户安装ffmpeg
- **音频提取失败**：仍会尝试上传原视频文件
- **Google云盘认证失败**：提供重新认证选项
- **格式不支持**：提供清晰的错误消息

## 性能优化

- 直接音频下载避免了不必要的视频下载
- 并发上传多个文件到云盘
- 智能文件命名和去重
- 渐进式用户界面更新

## 安全考虑

- Google OAuth 2.0安全认证
- 本地凭据安全存储
- 文件名安全清理
- 错误信息不暴露敏感数据