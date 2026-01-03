class Serial:
    def __init__(self, port, baudrate, timeout=None):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.written = []

    def write(self, data):
        try:
            self.written.append(data.decode('utf-8') if isinstance(data, (bytes, bytearray)) else str(data))
        except Exception:
            self.written.append(str(data))

    def close(self):
        pass


