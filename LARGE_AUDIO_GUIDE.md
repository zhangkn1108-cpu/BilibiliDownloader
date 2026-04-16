# 大音频文件处理指南

## 问题描述

当下载的bilibili音频文件过大时，可能会遇到以下问题：
- API有25MB文件大小限制
- 内存不足导致处理失败
- 处理时间过长没有进度反馈
- 临时文件清理不当

## 解决方案

我已为你的项目创建了增强的音频处理工具，可以自动处理大音频文件。

### 新增文件

1. **improved_audio_processor.py** - 改进的音频处理器
   - 添加了系统资源检查
   - 改进了错误处理
   - 支持进度回调
   - 优化了内存使用

2. **enhanced_complete_audio_to_text.py** - 增强的完整处理流程
   - 集成了改进的音频处理器
   - 自动决定处理策略
   - 支持大文件自动分割
   - 完整的日志记录

3. **handle_large_audio.py** - 大文件处理示例
   - 展示如何使用新的处理器
   - 提供用户友好的界面
   - 资源检查和估算

## 使用方法

### 方法1: 使用增强的完整处理流程

```bash
# 基本使用
python enhanced_complete_audio_to_text.py your_large_audio.mp3 --api-key YOUR_API_KEY

# 指定输出目录
python enhanced_complete_audio_to_text.py your_large_audio.mp3 --api-key YOUR_API_KEY --output-dir ./results

# 自定义分段长度(秒)
python enhanced_complete_audio_to_text.py your_large_audio.mp3 --api-key YOUR_API_KEY --segment-length 240

# 保留分段文件（用于调试）
python enhanced_complete_audio_to_text.py your_large_audio.mp3 --api-key YOUR_API_KEY --keep-segments

# 指定语言
python enhanced_complete_audio_to_text.py your_large_audio.mp3 --api-key YOUR_API_KEY --language zh
```

### 方法2: 使用大文件处理示例

```bash
# 检查文件并获取处理建议
python handle_large_audio.py your_large_audio.mp3
```

### 方法3: 在代码中使用

```python
from enhanced_complete_audio_to_text import EnhancedAudioToTextPipeline

# 创建处理管道
pipeline = EnhancedAudioToTextPipeline(api_key="your_api_key")

# 处理大音频文件
result = pipeline.process_large_audio_file(
    audio_path="large_audio.mp3",
    output_dir="./transcription_results",
    segment_length=300,  # 5分钟一段
    cleanup_segments=True  # 处理完成后清理临时文件
)

if result["success"]:
    print("转录成功!")
    print(f"转录文本: {result['combined_text']}")
else:
    print(f"转录失败: {result['error']}")
```

## 功能特点

### 智能处理策略
- **小文件 (≤25MB, ≤5分钟)**: 直接处理，无需分割
- **大文件**: 自动分割为小段，分别转录后合并结果

### 系统资源检查
- 检查可用内存
- 检查磁盘空间
- 估算处理时间
- 验证文件格式

### 错误处理和恢复
- 超时保护
- 网络错误重试
- 部分失败容忍
- 自动清理临时文件

### 进度跟踪
- 实时进度显示
- 详细日志记录
- 处理统计信息

## 配置说明

### 环境变量
```bash
export OPENROUTER_API_KEY="your_api_key"
```

### 依赖安装
确保已安装以下依赖：
```bash
pip install psutil  # 系统资源监控
# 其他依赖见 requirements.txt
```

### FFmpeg要求
系统必须安装FFmpeg：
```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# CentOS/RHEL
sudo yum install ffmpeg

# macOS
brew install ffmpeg

# Windows
# 下载并安装 https://ffmpeg.org/download.html
```

## 处理流程

1. **资源验证**: 检查内存、磁盘空间、FFmpeg安装
2. **音频分析**: 获取音频格式、时长、大小等信息
3. **策略选择**: 根据文件大小自动选择直接处理或分割处理
4. **音频分割**: 大文件自动分割为小段（默认5分钟/段）
5. **批量转录**: 并发处理分割的音频段
6. **结果合并**: 将各段转录结果合并为完整文本
7. **清理收尾**: 删除临时文件，保存最终结果

## 输出结果

处理完成后会生成以下文件：
```
output_directory/
├── transcription_result.json  # 完整的处理结果（包含统计信息）
├── transcription.txt         # 纯文本转录结果
└── segments/                 # 分段文件（如果选择保留）
    ├── audio_segment_001.wav
    ├── audio_segment_002.wav
    └── ...
```

## 故障排除

### 常见问题

1. **"需要安装ffmpeg"**
   - 确保系统已安装FFmpeg并添加到PATH

2. **"内存不足"**
   - 关闭其他程序释放内存
   - 或减小segment_length值

3. **"磁盘空间不足"**
   - 清理磁盘空间
   - 或将输出目录指定到空间更大的磁盘

4. **"文件过大"**
   - 默认最大支持500MB文件
   - 可以修改improved_audio_processor.py中的max_file_size_mb参数

5. **API调用失败**
   - 检查网络连接
   - 确认API密钥正确
   - 查看是否有速率限制

### 调试技巧

1. **启用详细日志**:
   ```bash
   python enhanced_complete_audio_to_text.py your_audio.mp3 --verbose
   ```

2. **保留分段文件**:
   ```bash
   python enhanced_complete_audio_to_text.py your_audio.mp3 --keep-segments
   ```

3. **检查处理日志**:
   ```bash
   tail -f audio_processing.log
   ```

## 性能优化建议

1. **分段长度调整**:
   - 网络较慢: 减少到180-240秒
   - 网络较快: 可增加到600秒（但不超过10分钟）

2. **并发处理**:
   - 可以修改代码支持多个段并发转录
   - 注意API速率限制

3. **格式选择**:
   - 使用压缩格式(mp3, aac)减少文件大小
   - 降低采样率到16kHz (语音识别推荐)

希望这个增强的处理工具能够解决你的大音频文件问题！