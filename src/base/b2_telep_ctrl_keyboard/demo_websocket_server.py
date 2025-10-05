#!/usr/bin/env python3
"""
演示版WebSocket服务器 - 不依赖ROS2
用于预览界面效果和测试功能
"""

import asyncio
import websockets
import json
import time
import threading
import random
from datetime import datetime

class DemoWebSocketServer:
    def __init__(self):
        self.connected_clients = set()
        self.is_running = True
        
        # 模拟视频数据
        self.video_frame_count = 0
        
        print("🎭 演示模式WebSocket服务器已启动")
    
    async def handle_client(self, websocket, path):
        """处理WebSocket客户端连接"""
        print(f"新客户端连接: {websocket.remote_address}")
        self.connected_clients.add(websocket)
        
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    await self.handle_message(data, websocket)
                except json.JSONDecodeError:
                    print(f"无效的JSON消息: {message}")
                except Exception as e:
                    print(f"处理消息错误: {e}")
        except websockets.exceptions.ConnectionClosed:
            print(f"客户端断开连接: {websocket.remote_address}")
        finally:
            self.connected_clients.discard(websocket)
    
    async def handle_message(self, data, websocket):
        """处理来自客户端的消息"""
        if data.get('type') == 'sport_command':
            # 模拟处理运动指令
            api_id = data.get('api_id', 1002)
            params = data.get('parameters', {})
            x = params.get('x', 0.0)
            y = params.get('y', 0.0)
            z = params.get('z', 0.0)
            
            print(f"📡 收到运动指令: api_id={api_id}, x={x:.2f}, y={y:.2f}, z={z:.2f}")
            
            # 发送确认消息
            response = {
                'type': 'command_ack',
                'message': f'运动指令已执行: API_{api_id}',
                'timestamp': datetime.now().isoformat()
            }
            await websocket.send(json.dumps(response))
    
    async def broadcast_demo_video(self):
        """广播演示视频数据"""
        while self.is_running:
            if self.connected_clients:
                # 生成模拟视频数据
                self.video_frame_count += 1
                
                # 创建一个简单的JPEG头部（演示用）
                demo_video_data = self.generate_demo_frame()
                
                message = {
                    'type': 'video_data',
                    'data': {
                        'time_frame': int(time.time() * 1000),
                        'video720p': demo_video_data,
                        'video360p': [],
                        'video180p': []
                    }
                }
                
                # 发送给所有连接的客户端
                disconnected_clients = set()
                for client in self.connected_clients.copy():
                    try:
                        await client.send(json.dumps(message))
                    except websockets.exceptions.ConnectionClosed:
                        disconnected_clients.add(client)
                    except Exception as e:
                        print(f'发送视频数据错误: {e}')
                        disconnected_clients.add(client)
                
                # 移除断开的客户端
                self.connected_clients -= disconnected_clients
            
            # 控制帧率 (约30fps)
            await asyncio.sleep(1/30)
    
    def generate_demo_frame(self):
        """生成演示视频帧数据"""
        # 这里生成一个简单的演示图像数据
        # 实际应用中这里会是真实的JPEG数据
        
        # 创建一个简单的渐变图案
        width, height = 320, 240
        frame_data = []
        
        # 简单的时间相关的颜色变化
        time_factor = (time.time() % 10) / 10
        
        for y in range(height):
            for x in range(width):
                # 创建一个简单的图案
                r = int(128 + 127 * abs(x - width/2) / (width/2) * time_factor)
                g = int(128 + 127 * abs(y - height/2) / (height/2))
                b = int(128 + 127 * ((x + y) % 50) / 50)
                
                frame_data.extend([r % 256, g % 256, b % 256])
        
        # 返回前100个字节作为演示（实际JPEG会更复杂）
        return frame_data[:1000]
    
    async def start_server(self):
        """启动服务器"""
        # 启动视频广播任务
        video_task = asyncio.create_task(self.broadcast_demo_video())
        
        # 启动WebSocket服务器
        server = await websockets.serve(
            self.handle_client, 
            "0.0.0.0", 
            8765,
            ping_interval=20,
            ping_timeout=10
        )
        
        print("🚀 演示WebSocket服务器启动成功!")
        print("🔌 地址: ws://localhost:8765")
        print("📹 正在广播演示视频数据...")
        print("⏹️  按Ctrl+C停止服务器")
        
        try:
            await server.wait_closed()
        except KeyboardInterrupt:
            print("\n🛑 正在停止服务器...")
            self.is_running = False
            video_task.cancel()
            server.close()
            await server.wait_closed()

def main():
    print("🎭 B2机器狗控制系统 - 演示模式")
    print("=" * 50)
    print("注意: 这是演示版本，不需要ROS2环境")
    print("可以预览界面效果和测试WebSocket通信")
    print("=" * 50)
    
    server = DemoWebSocketServer()
    
    try:
        asyncio.run(server.start_server())
    except KeyboardInterrupt:
        print("\n✅ 服务器已停止")

if __name__ == '__main__':
    main()