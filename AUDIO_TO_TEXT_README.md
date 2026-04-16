# 音频转文本工具

基于你提供的 OpenRouter API 示例代码创建的完整音频转文本解决方案。

## 功能特性

- 🎵 支持多种音频格式 (MP3, WAV, M4A, OGG, FLAC, AAC)
- 🎬 支持从视频提取音频并转录
- ✂️ 大文件自动分割处理
- 🧠 支持推理功能 (类似原始示例)
- 🌍 多语言支持
- 📊 详细的处理报告和统计

## 文件说明

- `audio_to_text.py` - 核心音频转文本API调用类
- `audio_processor.py` - 音频文件处理工具类
- `complete_audio_to_text_example.py` - 完整的使用示例和命令行工具

## 环境准备

### 1. 安装Python依赖
```bash
pip install requests
```

### 2. 安装FFmpeg (可选，用于音频处理)
- **Windows**: 下载 https://ffmpeg.org/download.html
- **Ubuntu/Debian**: `sudo apt install ffmpeg`
- **macOS**: `brew install ffmpeg`

### 3. 设置API密钥
```bash
export OPENROUTER_API_KEY="your-openrouter-api-key"
```

## 基本使用

### 1. 简单的音频转文本
```python
from audio_to_text import AudioToTextConverter

converter = AudioToTextConverter("your-api-key")
result = converter.transcribe_audio("audio.mp3", language="zh")

if result["success"]:
    print(f"转录结果: {result['text']}")
else:
    print(f"错误: {result['error']}")
```

### 2. 使用推理功能 (类似原始示例)
```python
result = converter.transcribe_with_reasoning(
    "audio.mp3",
    custom_instructions="请仔细转录这段音频，并标注说话者情绪"
)

if result["success"]:
    print(f"转录: {result['text']}")
    if result.get('reasoning_details'):
        print(f"推理过程: {result['reasoning_details']}")
```

### 3. 命令行使用
```bash
# 基本用法
python complete_audio_to_text_example.py audio.mp3

# 处理视频文件
python complete_audio_to_text_example.py video.mp4 --video

# 指定语言和分段长度
python complete_audio_to_text_example.py audio.wav -l en -s 180

# 完整参数
python complete_audio_to_text_example.py input.mp3 \
  --output results \
  --language zh \
  --model "openai/whisper-1" \
  --segment 300
```

## 高级功能

### 音频预处理
```python
from audio_processor import AudioProcessor

processor = AudioProcessor()

# 获取音频信息
info = processor.get_audio_info("audio.mp3")
print(f"时长: {info['duration']} 秒")

# 格式转换
processor.convert_format("audio.mp3", "audio.wav", "wav", "high")

# 分割长音频
segments = processor.split_audio("long_audio.mp3", "segments/", 300)

# 从视频提取音频
processor.extract_audio_from_video("video.mp4", "audio.wav")
```

### 完整管道处理
```python
from complete_audio_to_text_example import CompleteAudioToTextPipeline

pipeline = CompleteAudioToTextPipeline("your-api-key")

# 处理大音频文件
result = pipeline.process_large_audio_file(
    "big_audio.mp3",
    output_dir="results",
    segment_length=300,
    language="zh"
)

# 处理视频文件
result = pipeline.process_video_audio("video.mp4", "results")
```

## API参考

### AudioToTextConverter

#### `transcribe_audio(audio_path, model, language, prompt)`
- `audio_path`: 音频文件路径
- `model`: AI模型 (默认: "openai/whisper-1")
- `language`: 语言代码 (如: "zh", "en")
- `prompt`: 提示文本

#### `transcribe_with_reasoning(audio_path, model, custom_instructions)`
- 启用推理功能的转录
- `custom_instructions`: 自定义指令

### AudioProcessor

#### `get_audio_info(audio_path)`
- 获取音频文件详细信息

#### `convert_format(input_path, output_path, target_format, quality)`
- 转换音频格式
- `quality`: "low", "medium", "high"

#### `split_audio(input_path, output_dir, segment_length)`
- 分割音频文件

#### `extract_audio_from_video(video_path, output_path, audio_format)`
- 从视频提取音频

## 支持的模型

- `openai/whisper-1` - OpenAI Whisper (推荐)
- `google/gemini-3-flash-preview` - Google Gemini (支持推理)
- 其他 OpenRouter 支持的音频转录模型

## 支持的格式

**音频格式**: MP3, WAV, M4A, OGG, FLAC, AAC
**视频格式**: MP4, WebM, AVI, MOV 等 (需要FFmpeg)

## 错误处理

所有函数都返回统一的结果格式：
```python
{
    "success": bool,
    "text": str,           # 转录文本 (成功时)
    "error": str,         # 错误信息 (失败时)
    "audio_file": str,    # 音频文件路径
    "model": str,         # 使用的模型
    "raw_response": dict  # 原始API响应
}
```

## 限制和注意事项

1. **文件大小**: OpenRouter API 通常限制单次上传 25MB
2. **API配额**: 注意 OpenRouter 的 API 调用限制
3. **处理时间**: 长音频文件会被分割处理，耗时较长
4. **网络依赖**: 需要稳定的网络连接

## 故障排除

### 常见问题

1. **"需要安装ffmpeg"**
   - 安装FFmpeg或仅使用WAV格式文件

2. **"API密钥错误"**
   - 检查OPENROUTER_API_KEY环境变量
   - 验证API密钥有效性

3. **"文件太大"**
   - 使用音频分割功能
   - 压缩音频质量

4. **转录结果不准确**
   - 尝试不同的模型
   - 添加上下文提示
   - 提高音频质量

## 示例输出

转录完成后会生成：
- `filename_transcription.txt` - 可读的文本文件
- `filename_transcription.json` - 详细的JSON报告

JSON报告包含：
- 完整转录文本
- 各分段结果
- 音频信息
- 处理统计

## 许可证

基于原始代码示例创建，请遵循相应的使用条款。