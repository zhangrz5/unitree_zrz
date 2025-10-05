#!/usr/bin/env python3
"""
简单的HTTP服务器，用于预览B2机器狗控制界面
"""

import http.server
import socketserver
import os
import webbrowser
from pathlib import Path

def start_server():
    # 获取当前脚本所在目录
    current_dir = Path(__file__).parent
    html_file = current_dir / "enhanced_teleop_interface.html"
    
    if not html_file.exists():
        print(f"错误: 找不到HTML文件 {html_file}")
        return
    
    # 切换到HTML文件所在目录
    os.chdir(current_dir)
    
    PORT = 8080
    
    class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
        def end_headers(self):
            # 添加CORS头部，允许跨域访问
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            super().end_headers()
        
        def do_GET(self):
            if self.path == '/' or self.path == '':
                self.path = '/enhanced_teleop_interface.html'
            return super().do_GET()
    
    try:
        with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
            print(f"🚀 服务器启动成功!")
            print(f"📱 本地访问地址: http://localhost:{PORT}")
            print(f"🌐 网络访问地址: http://192.168.123.99:{PORT}")
            print(f"📁 服务目录: {current_dir}")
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
        if e.errno == 98:  # Address already in use
            print(f"❌ 端口 {PORT} 已被占用，请尝试其他端口或关闭占用该端口的程序")
        else:
            print(f"❌ 启动服务器时出错: {e}")

if __name__ == "__main__":
    start_server()