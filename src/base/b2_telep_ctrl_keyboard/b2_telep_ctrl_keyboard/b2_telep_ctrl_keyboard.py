import rclpy
import sys
import threading
from rclpy.node import Node
from unitree_api.msg import Request
import json
if sys.platform == 'win32':
    import msvcrt
else:
    import termios
    import tty  
"""
编写键盘控制节点，控制宇树机器人运动 
"""

# 添加ROBOT_SPORT_API_IDS字典，包含所有机器人运动API的ID常量
ROBOT_SPORT_API_IDS = {
    "DAMP": 1001,
    "BALANCESTAND": 1002,
    "STOPMOVE": 1003,
    "STANDUP": 1004,
    "STANDDOWN": 1005,
    "RECOVERYSTAND": 1006,
    "MOVE": 1008,
    "SWITCHGAIT": 1011,
    "BODYHEIGHT": 1013,
    "SPEEDLEVEL": 1015,
    "TRAJECTORYFOLLOW": 1018,
    "CONTINUOUSGAIT": 1019,
    "MOVETOPOS": 1036,
    "SWITCHMOVEMODE": 1038,
    "VISIONWALK": 1101,
    "HANDSTAND": 1039,
    "AUTORECOVERY_SET": 1040,
    "FREEWALK": 1045,
    "CLASSICWALK": 1049,
    "FASTWALK": 1050,
    "FREEEULER": 1051
}
sportMode={
    'p':ROBOT_SPORT_API_IDS["STOPMOVE"],
    'o':ROBOT_SPORT_API_IDS["STANDUP"],
    'i':ROBOT_SPORT_API_IDS["STANDDOWN"],
    'l':ROBOT_SPORT_API_IDS["BALANCESTAND"],

}
speedBindings={
    'r':(1.1,1.1),
    't':(0.9,0.9),
    'f':(1.1,0.9),
    'g':(0.9,1.1),
    'v':(1.0,1.1),
    'b':(1.0,0.9),
}
moveBindings={
    'w':(1.0,0.0,0.0,0.0),
    'a':(0.0,1.0,0.0,0.0),
    's':(-1.0,0.0,0.0,0.0),
    'd':(0.0,-1.0,0.0,0.0),
    'q':(0.0,0.0,1.0,0.0),
    'e':(0.0,0.0,-1.0,0.0),
}

class TeleopNode(Node):
    def __init__(self):
        super().__init__('b2_telep_ctrl_keyboard')
        self.declare_parameter('speed',0.6)
        self.declare_parameter('turn',0.6)
        self.pub = self.create_publisher(Request,'/api/sport/request',10)


def main():
    settings = saveTerminalSettings()
    rclpy.init()
    node = rclpy.create_node('b2_telep_ctrl_keyboard')
    node.declare_parameter('speed',0.6)
    node.declare_parameter('turn',0.6)
    pub = node.create_publisher(Request,'/api/sport/request',10)

    spinner=threading.Thread(target=rclpy.spin,args=(node,))
    spinner.start()
    
    speed=node.get_parameter('speed').value
    turn=node.get_parameter('turn').value
    x=0.0
    y=0.0
    api_id=ROBOT_SPORT_API_IDS["BALANCESTAND"]
    th=0.0
    status=0.0


    try:
        print(vels(speed,turn))
        while True:
            api_id=ROBOT_SPORT_API_IDS["MOVE"]
            key=getKey(settings)
            print(key)
            if key in moveBindings.keys():
                x=moveBindings[key][0]
                y=moveBindings[key][1]
                th=moveBindings[key][3]
                status=moveBindings[key][3]
            elif key in speedBindings.keys():
                speed=speed*speedBindings[key][0]
                turn=turn*speedBindings[key][1]
                print(vels(speed,turn))
                if(status==14):
                    print(msg) 
                status=(status+1)%15
            elif key in sportMode.keys():
                api_id=sportMode[key]   
            else:
                x=0.0
                y=0.0
                th=0.0
                api_id=ROBOT_SPORT_API_IDS["BALANCESTAND"]
                if(key=='\x03'):
                    break
            
            publish_request(pub,api_id,x*speed,y*speed,th*turn)
    
    except Exception as e:
        print(e)
    finally:
        publish_request(pub,ROBOT_SPORT_API_IDS["BALANCESTAND"])
        
        rclpy.shutdown()
        spinner.join()
        print("Done")
        resetTerminalSettings(settings)

def publish_request(pub,api_id,x=0.0,y=0.0,z=0.0):
    req=Request()
    req.header.identity.api_id=api_id
    req.parameter=json.dumps({"x":x,"y":y,"z":z})
    pub.publish(req) 

def vels(speed,turn):
    return "currently:\tspeed %s\tturn %s " % (speed,turn)

def saveTerminalSettings():
    if sys.platform == 'win32':
        return None
    else:
        fd = sys.stdin
        new_settings = termios.tcgetattr(fd)
        return new_settings
    
def resetTerminalSettings(settings):
    if sys.platform == 'win32':
        return
    else:
        fd = sys.stdin
        termios.tcsetattr(fd, termios.TCSANOW, settings)

def getKey(settings):
    if sys.platform == 'win32':
        key=msvcrt.getwch()
    else:
        tty.setraw(sys.stdin.fileno())
        key=sys.stdin.read(1)
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
    return key



if __name__ == '__main__':
    main()
