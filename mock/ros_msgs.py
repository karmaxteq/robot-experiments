import json

class MotionMsg:
    def __init__(self, vx=0.0, vy=0.0, vz=0.0, battery=0.0):
        self.vx = float(vx)
        self.vy = float(vy)
        self.vz = float(vz)
        self.battery = float(battery)

    def to_dict(self):
        return {'vx': self.vx, 'vy': self.vy, 'vz': self.vz, 'battery': self.battery}

    def __str__(self):
        return json.dumps(self.to_dict())

class ImuMsg:
    def __init__(self, ax=0.0, ay=0.0, az=0.0, gx=0.0, gy=0.0, gz=0.0):
        self.ax = float(ax); self.ay = float(ay); self.az = float(az)
        self.gx = float(gx); self.gy = float(gy); self.gz = float(gz)

    def to_dict(self):
        return {'accel': [self.ax, self.ay, self.az], 'gyro': [self.gx, self.gy, self.gz]}

    def __str__(self):
        return json.dumps(self.to_dict())

class EncoderMsg:
    def __init__(self, encs):
        self.encs = list(encs)

    def to_dict(self):
        return {'encoders': list(self.encs)}

    def __str__(self):
        return json.dumps(self.to_dict())


