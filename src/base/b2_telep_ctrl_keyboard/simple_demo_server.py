#!/usr/bin/env python3
"""
简化演示服务器 - 仅使用Python内置库
通过HTTP轮询方式模拟实时通信
"""

import http.server
import socketserver
import json
import time
import threading
import urllib.parse
from pathlib import Path
import webbrowser

class DemoHandler(http.server.SimpleHTTPRequestHandler):
    # 模拟数据存储
    latest_command = {"type": "none", "timestamp": time.time()}
    video_frame_count = 0
    
    def do_GET(self):
        if self.path == '/' or self.path == '':
            self.path = '/enhanced_teleop_interface_simple.html'
        elif self.path == '/api/video_data':
            self.send_video_data()
            return
        elif self.path == '/api/status':
            self.send_status_data()
            return
        
        return super().do_GET()
    
    def do_POST(self):
        if self.path == '/api/command':
            self.handle_command()
        else:
            self.send_error(404)
    
    def handle_command(self):
        """处理控制命令"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            command_data = json.loads(post_data.decode('utf-8'))
            
            # 存储最新命令
            DemoHandler.latest_command = {
                "type": command_data.get("type", "unknown"),
                "api_id": command_data.get("api_id", 0),
                "parameters": command_data.get("parameters", {}),
                "timestamp": time.time()
            }
            
            print(f"📡 收到命令: {command_data}")
            
            # 返回成功响应
            response = {
                "status": "success",
                "message": "命令已接收",
                "timestamp": time.time()
            }
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
            
        except Exception as e:
            print(f"处理命令错误: {e}")
            self.send_error(500)
    
    def send_video_data(self):
        """发送模拟视频数据"""
        DemoHandler.video_frame_count += 1
        
        # 生成模拟视频数据
        demo_data = self.generate_demo_video()
        
        response = {
            "type": "video_data",
            "data": {
                "time_frame": int(time.time() * 1000),
                "video720p": demo_data,
                "video360p": [],
                "video180p": []
            },
            "frame_count": DemoHandler.video_frame_count
        }
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(response).encode())
    
    def send_status_data(self):
        """发送状态数据"""
        response = {
            "connected": True,
            "latest_command": DemoHandler.latest_command,
            "timestamp": time.time(),
            "frame_count": DemoHandler.video_frame_count
        }
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(response).encode())
    
    def generate_demo_video(self):
        """生成演示视频数据"""
        # 创建一个简单的JPEG头部标识
        jpeg_header = [255, 216, 255, 224]  # JPEG文件头
        
        # 添加一些随机数据模拟图像内容
        import random
        random.seed(int(time.time() * 10) % 1000)  # 基于时间的种子
        
        demo_data = jpeg_header + [random.randint(0, 255) for _ in range(500)]
        return demo_data
    
    def end_headers(self):
        # 添加CORS头部
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

def start_server():
    current_dir = Path(__file__).parent
    os.chdir(current_dir)
    
    PORT = 8081  # 使用不同的端口避免冲突
    
    try:
        with socketserver.TCPServer(("", PORT), DemoHandler) as httpd:
            print(f"🎭 B2机器狗演示服务器启动成功!")
            print(f"📱 访问地址: http://localhost:{PORT}")
            print(f"🎮 演示模式: 可测试所有控制功能")
            print(f"📹 模拟视频: 包含动态视频流效果")
            print(f"⏹️  按 Ctrl+C 停止服务器")
            print("-" * 50)
            
            # 自动打开浏览器
            try:
                webbrowser.open(f'http://localhost:{PORT}')
                print("🌐 已自动打开浏览器")
            except:
                print("💡 请手动在浏览器中打开上述地址")
            
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
    except OSError as e:
        if e.errno == 98 or "Address already in use" in str(e):
            print(f"❌ 端口 {PORT} 已被占用，请尝试其他端口")
        else:
            print(f"❌ 启动服务器时出错: {e}")

if __name__ == "__main__":
    import os
    start_server()