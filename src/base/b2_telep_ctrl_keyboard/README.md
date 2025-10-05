# B2机器狗智能控制系统

## 功能特性

- 🎮 **现代化Web控制界面** - 美观的响应式设计
- 📹 **实时视频流** - 前置摄像头画面显示
- 🤖 **完整运动控制** - 支持移动、旋转、特殊动作
- 🔌 **Python ROS2桥接** - 直接订阅ROS2 topic
- ⚡ **实时通信** - WebSocket低延迟传输
- 📱 **多设备支持** - 手机、平板、电脑均可使用

## 系统架构

```
┌─────────────────┐    WebSocket    ┌──────────────────┐    ROS2 Topics    ┌─────────────┐
│   Web界面       │ ◄──────────────► │  Python桥接服务器  │ ◄────────────────► │  B2机器狗    │
│ (HTML/JS/CSS)   │                 │ (ros_websocket_  │                   │             │
└─────────────────┘                 │     bridge.py)   │                   └─────────────┘
                                    └──────────────────┘
```

## 文件说明

### 核心文件
- `enhanced_teleop_interface.html` - 美化的Web控制界面
- `ros_websocket_bridge.py` - Python WebSocket桥接服务器
- `simple_video_subscriber.py` - 简单的视频流测试工具
- `start_system.py` - 系统启动脚本

### 辅助文件
- `start_server.py` - HTTP服务器（用于托管Web界面）
- `b2_telep_ctrl_keyboard.py` - 原始键盘控制节点
- `html_teleop_interface.html` - 原始简单界面

## 快速开始

### 1. 安装依赖
```bash
# ROS2依赖（如果还没安装）
sudo apt install ros-humble-desktop

# Python依赖
pip install websockets opencv-python flask
```

### 2. 启动系统
```bash
cd src/base/b2_telep_ctrl_keyboard
python start_system.py
```

### 3. 选择启动模式
- **模式1**: 完整系统 (推荐)
- **模式2**: 仅视频测试
- **模式3**: 仅Web界面

### 4. 访问界面
- 控制界面: http://localhost:8080
- 视频测试: http://localhost:5000 (模式2)

## 使用说明

### Web界面控制
1. 点击"连接到机器人"建立连接
2. 使用方向按钮或键盘控制移动
3. 查看实时视频流
4. 调整速度和执行特殊动作

### 键盘快捷键
- `W/A/S/D` - 前进/左移/后退/右移
- `Q/E` - 左转/右转
- `O/I/L` - 站立/趴下/平衡站立
- `P` - 停止
- `R/T` - 加速/减速

### 视频控制
- 支持720p/360p/180p分辨率切换
- 实时FPS显示
- 截图功能

## 技术细节

### ROS2 Topics
- **控制指令**: `/api/sport/request` (unitree_api/msg/Request)
- **视频流**: `/front_videohub/videostream` (unitree_go/msg/Go2FrontVideoData)

### WebSocket协议
```json
// 发送运动指令
{
    "type": "sport_command",
    "api_id": 1008,
    "parameters": {"x": 1.0, "y": 0.0, "z": 0.0}
}

// 接收视频数据
{
    "type": "video_data",
    "data": {
        "time_frame": 12345,
        "video720p": [255, 216, 255, ...],
        "video360p": [],
        "video180p": []
    }
}
```

### 运动API ID
- `1002` - 平衡站立
- `1003` - 停止移动
- `1004` - 站立
- `1005` - 趴下
- `1008` - 移动控制

## 故障排除

### 连接问题
1. 确保ROS2环境正确配置
2. 检查机器狗网络连接
3. 验证topic是否正在发布: `ros2 topic list`

### 视频问题
1. 检查摄像头topic: `ros2 topic hz /front_videohub/videostream`
2. 验证视频数据格式
3. 尝试简单视频测试模式

### 性能优化
1. 调整视频分辨率
2. 检查网络带宽
3. 关闭不必要的ROS节点

## 开发说明

### 添加新功能
1. 在`ros_websocket_bridge.py`中添加新的topic订阅
2. 在HTML界面中添加对应的UI元素
3. 更新WebSocket消息协议

### 自定义界面
1. 修改`enhanced_teleop_interface.html`中的CSS样式
2. 添加新的控制按钮和功能
3. 更新JavaScript事件处理

## 许可证

本项目遵循MIT许可证。