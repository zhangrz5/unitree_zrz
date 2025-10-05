#!/usr/bin/env python3
"""
ROS2 WebSocket桥接服务器
直接订阅ROS2 topic并通过WebSocket传输给前端
"""

import rclpy
from rclpy.node import Node
from unitree_api.msg import Request
from unitree_go.msg import Go2FrontVideoData
from unitree_go.msg import LowState
import asyncio
import websockets
import json
import threading
import base64
import time
import numpy as np
from concurrent.futures import ThreadPoolExecutor

class NumpyEncoder(json.JSONEncoder):
    """自定义JSON编码器，处理NumPy数据类型"""
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif hasattr(obj, 'item'):  # 处理numpy标量
            return obj.item()
        return super(NumpyEncoder, self).default(obj)

class RosWebSocketBridge(Node):
    def __init__(self):
        super().__init__('ros_websocket_bridge')
        
        # 发布器
        self.sport_publisher = self.create_publisher(Request, '/api/sport/request', 10)
        
        # 订阅器
        self.video_subscription = self.create_subscription(
            Go2FrontVideoData,
            '/front_videohub/videostream',
            self.video_callback,
            10
        )
        
        self.lowstate_subscription = self.create_subscription(
            LowState,
            '/lowstate',
            self.lowstate_callback,
            10
        )
        
        # 存储最新数据
        self.latest_video_data = None
        self.latest_robot_state = None
        self.connected_clients = set()
        self.websocket_loop = None
        
        self.get_logger().info('ROS WebSocket桥接服务器已启动')
    
    def video_callback(self, msg):
        """视频数据回调 - 只处理720p数据"""
        try:
            # 只处理720p数据，忽略360p和180p
            video720p_size = len(msg.video720p) if msg.video720p else 0
            
            # 检查720p数据是否正常（1KB到5MB之间）
            MIN_SIZE = 100  # 100字节
            MAX_SIZE = 5 * 1024 * 1024  # 5MB
            
            if video720p_size < MIN_SIZE:
                self.get_logger().debug(f'720p数据太小: {video720p_size}字节，跳过')
                return
                
            if video720p_size > MAX_SIZE:
                self.get_logger().warn(f'720p数据异常大: {video720p_size}字节，跳过此帧')
                return
            
            self.get_logger().info(f'处理720p视频数据: {video720p_size}字节')
            
            # 只处理720p数据
            self.latest_video_data = {
                'time_frame': int(msg.time_frame),
                'video720p': list(msg.video720p),  # 转换为实际数据
                'video_size': video720p_size
            }
            
            # 发送给所有连接的客户端
            if self.connected_clients and self.websocket_loop:
                message = {
                    'type': 'video_data',
                    'data': self.latest_video_data
                }
                self.broadcast_message(message)
                
        except Exception as e:
            self.get_logger().error(f'视频回调处理错误: {e}')
    
    def lowstate_callback(self, msg):
        """机器人状态数据回调"""
        try:
            # 提取关键状态信息
            bms = msg.bms_state
            
            # 计算总电池电压 (所有电芯电压之间，单位mV转V)
            total_voltage = sum([float(v) for v in bms.cell_vol if v > 0]) / 1000.0
            
            # 提取电池信息
            battery_info = {
                'soc': int(bms.soc),  # 电量百分比
                'voltage': round(total_voltage, 2),  # 总电压
                'current': float(bms.current) / 1000.0,  # 电流 (mA转A)
                'temperature': max([float(t) for t in bms.bq_ntc] + [float(t) for t in bms.mcu_ntc]),  # 最高温度
                'cycle': int(bms.cycle),  # 充电循环次数
                'status': int(bms.status)  # 电池状态
            }
            
            # 提取系统信息
            system_info = {
                'power_voltage': round(float(msg.power_v), 1),  # 系统电压
                'power_current': round(float(msg.power_a), 2),  # 系统电流
                'temp_ntc1': float(msg.temperature_ntc1),  # 系统温度1
                'temp_ntc2': float(msg.temperature_ntc2),  # 系统温度2
                'imu_temp': float(msg.imu_state.temperature)  # IMU温度
            }
            
            # 提取姿态信息
            attitude_info = {
                'roll': round(float(msg.imu_state.rpy[0]) * 180 / 3.14159, 1),  # 转换为度
                'pitch': round(float(msg.imu_state.rpy[1]) * 180 / 3.14159, 1),
                'yaw': round(float(msg.imu_state.rpy[2]) * 180 / 3.14159, 1)
            }
            
            # 提取足部压力
            foot_force = {
                'fl': float(msg.foot_force[0]),  # 前左
                'fr': float(msg.foot_force[1]),  # 前右
                'rl': float(msg.foot_force[2]),  # 后左
                'rr': float(msg.foot_force[3])   # 后右
            }
            
            self.latest_robot_state = {
                'timestamp': int(msg.tick),
                'battery': battery_info,
                'system': system_info,
                'attitude': attitude_info,
                'foot_force': foot_force
            }
            
            # 发送给所有连接的客户端
            if self.connected_clients and self.websocket_loop:
                message = {
                    'type': 'robot_state',
                    'data': self.latest_robot_state
                }
                self.broadcast_message(message)
                
        except Exception as e:
            self.get_logger().error(f'状态回调处理错误: {e}')
    
    def broadcast_message(self, message):
        """广播消息给所有客户端"""
        message_str = json.dumps(message, cls=NumpyEncoder)
        disconnected_clients = set()
        
        for client in self.connected_clients.copy():
            try:
                if self.websocket_loop and not self.websocket_loop.is_closed():
                    asyncio.run_coroutine_threadsafe(
                        client.send(message_str),
                        self.websocket_loop
                    )
            except Exception as e:
                self.get_logger().error(f'发送消息错误: {e}')
                disconnected_clients.add(client)
        
        # 移除断开的客户端
        self.connected_clients -= disconnected_clients
    
    def publish_sport_request(self, api_id, x=0.0, y=0.0, z=0.0):
        """发布运动请求"""
        req = Request()
        req.header.identity.api_id = api_id
        req.parameter = json.dumps({"x": x, "y": y, "z": z}, cls=NumpyEncoder)
        self.sport_publisher.publish(req)
        self.get_logger().info(f'发送运动指令: api_id={api_id}, x={x}, y={y}, z={z}')

