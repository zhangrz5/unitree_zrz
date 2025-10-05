#!/usr/bin/env python3
"""
简单的视频订阅器，用于测试和调试
"""

import rclpy
from rclpy.node import Node
from unitree_go.msg import Go2FrontVideoData
import cv2
import numpy as np
from flask import Flask, Response, render_template_string
import threading
import time

class VideoSubscriber(Node):
    def __init__(self):
        super().__init__('video_subscriber')
        
        # 订阅视频流
        self.subscription = self.create_subscription(
            Go2FrontVideoData,
            '/front_videohub/videostream',
            self.video_callback,
            10
        )
        
        self.latest_frame = None
        self.frame_count = 0
        self.last_time = time.time()
        
        self.get_logger().info('视频订阅器已启动')
    
    def video_callback(self, msg):
        """视频数据回调"""
        self.frame_count += 1
        
        # 计算FPS
        current_time = time.time()
        if current_time - self.last_time >= 1.0:
            fps = self.frame_count / (current_time - self.last_time)
            self.get_logger().info(f'视频FPS: {fps:.2f}')
            self.frame_count = 0
            self.last_time = current_time
        
        # 处理720p视频数据
        if msg.video720p and len(msg.video720p) > 0:
            try:
                # 将字节数组转换为numpy数组
                video_data = np.array(msg.video720p, dtype=np.uint8)
                
                # 尝试解码JPEG图像
                frame = cv2.imdecode(video_data, cv2.IMREAD_COLOR)
                
                if frame is not None:
                    self.latest_frame = frame
                    self.get_logger().info(f'收到视频帧: {frame.shape}')
                else:
                    self.get_logger().warn('无法解码视频帧')
                    
            except Exception as e:
                self.get_logger().error(f'处理视频数据错误: {e}')
        else:
            self.get_logger().warn('收到空的视频数据')

# Flask应用用于显示视频
app = Flask(__name__)
video_node = None

@app.route('/')
def index():
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>B2机器狗视频流</title>
        <style>
            body { font-family: Arial, sans-serif; text-align: center; padding: 20px; }
            img { max-width: 100%; height: auto; border: 2px solid #333; }
            .info { margin: 20px 0; padding: 10px; background: #f0f0f0; }
        </style>
    </head>
    <body>
        <h1>🤖 B2机器狗前置摄像头</h1>
        <div class="info">
            <p>实时视频流 - 刷新页面查看最新画面</p>
            <p>Topic: /front_videohub/videostream</p>
        </div>
        <img src="/video_feed" alt="视频流">
        <script>
            // 每秒刷新图像
            setInterval(function() {
                document.querySelector('img').src = '/video_feed?' + new Date().getTime();
            }, 1000);
        </script>
    </body>
    </html>
    ''')

@app.route('/video_feed')
def video_feed():
    """视频流端点"""
    global video_node
    
    if video_node and video_node.latest_frame is not None:
        # 将OpenCV图像编码为JPEG
        ret, buffer = cv2.imencode('.jpg', video_node.latest_frame)
        if ret:
            return Response(buffer.tobytes(), mimetype='image/jpeg')
    
    # 返回占位图像
    placeholder = np.zeros((480, 720, 3), dtype=np.uint8)
    cv2.putText(placeholder, 'No Video Signal', (200, 240), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    ret, buffer = cv2.imencode('.jpg', placeholder)
    return Response(buffer.tobytes(), mimetype='image/jpeg')

def ros_thread():
    """ROS节点运行线程"""
    global video_node
    rclpy.spin(video_node)

def main():
    global video_node
    
    # 初始化ROS2
    rclpy.init()
    video_node = VideoSubscriber()
    
    # 启动ROS节点线程
    ros_thread_handle = threading.Thread(target=ros_thread, daemon=True)
    ros_thread_handle.start()
    
    print("🚀 视频订阅器已启动")
    print("📱 Web界面: http://localhost:5000")
    print("⏹️  按Ctrl+C停止")
    
    try:
        # 启动Flask应用
        app.run(host='0.0.0.0', port=5000, debug=False)
    except KeyboardInterrupt:
        print("\n停止服务...")
    finally:
        rclpy.shutdown()

if __name__ == '__main__':
    main()