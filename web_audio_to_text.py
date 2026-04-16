#!/usr/bin/env python3
"""
音频转文本Web应用
Flask后端API服务
"""

import os
import json
import uuid
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, Any
import tempfile

from flask import Flask, request, jsonify, render_template, send_file, url_for
from flask_cors import CORS
from werkzeug.utils import secure_filename

# 导入我们的音频处理模块
from audio_to_text import AudioToTextConverter
from audio_processor import AudioProcessor
from complete_audio_to_text_example import CompleteAudioToTextPipeline

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 配置
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB最大文件
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['RESULTS_FOLDER'] = 'results'
app.config['SECRET_KEY'] = 'your-secret-key-here'

# 支持的文件格式
ALLOWED_AUDIO_EXTENSIONS = {'mp3', 'wav', 'm4a', 'ogg', 'flac', 'aac'}
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'webm', 'avi', 'mov', 'mkv'}
ALLOWED_EXTENSIONS = ALLOWED_AUDIO_EXTENSIONS | ALLOWED_VIDEO_EXTENSIONS

# 全局变量存储任务状态
task_status = {}
task_lock = threading.Lock()

# 确保目录存在
Path(app.config['UPLOAD_FOLDER']).mkdir(exist_ok=True)
Path(app.config['RESULTS_FOLDER']).mkdir(exist_ok=True)


def allowed_file(filename):
    """检查文件扩展名是否被允许"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def is_video_file(filename):
    """检查是否为视频文件"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_VIDEO_EXTENSIONS


def update_task_status(task_id: str, status: str, progress: int = 0, message: str = "", result: Dict = None):
    """更新任务状态"""
    with task_lock:
        if task_id not in task_status:
            task_status[task_id] = {}

        task_status[task_id].update({
            'status': status,
            'progress': progress,
            'message': message,
            'timestamp': datetime.now().isoformat(),
            'result': result
        })


def process_audio_task(task_id: str, file_path: str, options: Dict[str, Any]):
    """后台处理音频任务"""
    try:
        # 获取API密钥
        api_key = os.getenv('OPENROUTER_API_KEY')
        if not api_key:
            update_task_status(task_id, 'error', 0, '未设置OPENROUTER_API_KEY环境变量')
            return

        # 创建处理管道
        pipeline = CompleteAudioToTextPipeline(api_key)

        update_task_status(task_id, 'processing', 10, '开始处理音频文件...')

        # 检查是否为视频文件
        if is_video_file(file_path):
            update_task_status(task_id, 'processing', 20, '从视频中提取音频...')
            result = pipeline.process_video_audio(
                file_path,
                str(Path(app.config['RESULTS_FOLDER']) / task_id)
            )
        else:
            update_task_status(task_id, 'processing', 20, '开始转录音频...')
            result = pipeline.process_large_audio_file(
                file_path,
                str(Path(app.config['RESULTS_FOLDER']) / task_id),
                segment_length=options.get('segment_length', 300),
                language=options.get('language', 'zh'),
                model=options.get('model', 'openai/gpt-4o-audio-preview')
            )

        if result['success']:
            update_task_status(
                task_id,
                'completed',
                100,
                '转录完成!',
                {
                    'text': result['full_text'],
                    'stats': result.get('stats', {}),
                    'results_file': result.get('results_file'),
                    'json_file': result.get('json_file')
                }
            )
        else:
            update_task_status(task_id, 'error', 0, f"处理失败: {result['error']}")

    except Exception as e:
        update_task_status(task_id, 'error', 0, f"处理出错: {str(e)}")


@app.route('/')
def index():
    """主页 - Bilibili下载器"""
    return render_template('index.html')


