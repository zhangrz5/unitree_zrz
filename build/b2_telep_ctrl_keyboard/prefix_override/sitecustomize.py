import sys
if sys.prefix == '/usr':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = '/home/ruizhi/zrz/install/b2_telep_ctrl_keyboard'
