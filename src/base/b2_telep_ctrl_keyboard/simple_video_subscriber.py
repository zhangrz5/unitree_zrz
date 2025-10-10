#!/usr/bin/env python3
"""
简单的视频流测试工具，使用RTSP
"""

import cv2
import numpy as np
from flask import Flask, Response, render_template_string
import threading
import time

# 导入RTSP视频处理器
from rtsp_video_handler import RtspVideoHandler

# 视频源配置
VIDEO_SOURCE = {
    'type': 'rtsp',
    'rtsp_url': 'rtsp://localhost:8554/stream'  # RTSP流URL
}

# Flask应用
app = Flask(__name__)

class VideoSubscriber:
    """视频流处理器，使用RTSP"""
    def __init__(self):
        self.latest_frame = None
        self.frame_count = 0
        self.last_time = time.time()
        self.rtsp_handler = None
        
        # 初始化RTSP视频源
        self.initialize_rtsp_source()
        
    def initialize_rtsp_source(self):
        """初始化RTSP视频源"""
        # 初始化RTSP视频处理器
        self.rtsp_handler = RtspVideoHandler(
            rtsp_url=VIDEO_SOURCE['rtsp_url'],
            fps=30,
            buffer_size=10
        )
        
        # 启动RTSP视频流线程
        self.rtsp_thread = threading.Thread(target=self._rtsp_video_loop, daemon=True)
        self.rtsp_thread.start()
        print('RTSP视频流处理器已启动')
    
    def _rtsp_video_loop(self):
        """RTSP视频流循环，定期获取视频帧"""
        # 启动RTSP处理器
        self.rtsp_handler.start()
        
        try:
            while True:
                # 获取最新的视频帧
                frame = self.rtsp_handler.get_latest_frame()
                
                if frame is not None:
                    self.latest_frame = frame
                    
                    # 计算FPS
                    self.frame_count += 1
                    current_time = time.time()
                    if current_time - self.last_time >= 1.0:
                        fps = self.frame_count / (current_time - self.last_time)
                        print(f'RTSP视频FPS: {fps:.2f}')
                        self.frame_count = 0
                        self.last_time = current_time
                
                # 控制频率
                time.sleep(1/30)  # 大约30FPS
        except Exception as e:
            print(f'RTSP视频循环错误: {e}')
        finally:
            self.rtsp_handler.stop()
    
    def get_latest_frame(self):
        """获取最新的视频帧
        
        Returns:
            numpy.ndarray: 最新的视频帧，None如果没有可用帧
        """
        return self.latest_frame.copy() if self.latest_frame is not None else None
    
    def shutdown(self):
        """关闭视频处理器，清理资源"""
        # 停止RTSP处理器
        if hasattr(self, 'rtsp_handler') and self.rtsp_handler:
            try:
                self.rtsp_handler.stop()
                print("RTSP视频处理器已停止")
            except Exception as e:
                print(f'停止RTSP处理器时出错: {e}')

def generate_video_feed():
    """生成视频流"""
    while True:
        # 获取最新的视频帧
        frame = video_subscriber.get_latest_frame()
        
        if frame is not None:
            # 将OpenCV图像转换为JPEG
            ret, buffer = cv2.imencode('.jpg', frame)
            if ret:
                frame_bytes = buffer.tobytes()
                
                # 使用MJPEG格式发送
                yield (b'--frame\r\n' \
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        
        # 控制帧率
        time.sleep(1/30)

# Flask应用
app = Flask(__name__)

@app.route('/')
def index():
    """提供HTML页面"""
    return render_template_string('''
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>机器人视频监控</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 20px;
                text-align: center;
            }
            h1 {
                color: #333;
            }
            img {
                max-width: 100%;
                height: auto;
                border: 1px solid #ddd;
                margin-top: 20px;
            }
            .info {
                margin-top: 20px;
                padding: 10px;
                background-color: #f0f0f0;
                border-radius: 5px;
            }
        </style>
    </head>
    <body>
        <h1>机器人视频监控</h1>
        <div class="info">
            <p>当前视频源: {{ video_source }}</p>
        </div>
        <img src="/video_feed" alt="机器人视频">
    </body>
    </html>
    ''', video_source=VIDEO_SOURCE['type'].upper())

@app.route('/video_feed')
def video_feed():
    """视频流端点"""
    return Response(generate_video_feed(), 
                    mimetype='multipart/x-mixed-replace; boundary=frame')

# 创建视频订阅器
video_subscriber = VideoSubscriber()

# 启动Flask服务器
if __name__ == '__main__':
    try:
        print(f'启动Flask服务器，视频源: {VIDEO_SOURCE['type']}')
        print(f'RTSP URL: {VIDEO_SOURCE['rtsp_url']}')
        
        app.run(host='0.0.0.0', port=5000, debug=False)
    except KeyboardInterrupt:
        print('用户中断程序')
    finally:
        # 关闭视频订阅器
        video_subscriber.shutdown()