#!/usr/bin/env python3
"""
RTSP视频流处理器
提供从RTSP服务器获取视频流的功能
"""

import cv2
import numpy as np
import threading
import time
import logging

# 配置日志
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger = logging.getLogger('RTSPHandler')
logger.addHandler(handler)
logger.setLevel(logging.INFO)

class RtspVideoHandler:
    def __init__(self, rtsp_url, fps=30, buffer_size=10):
        """初始化RTSP视频流处理器
        
        Args:
            rtsp_url: RTSP服务器URL
            fps: 目标帧率
            buffer_size: 帧缓冲区大小
        """
        self.rtsp_url = rtsp_url
        self.fps = fps
        self.buffer_size = buffer_size
        self.frame_buffer = []
        self.lock = threading.Lock()
        self.running = False
        self.capture_thread = None
        self.last_frame = None
        self.frame_count = 0
        self.last_time = time.time()
        self.reconnect_interval = 5  # 重连间隔(秒)
        self.cap = None
        
    def start(self):
        """启动RTSP视频流捕获"""
        if self.running:
            logger.warning('RTSP流已经在运行中')
            return
            
        self.running = True
        self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.capture_thread.start()
        logger.info(f'开始捕获RTSP流: {self.rtsp_url}')
    
    def stop(self):
        """停止RTSP视频流捕获"""
        self.running = False
        if self.capture_thread and self.capture_thread.is_alive():
            self.capture_thread.join(timeout=2.0)
        if self.cap:
            self.cap.release()
        logger.info('停止RTSP流捕获')
    
    def _capture_loop(self):
        """视频流捕获循环"""
        while self.running:
            try:
                # 尝试连接RTSP流
                self._connect_rtsp()
                
                # 捕获视频帧
                frame_interval = 1.0 / self.fps
                while self.running and self.cap.isOpened():
                    start_time = time.time()
                    
                    # 读取一帧
                    ret, frame = self.cap.read()
                    
                    if ret:
                        with self.lock:
                            self.last_frame = frame.copy()
                            
                            # 更新FPS计数
                            self.frame_count += 1
                            current_time = time.time()
                            if current_time - self.last_time >= 1.0:
                                fps = self.frame_count / (current_time - self.last_time)
                                logger.debug(f'RTSP流FPS: {fps:.2f}')
                                self.frame_count = 0
                                self.last_time = current_time
                    else:
                        logger.error('无法读取RTSP帧')
                        break
                    
                    # 控制帧率
                    elapsed = time.time() - start_time
                    sleep_time = max(0, frame_interval - elapsed)
                    time.sleep(sleep_time)
                    
            except Exception as e:
                logger.error(f'RTSP捕获错误: {e}')
                
            # 如果捕获中断但仍需继续运行，则尝试重连
            if self.running:
                logger.info(f'{self.reconnect_interval}秒后尝试重连...')
                time.sleep(self.reconnect_interval)
    
    def _connect_rtsp(self):
        """连接到RTSP服务器"""
        if self.cap is not None and self.cap.isOpened():
            self.cap.release()
            
        # 设置OpenCV捕获参数
        self.cap = cv2.VideoCapture(self.rtsp_url)
        
        if not self.cap.isOpened():
            raise Exception(f'无法连接到RTSP流: {self.rtsp_url}')
        
        # 设置缓冲大小
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, self.buffer_size)
        
        # 尝试获取视频属性
        width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = self.cap.get(cv2.CAP_PROP_FPS)
        
        logger.info(f'成功连接RTSP流: {self.rtsp_url}')
        logger.info(f'视频尺寸: {width}x{height}, 原始FPS: {actual_fps:.2f}')
    
    def get_latest_frame(self):
        """获取最新的视频帧
        
        Returns:
            numpy.ndarray: 最新的视频帧，None如果没有可用帧
        """
        with self.lock:
            return self.last_frame.copy() if self.last_frame is not None else None
    
    def get_latest_frame_encoded(self, quality=90):
        """获取最新的编码为JPEG的视频帧
        
        Args:
            quality: JPEG质量 (0-100)
        
        Returns:
            bytes: 编码后的JPEG数据，None如果没有可用帧
        """
        frame = self.get_latest_frame()
        if frame is None:
            return None
            
        # 编码为JPEG
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        result, encoded_img = cv2.imencode('.jpg', frame, encode_param)
        
        if result:
            return encoded_img.tobytes()
        else:
            logger.error('无法编码视频帧')
            return None
    
    def is_running(self):
        """检查RTSP流是否正在运行
        
        Returns:
            bool: 是否正在运行
        """
        return self.running

# 示例用法
if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='RTSP视频流测试')
    parser.add_argument('--url', type=str, default='rtsp://localhost:8554/stream', 
                        help='RTSP流URL')
    parser.add_argument('--show', action='store_true', help='显示视频窗口')
    
    args = parser.parse_args()
    
    # 创建RTSP处理器
    rtsp_handler = RtspVideoHandler(args.url)
    rtsp_handler.start()
    
    try:
        # 如果需要显示视频
        if args.show:
            cv2.namedWindow('RTSP Stream', cv2.WINDOW_NORMAL)
            
        # 主循环
        while True:
            frame = rtsp_handler.get_latest_frame()
            
            if frame is not None and args.show:
                cv2.imshow('RTSP Stream', frame)
                
                # 按ESC退出
                if cv2.waitKey(1) & 0xFF == 27:
                    break
                
            time.sleep(0.05)  # 20Hz检查
            
    except KeyboardInterrupt:
        logger.info('用户中断')
    finally:
        if args.show:
            cv2.destroyAllWindows()
        rtsp_handler.stop()