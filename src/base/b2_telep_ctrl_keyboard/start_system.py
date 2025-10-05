#!/usr/bin/env python3
"""
B2机器狗控制系统启动脚本
"""

import subprocess
import sys
import time
import threading
import os
from pathlib import Path

def check_dependencies():
    """检查依赖"""
    try:
        import rclpy
        import websockets
        import cv2
        import flask
        print("✅ 所有依赖已安装")
        return True
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请安装缺少的依赖:")
        print("pip install websockets opencv-python flask")
        return False

def start_websocket_bridge():
    """启动WebSocket桥接服务器"""
    print("🚀 启动WebSocket桥接服务器...")
    current_dir = Path(__file__).parent
    bridge_script = current_dir / "ros_websocket_bridge.py"
    
    try:
        process = subprocess.Popen([
            sys.executable, str(bridge_script)
        ], cwd=current_dir)
        return process
    except Exception as e:
        print(f"❌ 启动WebSocket桥接服务器失败: {e}")
        return None

def start_web_server():
    """启动Web服务器"""
    print("🌐 启动Web服务器...")
    current_dir = Path(__file__).parent
    server_script = current_dir / "start_server.py"
    
    try:
        process = subprocess.Popen([
            sys.executable, str(server_script)
        ], cwd=current_dir)
        return process
    except Exception as e:
        print(f"❌ 启动Web服务器失败: {e}")
        return None

def start_simple_video_test():
    """启动简单视频测试"""
    print("📹 启动视频测试服务器...")
    current_dir = Path(__file__).parent
    video_script = current_dir / "simple_video_subscriber.py"
    
    try:
        process = subprocess.Popen([
            sys.executable, str(video_script)
        ], cwd=current_dir)
        return process
    except Exception as e:
        print(f"❌ 启动视频测试服务器失败: {e}")
        return None

def main():
    print("=" * 60)
    print("🤖 B2机器狗智能控制系统")
    print("=" * 60)
    
    # 检查依赖
    if not check_dependencies():
        return
    
    print("\n选择启动模式:")
    print("1. 完整系统 (WebSocket桥接 + Web界面)")
    print("2. 简单视频测试 (仅视频流测试)")
    print("3. 仅Web界面 (不连接ROS)")
    
    choice = input("\n请选择 (1-3): ").strip()
    
    processes = []
    
    try:
        if choice == "1":
            # 完整系统
            print("\n🚀 启动完整系统...")
            
            # 启动WebSocket桥接
            bridge_process = start_websocket_bridge()
            if bridge_process:
                processes.append(bridge_process)
                time.sleep(2)  # 等待桥接服务器启动
            
            # 启动Web服务器
            web_process = start_web_server()
            if web_process:
                processes.append(web_process)
            
            print("\n✅ 系统启动完成!")
            print("📱 控制界面: http://localhost:8080")
            print("🔌 WebSocket服务: ws://localhost:8765")
            
        elif choice == "2":
            # 简单视频测试
            print("\n📹 启动视频测试...")
            video_process = start_simple_video_test()
            if video_process:
                processes.append(video_process)
            
            print("\n✅ 视频测试启动完成!")
            print("📱 视频界面: http://localhost:5000")
            
        elif choice == "3":
            # 仅Web界面
            print("\n🌐 启动Web界面...")
            web_process = start_web_server()
            if web_process:
                processes.append(web_process)
            
            print("\n✅ Web界面启动完成!")
            print("📱 控制界面: http://localhost:8080")
            print("⚠️  注意: 未连接ROS，控制功能不可用")
            
        else:
            print("❌ 无效选择")
            return
        
        if processes:
            print(f"\n⏹️  按Ctrl+C停止所有服务")
            print("-" * 40)
            
            # 等待用户中断
            try:
                while True:
                    time.sleep(1)
                    # 检查进程是否还在运行
                    running_processes = [p for p in processes if p.poll() is None]
                    if not running_processes:
                        print("所有进程已退出")
                        break
            except KeyboardInterrupt:
                print("\n🛑 正在停止所有服务...")
        
    except Exception as e:
        print(f"❌ 启动系统时出错: {e}")
    
    finally:
        # 清理所有进程
        for process in processes:
            try:
                process.terminate()
                process.wait(timeout=5)
            except:
                try:
                    process.kill()
                except:
                    pass
        
        print("✅ 所有服务已停止")

if __name__ == "__main__":
    main()