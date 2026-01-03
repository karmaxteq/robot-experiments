class Vector3:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

class Twist:
    def __init__(self):
        self.linear = Vector3()
        self.angular = Vector3()


