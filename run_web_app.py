#!/usr/bin/env python3
"""
集成Web应用启动脚本
同时支持Bilibili视频下载和音频转文本功能
"""

import os
import sys
import subprocess
from pathlib import Path

def check_dependencies():
    """检查依赖项"""
    print("🔍 检查依赖项...")

    # 检查Python模块
    required_modules = [
        'flask', 'flask_cors', 'requests', 'pathlib'
    ]

    missing_modules = []
    for module in required_modules:
        try:
            __import__(module.replace('_', '-'))
        except ImportError:
            missing_modules.append(module)

    if missing_modules:
        print("❌ 缺少以下Python模块:")
        for module in missing_modules:
            print(f"   - {module}")
        print("\n💡 请运行以下命令安装:")
        print(f"pip install {' '.join(missing_modules)}")
        return False

    # 检查音频处理模块
    audio_modules = ['audio_to_text.py', 'audio_processor.py', 'complete_audio_to_text_example.py']
    missing_audio = []

    for module in audio_modules:
        if not Path(module).exists():
            missing_audio.append(module)

    if missing_audio:
        print("❌ 缺少以下音频处理模块:")
        for module in missing_audio:
            print(f"   - {module}")
        print("\n💡 请确保音频转文本相关文件存在")
        return False

    print("✅ 依赖项检查通过")
    return True

def check_api_key():
    """检查API密钥"""
    print("🔑 检查API密钥...")

    api_key = os.getenv('OPENROUTER_API_KEY')
    if not api_key:
        print("⚠️  未设置OPENROUTER_API_KEY环境变量")
        print("💡 音频转文本功能需要API密钥，请设置:")
        print("   export OPENROUTER_API_KEY='your-api-key'")
        print("   或在Windows上: set OPENROUTER_API_KEY=your-api-key")
        return False
    else:
        print("✅ API密钥已设置")
        return True

def check_ffmpeg():
    """检查FFmpeg"""
    print("🎵 检查FFmpeg...")

    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        print("✅ FFmpeg已安装")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️  FFmpeg未安装或不在PATH中")
        print("💡 为了获得最佳音频处理体验，建议安装FFmpeg:")
        print("   - Windows: https://ffmpeg.org/download.html")
        print("   - Ubuntu/Debian: sudo apt install ffmpeg")
        print("   - macOS: brew install ffmpeg")
        return False

def create_directories():
    """创建必要的目录"""
    print("📁 创建必要目录...")

    directories = ['uploads', 'results', 'templates']
    for dir_name in directories:
        Path(dir_name).mkdir(exist_ok=True)

    print("✅ 目录创建完成")

def main():
    """主函数"""
    print("🚀 启动集成Web应用")
    print("=" * 50)

    # 检查当前目录
    current_dir = Path.cwd()
    print(f"📍 当前目录: {current_dir}")

    # 检查依赖项
    if not check_dependencies():
        print("❌ 依赖项检查失败，请安装缺少的模块后重试")
        sys.exit(1)

    # 检查API密钥
    api_key_ok = check_api_key()

    # 检查FFmpeg
    ffmpeg_ok = check_ffmpeg()

    # 创建目录
    create_directories()

    print("\n" + "=" * 50)
    print("📋 功能状态总结:")
    print(f"   Bilibili下载器: ✅ 可用")
    print(f"   音频转文本: {'✅ 可用' if api_key_ok else '❌ 需要API密钥'}")
    print(f"   高级音频处理: {'✅ 可用' if ffmpeg_ok else '⚠️ 功能受限'}")

    print("\n🌐 Web应用功能:")
    print("   - http://localhost:5000/          : Bilibili视频下载器")
    print("   - http://localhost:5000/audio-to-text : 音频转文本工具")

    if not api_key_ok:
        print("\n⚠️  音频转文本功能需要设置API密钥才能使用")

    print("\n🎯 启动Web服务器...")
    print("按 Ctrl+C 停止服务器")
    print("=" * 50)

    try:
        # 导入并运行Flask应用
        from web_audio_to_text import app
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=True,
            threaded=True
        )
    except ImportError as e:
        print(f"❌ 导入Flask应用失败: {e}")
        print("💡 请确保web_audio_to_text.py文件存在")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n👋 服务器已停止")
    except Exception as e:
        print(f"\n❌ 服务器启动失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()