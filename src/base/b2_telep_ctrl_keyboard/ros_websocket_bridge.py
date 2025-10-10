#!/usr/bin/env python3
"""
ROS2 WebSocket桥接服务器
使用RTSP视频流，订阅ROS2机器人状态，通过WebSocket传输给前端
"""

import rclpy
from rclpy.node import Node
from unitree_api.msg import Request
from unitree_go.msg import LowState
import asyncio
import websockets
import json
import threading
import time
import numpy as np
import base64

# 导入RTSP视频处理器
from rtsp_video_handler import RtspVideoHandler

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

        # 订阅器 - 只订阅机器人状态，不订阅视频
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

        # 初始化RTSP视频处理器
        self.rtsp_url = 'rtsp://192.168.123.161:8551/front_video'
        self.rtsp_handler = None
        self.rtsp_thread = None

        self.get_logger().info('ROS WebSocket桥接服务器已启动')
        self.get_logger().info(f'RTSP视频源: {self.rtsp_url}')

        # 启动RTSP视频处理
        self.initialize_rtsp_source()
    
    def initialize_rtsp_source(self):
        """初始化RTSP视频源"""
        try:
            # 初始化RTSP视频处理器
            self.rtsp_handler = RtspVideoHandler(
                rtsp_url=self.rtsp_url,
                fps=30,
                buffer_size=10
            )

            # 启动RTSP视频流线程
            self.rtsp_thread = threading.Thread(target=self._rtsp_video_loop, daemon=True)
            self.rtsp_thread.start()
            self.get_logger().info('RTSP视频流处理器已启动')
        except Exception as e:
            self.get_logger().error(f'初始化RTSP视频源失败: {e}')

    def _rtsp_video_loop(self):
        """RTSP视频流循环，定期获取视频帧并广播"""
        # 检查 RTSP 处理器是否初始化成功
        if not self.rtsp_handler:
            print('RTSP处理器未初始化，无法启动视频循环')
            return

        # 启动RTSP处理器
        try:
            self.rtsp_handler.start()
        except Exception as e:
            print(f'启动RTSP处理器失败: {e}')
            return

        # 定期获取视频帧并广播
        try:
            while True:
                # 获取最新的编码视频帧
                encoded_frame = self.rtsp_handler.get_latest_frame_encoded()

                if encoded_frame:
                    # 使用 base64 编码，比列表更高效
                    video_base64 = base64.b64encode(encoded_frame).decode('utf-8')

                    # 创建视频数据消息
                    self.latest_video_data = {
                        'time_frame': int(time.time() * 1000),  # 毫秒时间戳
                        'video720p': video_base64,  # base64编码的视频数据
                        'video_size': len(encoded_frame),
                        'encoding': 'base64'  # 标记编码方式
                    }

                    # 使用 debug 级别日志，避免日志淹没
                    # 使用 print 替代 get_logger，避免多线程日志问题
                    # self.get_logger().debug(f'处理RTSP视频数据: {len(encoded_frame)}字节')

                    # 发送给所有连接的客户端
                    if self.connected_clients and self.websocket_loop:
                        message = {
                            'type': 'video_data',
                            'data': self.latest_video_data
                        }
                        self.broadcast_message(message)

                # 控制发送频率，避免过高的网络负载
                time.sleep(1/30)  # 大约30FPS
        except Exception as e:
            print(f'RTSP视频循环错误: {e}')
        finally:
            if self.rtsp_handler:
                try:
                    self.rtsp_handler.stop()
                    print('RTSP处理器已停止')
                except Exception as e:
                    print(f'停止RTSP处理器时出错: {e}')
    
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
                await handle_message(data, websocket)
            except json.JSONDecodeError:
                print(f"无效的JSON消息: {message}")
            except Exception as e:
                print(f"处理消息错误: {e}")
    except websockets.exceptions.ConnectionClosed:
        print(f"客户端断开连接: {websocket.remote_address}")
    finally:
        ros_bridge.connected_clients.discard(websocket)

async def handle_message(data, websocket):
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
            await websocket.send(json.dumps(response, cls=NumpyEncoder))
        else:
            # 发送空响应
            response = {
                'type': 'video_data',
                'data': None
            }
            await websocket.send(json.dumps(response))

    elif data.get('type') == 'get_robot_state':
        # 请求机器人状态数据
        if ros_bridge.latest_robot_state:
            response = {
                'type': 'robot_state',
                'data': ros_bridge.latest_robot_state
            }
            await websocket.send(json.dumps(response, cls=NumpyEncoder))
        else:
            # 发送空响应
            response = {
                'type': 'robot_state',
                'data': None
            }
            await websocket.send(json.dumps(response))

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
        # 停止RTSP处理器
        if ros_bridge.rtsp_handler:
            try:
                ros_bridge.rtsp_handler.stop()
                print("RTSP视频处理器已停止")
            except Exception as e:
                print(f'停止RTSP处理器时出错: {e}')

        rclpy.shutdown()

if __name__ == '__main__':
    main()