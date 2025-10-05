#!/usr/bin/env python3
"""
启动演示系统 - 不需要ROS2环境
"""

import subprocess
import sys
import time
import threading
from pathlib import Path

def start_demo_websocket():
    """启动演示WebSocket服务器"""
    print("🎭 启动演示WebSocket服务器...")
    current_dir = Path(__file__).parent
    demo_script = current_dir / "demo_websocket_server.py"
    
    try:
        process = subprocess.Popen([
            sys.executable, str(demo_script)
        ], cwd=current_dir)
        return process
    except Exception as e:
        print(f"❌ 启动演示服务器失败: {e}")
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

def main():
    print("🎭 B2机器狗控制系统 - 演示模式")
    print("=" * 50)
    print("✨ 无需ROS2环境，可预览完整界面效果")
    print("🎮 支持所有控制功能测试")
    print("📹 包含模拟视频流")
    print("=" * 50)
    
    processes = []
    
    try:
        # 启动演示WebSocket服务器
        demo_process = start_demo_websocket()
        if demo_process:
            processes.append(demo_process)
            time.sleep(2)  # 等待服务器启动
        
        # 启动Web服务器
        web_process = start_web_server()
        if web_process:
            processes.append(web_process)
        
        print("\n✅ 演示系统启动完成!")
        print("📱 控制界面: http://localhost:8080")
        print("🔌 WebSocket服务: ws://localhost:8765")
        print("🎭 演示模式: 所有功能可测试，无需真实机器人")
        print("\n⏹️  按Ctrl+C停止所有服务")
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