# 全局ROS节点实例
ros_bridge = None

async def handle_client(websocket):
    """处理WebSocket客户端连接"""
    global ros_bridge
    
    print(f"新客户端连接: {websocket.remote_address}")
    ros_bridge.connected_clients.add(websocket)
    
    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                await handle_message(data)
            except json.JSONDecodeError:
                print(f"无效的JSON消息: {message}")
            except Exception as e:
                print(f"处理消息错误: {e}")
    except websockets.exceptions.ConnectionClosed:
        print(f"客户端断开连接: {websocket.remote_address}")
    finally:
        ros_bridge.connected_clients.discard(websocket)

async def handle_message(data):
    """处理来自客户端的消息"""
    global ros_bridge
    
    if data.get('type') == 'sport_command':
        # 处理运动指令
        api_id = data.get('api_id', 1002)
        params = data.get('parameters', {})
        x = params.get('x', 0.0)
        y = params.get('y', 0.0)
        z = params.get('z', 0.0)
        
        ros_bridge.publish_sport_request(api_id, x, y, z)
    
    elif data.get('type') == 'get_video_data':
        # 请求视频数据
        if ros_bridge.latest_video_data:
            response = {
                'type': 'video_data',
                'data': ros_bridge.latest_video_data
            }
            # 这里需要发送给请求的客户端，简化处理
            pass
    
    elif data.get('type') == 'get_robot_state':
        # 请求机器人状态数据
        if ros_bridge.latest_robot_state:
            response = {
                'type': 'robot_state',
                'data': ros_bridge.latest_robot_state
            }
            # 这里需要发送给请求的客户端，简化处理
            pass

def ros_spin_thread():
    """ROS节点运行线程"""
    global ros_bridge
    rclpy.spin(ros_bridge)

async def start_websocket_server():
    """启动WebSocket服务器"""
    global ros_bridge
    
    print("启动WebSocket服务器...")
    print("地址: ws://localhost:8765")
    print("按Ctrl+C停止服务器")
    
    # 保存当前事件循环
    ros_bridge.websocket_loop = asyncio.get_running_loop()
    
    # 启动WebSocket服务器
    server = await websockets.serve(handle_client, "0.0.0.0", 8765)
    
    try:
        await server.wait_closed()
    except asyncio.CancelledError:
        print("WebSocket服务器被取消")
    finally:
        server.close()

def main():
    global ros_bridge
    
    # 初始化ROS2
    rclpy.init()
    ros_bridge = RosWebSocketBridge()
    
    # 启动ROS节点线程
    ros_thread = threading.Thread(target=ros_spin_thread, daemon=True)
    ros_thread.start()
    
    try:
        # 运行WebSocket服务器
        asyncio.run(start_websocket_server())
    except KeyboardInterrupt:
        print("\n停止服务器...")
    finally:
        rclpy.shutdown()

if __name__ == '__main__':
    main()