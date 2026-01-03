class LaserScan:
    def __init__(self, ranges=None, angle_min=0.0, angle_max=0.0, angle_increment=0.0):
        self.ranges = list(ranges) if ranges is not None else []
        self.angle_min = angle_min
        self.angle_max = angle_max
        self.angle_increment = angle_increment

class Image:
    def __init__(self, width=0, height=0, encoding='rgb8', data=b''):
        # 数据是原始字节或转换为字节的numpy数组
        self.width = int(width)
        self.height = int(height)
        self.encoding = encoding
        self.data = data


