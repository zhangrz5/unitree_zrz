# B2 机器狗智能控制系统

基于 ROS2 的机器狗远程控制系统，支持 RTSP 视频流和实时状态监控。

## 🚀 功能特性

- ✅ **RTSP 视频流**: 实时查看机器狗摄像头画面
- ✅ **状态监控**: 电池状态、系统温度、姿态信息、足部压力
- ✅ **远程控制**: 通过 Web 界面或键盘控制机器狗运动
- ✅ **WebSocket 通信**: 低延迟双向通信
- ✅ **响应式界面**: 适配多种屏幕尺寸

## 📋 系统要求

- Ubuntu 20.04+ / Windows 10+
- ROS2 Humble/Foxy
- Python 3.8+
- OpenCV
- WebSocket 支持的现代浏览器

## 🔧 安装依赖

### 系统依赖
```bash
# ROS2 (如果尚未安装)
# 参考: https://docs.ros.org/en/humble/Installation.html

# Python 依赖
pip install rclpy websockets opencv-python numpy flask
```

### 构建工作空间
```bash
# 克隆项目
git clone <repository-url>
cd zrz

# 构建
colcon build

# 配置环境
source install/setup.bash
```

## 🎮 快速启动

### 方法 1: 一键启动（推荐）
```bash
python3 src/base/b2_telep_ctrl_keyboard/start_system.py
```

选择模式 1（完整系统），系统会自动启动所有服务并打开浏览器。

### 方法 2: 手动启动

**终端 1 - WebSocket 桥接服务器**:
```bash
source install/setup.bash
python3 src/base/b2_telep_ctrl_keyboard/ros_websocket_bridge.py
```

**终端 2 - Web 服务器**:
```bash
python3 src/base/b2_telep_ctrl_keyboard/start_server.py
```

**访问界面**: http://localhost:8080

## 📁 项目结构

```
zrz/
├── src/
│   └── base/
│       └── b2_telep_ctrl_keyboard/
│           ├── ros_websocket_bridge.py      # WebSocket 桥接服务器
│           ├── rtsp_video_handler.py        # RTSP 视频处理
│           ├── start_system.py              # 系统启动脚本
│           ├── start_server.py              # Web 服务器
│           ├── enhanced_teleop_interface.html  # 控制界面
│           └── package.xml
├── build/                                    # 构建输出（被忽略）
├── install/                                  # 安装输出（被忽略）
├── log/                                      # 日志文件（被忽略）
├── .gitignore
└── README.md
```

## 🔌 配置

### RTSP 视频源
编辑 `ros_websocket_bridge.py`:
```python
self.rtsp_url = 'rtsp://192.168.123.161:8551/front_video'  # 修改为你的 RTSP 地址
```

### 端口配置
- WebSocket 服务: 8765 (在 `ros_websocket_bridge.py` 中修改)
- HTTP 服务: 8080 (在 `start_server.py` 中修改)

## 🎯 使用说明

### 键盘控制
- **W/S**: 前进/后退
- **A/D**: 左转/右转
- **Q/E**: 侧移
- **空格**: 停止
- **数字键**: 特殊动作

### Web 界面控制
1. 打开浏览器访问 http://localhost:8080
2. 等待 WebSocket 连接（状态灯变绿）
3. 使用界面按钮或键盘控制机器狗
4. 查看实时视频和状态信息

## 🛠️ 故障排查

### WebSocket 连接失败
- 确认 `ros_websocket_bridge.py` 正在运行
- 检查防火墙设置
- 确认端口 8765 未被占用

### 视频不显示
- 检查 RTSP 服务器是否运行
- 验证 RTSP URL 是否正确
- 查看浏览器控制台错误信息

### ROS2 相关错误
- 确认 ROS2 环境已 source
- 检查 ROS2 topic 是否可用: `ros2 topic list`
- 验证 unitree_go 消息包已安装

## 📝 开发说明

### 添加新功能
1. 修改 `ros_websocket_bridge.py` 添加新的 ROS2 订阅/发布
2. 更新 `enhanced_teleop_interface.html` 添加 UI 元素
3. 在 WebSocket 消息处理中添加新的消息类型

### 调试
- 启用调试日志: `self.get_logger().set_level(rclpy.logging.LoggingSeverity.DEBUG)`
- 浏览器控制台查看 WebSocket 消息
- 检查终端输出的错误信息

## 📄 许可证

[在此添加许可证信息]

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📧 联系方式

[在此添加联系方式]

---

⭐ 如果这个项目对你有帮助，请给个 Star！
