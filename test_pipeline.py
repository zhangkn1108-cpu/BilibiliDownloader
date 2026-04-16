#!/usr/bin/env python3
"""
完整管道测试脚本
用于验证系统各个组件是否正常工作
"""

import os
import sys
from pathlib import Path

def test_imports():
    """测试所有模块导入"""
    print("🔍 测试模块导入...")

    try:
        # 核心模块
        import yt_dlp
        print("✅ yt-dlp: OK")

        import requests
        print("✅ requests: OK")

        from flask import Flask
        print("✅ Flask: OK")

        # 文档生成依赖
        try:
            from docx import Document
            print("✅ python-docx: OK")
        except ImportError:
            print("❌ python-docx: 未安装")

        try:
            from reportlab.pdfgen import canvas
            print("✅ reportlab: OK")
        except ImportError:
            print("❌ reportlab: 未安装")

        # Google API
        try:
            from google.auth.transport.requests import Request
            print("✅ google-auth: OK")
        except ImportError:
            print("❌ google-auth: 未安装")

        # 项目模块
        from complete_pipeline import BilibiliCompletePipeline
        print("✅ complete_pipeline: OK")

        from document_generator import DocumentGenerator
        print("✅ document_generator: OK")

        from audio_to_text import WorkingAudioToTextConverter
        print("✅ audio_to_text: OK")

        from google_drive_uploader import GoogleDriveUploader
        print("✅ google_drive_uploader: OK")

        from audio_extractor import AudioExtractor
        print("✅ audio_extractor: OK")

        return True

    except ImportError as e:
        print(f"❌ 导入错误: {e}")
        return False

def test_directories():
    """测试目录创建"""
    print("\n📁 测试目录结构...")

    dirs = ['downloads', 'documents', 'results']

    for dir_name in dirs:
        dir_path = Path(dir_name)
        if not dir_path.exists():
            dir_path.mkdir(exist_ok=True)
            print(f"✅ 创建目录: {dir_name}")
        else:
            print(f"✅ 目录存在: {dir_name}")

    return True

def test_document_generator():
    """测试文档生成器"""
    print("\n📄 测试文档生成器...")

    try:
        from document_generator import DocumentGenerator

        # 创建测试文档生成器
        doc_gen = DocumentGenerator("test_documents")

        # 测试支持的格式
        formats = doc_gen.get_supported_formats()
        print(f"✅ 支持的格式: {formats}")

        # 测试文档生成
        test_text = "这是一个测试文本。This is a test text."
        test_title = "测试文档"

        # 测试TXT生成
        result = doc_gen.generate_txt(test_text, test_title)
        if result.get('success'):
            print(f"✅ TXT生成成功: {result['filename']}")
        else:
            print(f"❌ TXT生成失败: {result.get('error')}")

        # 测试JSON生成
        result = doc_gen.generate_json(test_text, test_title)
        if result.get('success'):
            print(f"✅ JSON生成成功: {result['filename']}")
        else:
            print(f"❌ JSON生成失败: {result.get('error')}")

        # 如果支持DOCX
        if formats.get('docx'):
            result = doc_gen.generate_docx(test_text, test_title)
            if result.get('success'):
                print(f"✅ DOCX生成成功: {result['filename']}")
            else:
                print(f"❌ DOCX生成失败: {result.get('error')}")

        # 如果支持PDF
        if formats.get('pdf'):
            result = doc_gen.generate_pdf(test_text, test_title)
            if result.get('success'):
                print(f"✅ PDF生成成功: {result['filename']}")
            else:
                print(f"❌ PDF生成失败: {result.get('error')}")

        return True

    except Exception as e:
        print(f"❌ 文档生成器测试失败: {e}")
        return False

def test_configuration():
    """测试配置"""
    print("\n⚙️ 测试配置...")

    # 检查API密钥
    api_key = os.getenv('OPENROUTER_API_KEY')
    if api_key:
        print("✅ OPENROUTER_API_KEY: 已配置")
    else:
        print("⚠️ OPENROUTER_API_KEY: 未配置 (需要设置环境变量)")

    # 检查credentials.json
    if Path('credentials.json').exists():
        print("✅ credentials.json: 存在")
    else:
        print("⚠️ credentials.json: 不存在 (Google Drive功能需要)")

    return True

def test_pipeline_initialization():
    """测试管道初始化"""
    print("\n🔧 测试管道初始化...")

    try:
        # 使用测试API密钥或环境变量
        api_key = os.getenv('OPENROUTER_API_KEY', 'test_key')

        from complete_pipeline import BilibiliCompletePipeline

        pipeline = BilibiliCompletePipeline(api_key)
        print("✅ 管道初始化成功")

        # 检查依赖状态
        dependencies = pipeline.check_dependencies()
        print(f"✅ 依赖检查完成: {dependencies}")

        return True

    except Exception as e:
        print(f"❌ 管道初始化失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 开始完整管道测试\n")

    tests = [
        ("模块导入", test_imports),
        ("目录结构", test_directories),
        ("文档生成器", test_document_generator),
        ("配置检查", test_configuration),
        ("管道初始化", test_pipeline_initialization),
    ]

    results = []

    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name}测试出错: {e}")
            results.append((test_name, False))

    # 总结
    print("\n" + "="*50)
    print("📊 测试总结:")

    passed = 0
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {test_name}: {status}")
        if result:
            passed += 1

    print(f"\n总计: {passed}/{len(results)} 个测试通过")

    if passed == len(results):
        print("🎉 所有测试通过！系统准备就绪。")
        print("\n📝 下一步:")
        print("1. 设置 OPENROUTER_API_KEY 环境变量")
        print("2. 配置 Google Drive credentials.json (可选)")
        print("3. 运行: python app.py")
        print("4. 访问: http://localhost:5001/complete")
    else:
        print("⚠️ 部分测试失败，请检查上述错误信息。")

    return passed == len(results)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)