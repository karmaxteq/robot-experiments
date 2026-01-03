import time
import random
from . import config
import threading
from .std_msgs.msg import String as MockString
from . import rospy as mock_rospy

class Rosmaster:
    def __init__(self, car_type=1, com="/dev/mock", delay=.002, debug=False):
        self.car_type = car_type
        self.com = com
        # 允许从环境/配置中覆盖
        self.delay = float(getattr(config, 'DEFAULT_DELAY', delay))
        self.debug = bool(getattr(config, 'DEBUG', debug)) or bool(debug)
        self._logs = []
        self._battery = 120
        self._vx = 0.0
        self._servo_angles = {}
        # 读取自动报告标志
        self._auto_report = getattr(config, 'AUTO_REPORT_ENABLED', True)
        # 运动数据的噪声标准差
        self._noise_std = getattr(config, 'NOISE_STD', 0.0)
        # 自动报告控制
        self._report_freq = float(getattr(config, 'AUTO_REPORT_FREQ', 5.0))
        self._stop_event = threading.Event()
        self._report_thread = None
        if getattr(config, 'AUTO_REPORT_ENABLED', True):
            self._start_auto_report()

    def _start_auto_report(self):
        if self._report_thread is None:
            self._report_thread = threading.Thread(target=self._report_loop, daemon=True)
            self._report_thread.start()

    def _report_loop(self):
        # 发布结构化的自动报告到统一的话题
        while not self._stop_event.is_set():
            try:
                # 创建统一的自动报告
                motion = f"motion:{self._vx:.3f},battery:{self._battery/10.0:.2f}"
                ax, ay, az = self.get_accelerometer_data()
                gx, gy, gz = self.get_gyroscope_data()
                imu = f"acc:{ax:.3f},{ay:.3f},{az:.3f};gyro:{gx:.3f},{gy:.3f},{gz:.3f}"
                encoder = f"enc:{self.get_motor_encoder()}"

                # 发布到统一的自动报告话题
                report = f"{motion}|{imu}|{encoder}"
                mock_rospy.bus.publish('/rosmaster/auto_report', MockString(report))

                # 也发布到单独的话题以保持兼容性
                mock_rospy.bus.publish('/rosmaster/motion', MockString(motion))
                mock_rospy.bus.publish('/rosmaster/imu', MockString(imu))
                mock_rospy.bus.publish('/rosmaster/encoder', MockString(encoder))

            except Exception:
                pass
            time.sleep(self._report_freq)
            # JSON结构化话题以保持兼容性/更容易解析
            try:
                # 结构化消息发布
                from .ros_msgs import MotionMsg, ImuMsg, EncoderMsg
                motion_obj = MotionMsg(vx=self._vx, vy=0.0, vz=0.0, battery=self._battery/10.0)
                imu_obj = ImuMsg(ax=ax, ay=ay, az=az, gx=gx, gy=gy, gz=gz)
                encs = self.get_motor_encoder()
                enc_obj = EncoderMsg(encs)
                mock_rospy.bus.publish('/rosmaster/motion_struct', motion_obj)
                mock_rospy.bus.publish('/rosmaster/imu_struct', imu_obj)
                mock_rospy.bus.publish('/rosmaster/encoder_struct', enc_obj)
                # 也保留JSON字符串以保持兼容性
                import json
                mock_rospy.bus.publish('/rosmaster/motion_json', MockString(json.dumps(motion_obj.to_dict())))
            except Exception:
                pass
            # 编码器话题
            try:
                encs = self.get_motor_encoder()
                encs_s = ",".join(str(int(e)) for e in encs)
                mock_rospy.bus.publish('/rosmaster/encoder', MockString(encs_s))
            except Exception:
                pass
            time.sleep(1.0 / max(0.001, self._report_freq))

    def stop(self):
        # 停止后台线程
        try:
            self._stop_event.set()
            if self._report_thread is not None:
                self._report_thread.join(timeout=1.0)
        except Exception:
            pass

    def _log(self, *args):
        text = " ".join(str(a) for a in args)
        self._logs.append(text)
        if self.debug:
            print("[Rosmaster MOCK]", text)

    def set_beep(self, on_time):
        self._log("set_beep", on_time)
        time.sleep(self.delay)

    def set_pwm_servo(self, servo_id, angle):
        self._log("set_pwm_servo", servo_id, angle)
        self._servo_angles[servo_id] = max(0, min(180, int(angle)))
        time.sleep(self.delay)

    def set_motor(self, s1, s2, s3, s4):
        self._log("set_motor", s1, s2, s3, s4)
        self._vx = (s1 + s2 + s3 + s4) / 400.0
        time.sleep(self.delay)

    def set_car_motion(self, v_x, v_y, v_z):
        self._log("set_car_motion", v_x, v_y, v_z)
        self._vx = float(v_x)
        time.sleep(self.delay)

    def get_motion_data(self):
        # 如果配置了，则注入噪声
        if self._noise_std and self._noise_std > 0.0:
            nx = self._vx + random.gauss(0.0, self._noise_std)
            return nx, 0.0, 0.0
        return self._vx, 0.0, 0.0

    def get_battery_voltage(self):
        return self._battery / 10.0

    def get_uart_servo_angle(self, s_id):
        return self._servo_angles.get(s_id, -1)

    def set_pwm_servo_all(self, a1, a2, a3, a4):
        self._log("set_pwm_servo_all", a1, a2, a3, a4)
        for i, v in enumerate((a1, a2, a3, a4), start=1):
            if v == 255:
                self._servo_angles[i] = -1
            else:
                self._servo_angles[i] = max(0, min(180, int(v)))
        time.sleep(self.delay)

    def set_auto_report_state(self, enable, forever=False):
        self._log("set_auto_report_state", enable, forever)
        # 模拟启用/禁用定期报告（无操作）
        time.sleep(self.delay)

    def set_uart_servo(self, servo_id, pulse_value, run_time=500):
        # 接受脉冲值并转换为模拟的角度
        angle = int((pulse_value - 900) * 180 / (3100 - 900)) if 900 < pulse_value < 3100 else 90
        self._log("set_uart_servo", servo_id, pulse_value, run_time, "->angle", angle)
        self._servo_angles[servo_id] = max(0, min(180, int(angle)))
        time.sleep(self.delay)

    def set_uart_servo_angle(self, s_id, s_angle, run_time=500):
        self.set_uart_servo(s_id, int((s_angle / 180.0) * 2000 + 1000), run_time)

    def set_colorful_lamps(self, led_id, red, green, blue):
        self._log("set_colorful_lamps", led_id, red, green, blue)
        time.sleep(self.delay)

    def set_colorful_effect(self, effect, speed=255, parm=255):
        self._log("set_colorful_effect", effect, speed, parm)
        time.sleep(self.delay)

    def set_car_run(self, state, speed, adjust=False):
        self._log("set_car_run", state, speed, adjust)
        # 映射到简单的vx变化用于模拟
        if state == 1:  # 前进
            self._vx = float(speed) / 100.0
        elif state == 2:  # 后退
            self._vx = -float(speed) / 100.0
        else:
            self._vx = 0.0
        time.sleep(self.delay)

    def set_uart_servo_torque(self, enable):
        self._log("set_uart_servo_torque", enable)
        time.sleep(self.delay)

    def create_receive_threading(self):
        # 模拟：触发立即的报告序列（一次性）以模拟MCU响应
        self._log("create_receive_threading")
        try:
            # 立即运动报告
            motion = f"motion:{self._vx:.3f},battery:{self._battery/10.0:.2f}"
            mock_rospy.bus.publish('/rosmaster/motion', MockString(motion))
            # 立即IMU报告
            ax, ay, az = self.get_accelerometer_data()
            gx, gy, gz = self.get_gyroscope_data()
            imu = f"acc:{ax:.3f},{ay:.3f},{az:.3f};gyro:{gx:.3f},{gy:.3f},{gz:.3f}"
            mock_rospy.bus.publish('/rosmaster/imu', MockString(imu))
            # 立即编码器报告
            encs = self.get_motor_encoder()
            encs_s = ",".join(str(int(e)) for e in encs)
            mock_rospy.bus.publish('/rosmaster/encoder', MockString(encs_s))
        except Exception:
            pass
        time.sleep(self.delay)

    def get_uart_servo_angle_array(self):
        # 返回6个舵机的角度
        return [self._servo_angles.get(i, -1) for i in range(1, 7)]

    # 额外的传感器获取器
    def get_accelerometer_data(self):
        # 返回ax, ay, az (m/s^2)
        ax = 0.0 + random.gauss(0, self._noise_std)
        ay = 0.0 + random.gauss(0, self._noise_std)
        az = 9.8 + random.gauss(0, self._noise_std)
        return ax, ay, az

    def get_gyroscope_data(self):
        gx = random.gauss(0, self._noise_std)
        gy = random.gauss(0, self._noise_std)
        gz = random.gauss(0, self._noise_std)
        return gx, gy, gz

    def get_magnetometer_data(self):
        mx = random.gauss(0, self._noise_std)
        my = random.gauss(0, self._noise_std)
        mz = random.gauss(0, self._noise_std)
        return mx, my, mz

    def get_imu_attitude_data(self, ToAngle=True):
        # 返回横滚、俯仰、偏航
        roll = 0.0
        pitch = 0.0
        yaw = 0.0
        if ToAngle:
            return roll, pitch, yaw
        else:
            return roll, pitch, yaw

    def get_motor_encoder(self):
        # 返回四个编码器值
        return tuple(self._encoders) if hasattr(self, '_encoders') else (0, 0, 0, 0)

    def get_motion_pid(self):
        # 返回[kp, ki, kd]模拟值
        return [0.0, 0.0, 0.0]

    def get_version(self):
        return 3.3

    # 配置设置器（存根）
    def set_pid_param(self, kp, ki, kd, forever=False):
        self._log("set_pid_param", kp, ki, kd, forever)
        time.sleep(self.delay)

    def set_yaw_pid_param(self, kp, ki, kd, forever=False):
        self._log("set_yaw_pid_param", kp, ki, kd, forever)
        time.sleep(self.delay)

    def set_car_type(self, car_type):
        self._log("set_car_type", car_type)
        self.car_type = car_type
        time.sleep(self.delay)

    def set_uart_servo_id(self, servo_id):
        self._log("set_uart_servo_id", servo_id)
        time.sleep(self.delay)

    def set_uart_servo_offset(self, servo_id):
        self._log("set_uart_servo_offset", servo_id)
        time.sleep(self.delay)

    def set_akm_default_angle(self, angle, forever=False):
        self._log("set_akm_default_angle", angle, forever)
        time.sleep(self.delay)

    def set_akm_steering_angle(self, angle, ctrl_car=False):
        self._log("set_akm_steering_angle", angle, ctrl_car)
        time.sleep(self.delay)

    def reset_flash_value(self):
        self._log("reset_flash_value")
        time.sleep(self.delay)

    def reset_car_state(self):
        self._log("reset_car_state")
        time.sleep(self.delay)


