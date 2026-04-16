# 🚀 快速开始指南

## 一分钟启动完整流程

### 1. 安装依赖 📦
```bash
# 激活虚拟环境
source venv/bin/activate

# 安装依赖包（如果之前没有安装）
pip install -r requirements.txt
```

### 2. 配置API密钥 🔑
```bash
# 复制配置模板
cp .env.example .env

# 编辑 .env 文件
nano .env
# 或者直接设置环境变量
export OPENROUTER_API_KEY="your_api_key_here"
```

**获取OpenRouter API密钥:**
- 访问: https://openrouter.ai/
- 注册账户
- 获取API密钥

### 3. 启动应用 🌐
```bash
python app.py
```

### 4. 开始使用 ✨
打开浏览器访问: **http://localhost:5001/complete**

---

## 🎯 使用流程

1. **输入视频链接**: 粘贴bilibili视频URL
2. **选择文档格式**: TXT, DOCX, PDF, JSON
3. **配置选项**:
   - 语言 (中文/英文/自动)
   - 音频质量 (128/192/320 kbps)
   - 是否上传Google云盘
4. **点击开始处理**: 观看实时进度
5. **下载结果**: 处理完成后下载或在云盘查看

---

## 📋 快速测试

运行测试脚本确保一切正常:
```bash
python test_pipeline.py
```

所有测试都应该显示 ✅ 通过。

---

## 🔧 故障排除

### 常见问题:

**❌ "OPENROUTER_API_KEY not configured"**
```bash
# 解决方案: 设置API密钥
export OPENROUTER_API_KEY="your_key"
# 或编辑 .env 文件
```

**❌ "python-docx 包未安装"**
```bash
# 解决方案: 安装依赖
pip install python-docx reportlab
```

**❌ Google Drive认证失败**
- 检查 `credentials.json` 文件是否存在
- 重新完成OAuth认证

**❌ 音频下载失败**
- 检查视频链接是否正确
- 确保网络连接正常
- 某些高清视频需要bilibili登录

---

## 🎉 完成！

系统现在可以：
- ✅ 下载bilibili视频音频
- ✅ AI转录音频为文字
- ✅ 生成多格式文档 (TXT/DOCX/PDF/JSON)
- ✅ 自动上传Google云盘
- ✅ Web界面操作
- ✅ API接口调用

**立即体验**: http://localhost:5001/complete

---

## 📚 更多功能

- **传统下载页面**: http://localhost:5001/
- **API文档**: 查看 `README_COMPLETE_PIPELINE.md`
- **配置说明**: 查看 `.env.example`

**祝你使用愉快！** 🎊