import threading
import time
import sys
import os

class MessageBus:
    def __init__(self):
        self.lock = threading.Lock()
        self.subscribers = {}

    def subscribe(self, topic, callback):
        with self.lock:
            self.subscribers.setdefault(topic, []).append(callback)

    def publish(self, topic, msg):
        with self.lock:
            callbacks = list(self.subscribers.get(topic, []))
        for cb in callbacks:
            try:
                cb(msg)
            except Exception:
                import traceback
                traceback.print_exc()

_bus = MessageBus()

_shutdown_event = threading.Event()

def init_node(name, anonymous=False):
    loginfo("init_node: %s" % name)

def is_shutdown():
    return _shutdown_event.is_set()

def shutdown():
    _shutdown_event.set()

def spin():
    try:
        while not is_shutdown():
            time.sleep(0.1)
    except KeyboardInterrupt:
        shutdown()

def loginfo(fmt, *args):
    text = fmt % args if args else fmt
    _logs.append(("INFO", text))
    print("[rospy INFO]", text)

def get_param(name, default=None):
    return _params.get(name, default)

def set_param(name, value):
    _params[name] = value

class Rate:
    def __init__(self, hz):
        self.sleep_time = 1.0 / float(hz) if hz > 0 else 0.0

    def sleep(self):
        time.sleep(self.sleep_time)

class Publisher:
    def __init__(self, topic, msg_type, queue_size=0):
        self.topic = topic

    def publish(self, msg):
        _bus.publish(self.topic, msg)
        # 记录发布的消息用于测试/检查
        _published.setdefault(self.topic, []).append(msg)

class Subscriber:
    def __init__(self, topic, msg_type, callback):
        _bus.subscribe(topic, callback)

# 日志和参数的简单存储
_logs = []
_params = {}

# 按话题记录发布的消息用于调试/测试
_published = {}

# 为测试运行器和演示程序公开总线
bus = _bus