@app.route('/audio-to-text')
def audio_to_text_page():
    """音频转文本页面"""
    return render_template('audio_to_text.html')


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """文件上传接口"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': '没有文件被上传'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': '没有选择文件'}), 400

        if file and allowed_file(file.filename):
            # 生成唯一任务ID
            task_id = str(uuid.uuid4())

            # 安全的文件名
            filename = secure_filename(file.filename)

            # 保存文件
            file_path = Path(app.config['UPLOAD_FOLDER']) / f"{task_id}_{filename}"
            file.save(str(file_path))

            # 获取处理选项
            options = {
                'language': request.form.get('language', 'zh'),
                'model': request.form.get('model', 'openai/gpt-4o-audio-preview'),
                'segment_length': int(request.form.get('segment_length', 300))
            }

            # 初始化任务状态
            update_task_status(task_id, 'uploaded', 0, '文件上传成功', {
                'filename': filename,
                'file_size': file_path.stat().st_size,
                'options': options
            })

            # 启动后台处理任务
            thread = threading.Thread(
                target=process_audio_task,
                args=(task_id, str(file_path), options)
            )
            thread.daemon = True
            thread.start()

            return jsonify({
                'success': True,
                'task_id': task_id,
                'message': '文件上传成功，开始处理...'
            })

        return jsonify({'error': '不支持的文件格式'}), 400

    except Exception as e:
        return jsonify({'error': f'上传失败: {str(e)}'}), 500


@app.route('/api/status/<task_id>')
def get_task_status(task_id):
    """获取任务状态"""
    with task_lock:
        if task_id in task_status:
            return jsonify(task_status[task_id])
        else:
            return jsonify({'error': '任务不存在'}), 404


@app.route('/api/result/<task_id>')
def get_result(task_id):
    """获取处理结果"""
    with task_lock:
        if task_id not in task_status:
            return jsonify({'error': '任务不存在'}), 404

        status = task_status[task_id]
        if status['status'] != 'completed':
            return jsonify({'error': '任务未完成'}), 400

        return jsonify({
            'success': True,
            'result': status.get('result', {}),
            'timestamp': status['timestamp']
        })


@app.route('/api/download/<task_id>/<file_type>')
def download_result(task_id, file_type):
    """下载结果文件"""
    with task_lock:
        if task_id not in task_status:
            return jsonify({'error': '任务不存在'}), 404

        status = task_status[task_id]
        if status['status'] != 'completed':
            return jsonify({'error': '任务未完成'}), 400

        result = status.get('result', {})

        if file_type == 'txt' and 'results_file' in result:
            file_path = result['results_file']
        elif file_type == 'json' and 'json_file' in result:
            file_path = result['json_file']
        else:
            return jsonify({'error': '文件类型不支持'}), 400

        if Path(file_path).exists():
            return send_file(
                file_path,
                as_attachment=True,
                download_name=f"transcription_{task_id}.{file_type}"
            )
        else:
            return jsonify({'error': '文件不存在'}), 404


@app.route('/api/tasks')
def list_tasks():
    """获取所有任务列表"""
    with task_lock:
        return jsonify({
            'tasks': [
                {
                    'task_id': task_id,
                    'status': status['status'],
                    'timestamp': status['timestamp'],
                    'filename': status.get('result', {}).get('filename', '')
                }
                for task_id, status in task_status.items()
            ]
        })


@app.route('/api/config')
def get_config():
    """获取配置信息"""
    return jsonify({
        'supported_audio_formats': list(ALLOWED_AUDIO_EXTENSIONS),
        'supported_video_formats': list(ALLOWED_VIDEO_EXTENSIONS),
        'max_file_size_mb': app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024),
        'available_models': [
            'openai/gpt-4o-audio-preview',
            'google/gemini-3-flash-preview'
        ],
        'available_languages': [
            {'code': 'zh', 'name': '中文'},
            {'code': 'en', 'name': 'English'},
            {'code': 'ja', 'name': '日本語'},
            {'code': 'ko', 'name': '한국어'},
            {'code': 'es', 'name': 'Español'},
            {'code': 'fr', 'name': 'Français'},
            {'code': 'de', 'name': 'Deutsch'},
            {'code': 'ru', 'name': 'Русский'},
            {'code': 'auto', 'name': '自动检测'}
        ]
    })


@app.errorhandler(413)
def too_large(e):
    """文件太大错误处理"""
    return jsonify({'error': '文件太大，请上传小于100MB的文件'}), 413


@app.errorhandler(500)
def internal_error(e):
    """服务器错误处理"""
    return jsonify({'error': '服务器内部错误'}), 500


if __name__ == '__main__':
    # 检查API密钥
    if not os.getenv('OPENROUTER_API_KEY'):
        print("警告: 未设置OPENROUTER_API_KEY环境变量")
        print("请运行: export OPENROUTER_API_KEY='your-api-key'")

    # 运行开发服务器
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        threaded=True
    )