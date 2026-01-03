#!/usr/bin/env python3
import os
import sys
import time
import threading

HERE = os.path.dirname(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(HERE), '..'))
COMMON_MOCK = os.path.abspath(os.path.join(os.path.dirname(HERE), 'mock'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
if COMMON_MOCK not in sys.path:
    sys.path.insert(0, COMMON_MOCK)

import rospy
from std_msgs.msg import String, Int16
import config as mock_config
from experiments.mock import config as global_mock_config
import os
from collections import deque
import json

class ColorPicker:
    def __init__(self):
        rospy.init_node('color_picker_node')
        self.pub_cmd = rospy.Publisher('/serial_servo/angle', Int16, queue_size=1)
        self.pub_motor = rospy.Publisher('/motor_cmd', Int16, queue_size=1)
        # 支持简单字符串检测（传统/演示）和来自CV节点的结构化检测
        rospy.Subscriber('/depth_camera/color_detect', String, self.detect_cb)
        rospy.Subscriber('/depth_camera/detections', String, self.detections_json_cb)
        rospy.Subscriber('/depth', Int16, self.depth_cb)
        # 可选的导航发布器，用于更平滑的接近/转向
        try:
            from experiments.mock.std_msgs.msg import String as MockString
            self.pub_nav = rospy.Publisher('/navigation/cmd', MockString, queue_size=1)
        except Exception:
            # 如果mock模块不可用，则回退到原始字符串发布器
            self.pub_nav = rospy.Publisher('/navigation/cmd', String, queue_size=1)
        rospy.loginfo("颜色选择器节点已启动")
        self.last_depth_cm = None
        # 过滤状态，在尝试抓取之前确认稳定的检测
        self.filter_window = getattr(mock_config, 'FILTER_WINDOW', 5)
        self.filter_threshold = getattr(mock_config, 'FILTER_THRESHOLD', 3)
        self._recent_detections = deque(maxlen=self.filter_window)
        self._detections_lock = threading.Lock()
        # 最新的结构化检测信息（如果可用）
        self.last_centroid = None
        self.last_image_width = int(getattr(mock_config, 'IMAGE_WIDTH', 640))
        self.last_detection_ts = None
        # 工作线程状态
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_stop = threading.Event()
        self._state = 'idle'  # 空闲、接近中、抓取中、返回中
        self._target_color = None
        self._last_action_report = None
        self._worker_thread.start()
        # PID控制状态
        self.pid_state = {
            'depth_integral': 0.0,
            'angular_integral': 0.0,
            'prev_depth_error': 0.0,
            'prev_angular_error': 0.0,
            'prev_time': time.time(),
            'approach_history': []  # 存储接近轨迹
        }
        # 确保artifacts目录存在
        try:
            mock_config.ensure_artifacts_dir()
        except Exception:
            pass

    def detect_cb(self, msg):
        """
        增强的简单字符串颜色标签处理器，具有改进的稳定性检测。
        """
        color = None
        try:
            color = str(msg.data)
        except Exception:
            color = None
        rospy.loginfo("检测到颜色（简单）：%s", color)

        # 使用时间一致性的增强稳定性检测
        with self._detections_lock:
            current_time = time.time()
            self._recent_detections.append({'color': color, 'ts': current_time})

            # 移除旧检测（超出时间窗口）
            time_window = 2.0  # 2秒时间窗口
            self._recent_detections = [
                d for d in self._recent_detections
                if current_time - d['ts'] <= time_window
            ]

            if len(self._recent_detections) < 3:
                return  # 需要最少样本以保证稳定性

            # 高级稳定性指标
            stability_score = self._compute_detection_stability()

            # 基于置信度的决策
            confidence_threshold = max(0.7, self.filter_threshold / len(self._recent_detections))

            if stability_score >= confidence_threshold:
                most_common_color = self._get_most_stable_color()
                if most_common_color:
                    # 额外验证：检查时间一致性
                    temporal_consistency = self._check_temporal_consistency(most_common_color)
                    if temporal_consistency:
                        if self._state == 'idle' or self._target_color != most_common_color:
                            rospy.loginfo("增强的稳定检测：%s (稳定性=%.2f, 时间=%.2f)",
                                        most_common_color, stability_score, temporal_consistency)
                            self._target_color = most_common_color
                            self._state = 'approaching'
                    else:
                        rospy.loginfo("检测在时间上不一致：%s", most_common_color)
            else:
                if stability_score < 0.3:
                    # 如果非常不稳定则重置状态
                    if self._state == 'approaching':
                        self._state = 'idle'
                        self._target_color = None
                rospy.loginfo("检测不稳定：%s (稳定性=%.2f)", color, stability_score)

    def detections_json_cb(self, msg):
        """
        来自CV节点的结构化检测处理器。
        期望的负载：JSON字符串 {'detections':[{'color':..., 'area':..., 'centroid':[x,y], 'depth_mm':...}, ...]}
        我们选择面积最大的检测，并将其输入到与简单标签相同的稳定性过滤器中。
        如果存在depth_mm，我们会更新`last_depth_cm`（转换后的），以便接近逻辑可以使用它。
        """
        try:
            payload = json.loads(msg.data)
            dets = payload.get('detections', []) if isinstance(payload, dict) else []
            if not dets:
                rospy.logdebug("结构化负载中没有检测结果")
                return
            # 选择面积最大的检测结果
            best = max(dets, key=lambda d: float(d.get('area', 0.0)))
            color = best.get('color')
            depth_mm = best.get('depth_mm', None)
            centroid = best.get('centroid', None)
            # 记录结构化质心和时间戳以进行导航控制
            if centroid and isinstance(centroid, (list, tuple)) and len(centroid) >= 1:
                try:
                    self.last_centroid = (int(centroid[0]), int(centroid[1]) if len(centroid) > 1 else 0)
                    self.last_detection_ts = time.time()
                except Exception:
                    self.last_centroid = None
            # 如果检测结果包含图像宽度/高度覆盖，则记录现有值
            if isinstance(payload, dict):
                if payload.get('image_width'):
                    try:
                        self.last_image_width = int(payload.get('image_width'))
                    except Exception:
                        pass
            if depth_mm is not None:
                try:
                    # 转换为厘米并更新接近循环使用的最后一个深度值
                    self.last_depth_cm = int(depth_mm / 10)
                except Exception:
                    pass
            rospy.loginfo("检测到颜色（json）：%s depth_mm=%s", color, str(depth_mm))
            # 将检测结果推送到最近缓冲区并检查是否稳定（重用与detect_cb相同的逻辑）
            with self._detections_lock:
                self._recent_detections.append({'color': color, 'ts': time.time()})
                counts = {}
                for d in self._recent_detections:
                    counts[d['color']] = counts.get(d['color'], 0) + 1
                most_common_color, most_common_count = None, 0
                for k, v in counts.items():
                    if v > most_common_count:
                        most_common_color, most_common_count = k, v
            if most_common_color and most_common_count >= self.filter_threshold:
                if self._state == 'idle' or self._target_color != most_common_color:
                    rospy.loginfo("稳定的结构化检测已确认：%s (计数=%d)", most_common_color, most_common_count)
                    self._target_color = most_common_color
                    self._state = 'approaching'
        except Exception as e:
            rospy.logdebug("解析检测结果JSON失败：%s", e)

    def depth_cb(self, msg):
        try:
            self.last_depth_cm = int(msg.data)
        except Exception:
            self.last_depth_cm = None

    def _worker_loop(self):
        """
        后台工作线程，当稳定的目标颜色可用时，执行接近、抓取和返回序列。
        """
        pick_distance_cm = 60  # 决定我们足够接近进行抓取的阈值
        try:
            max_retries = int(getattr(global_mock_config, 'PICKER_RETRIES', 2))
        except Exception:
            max_retries = 2
        while not rospy.is_shutdown() and not self._worker_stop.is_set():
            try:
                if self._state == 'idle' or self._target_color is None:
                    time.sleep(0.05)
                    continue
                # 接近中
                if self._state == 'approaching':
                    rospy.loginfo("正在接近目标颜色 %s", self._target_color)
                    approach_start = time.time()
                    approach_actions = []
                    approached = False
                    # 使用自适应增益的增强PID控制
                    # 基于当前状态和性能历史的自适应PID参数。
                    pid_params = self._get_adaptive_pid_params()
                    kp_depth = pid_params['kp_depth']
                    ki_depth = pid_params['ki_depth']
                    kd_depth = pid_params['kd_depth']
                    kp_angular = pid_params['kp_angular']
                    ki_angular = pid_params['ki_angular']
                    kd_angular = pid_params['kd_angular']

                    max_linear = int(getattr(mock_config, 'MAX_LINEAR_MM_S', 400))
                    max_angular = float(getattr(mock_config, 'MAX_ANGULAR_DEG_S', 90.0))
                    desired_distance_mm = pick_distance_cm * 10

                    # 初始化PID状态
                    depth_integral = 0.0
                    angular_integral = 0.0
                    prev_depth_error = 0.0
                    prev_angular_error = 0.0
                    prev_time = time.time()
                    # 接近循环：当质心/深度可用时，优先使用结构化导航命令
                    while not rospy.is_shutdown():
                        depth_cm = self.last_depth_cm
                        depth_mm = None if depth_cm is None else int(depth_cm * 10)
                        approach_actions.append({'ts': time.time(), 'depth_cm': depth_cm, 'centroid': self.last_centroid})
                        # 成功检查
                        if depth_cm is not None and depth_cm <= pick_distance_cm:
                            approached = True
                            break
                        # 如果我们有质心信息，则发布导航命令以进行线性/角度控制
                        if self.last_centroid is not None and (time.time() - (self.last_detection_ts or 0.0)) < 1.0:
                            try:
                                current_time = time.time()
                                dt = current_time - self.pid_state['prev_time']

                                cx = float(self.last_centroid[0])
                                img_w = float(self.last_image_width or 640)
                                angular_error = (cx - img_w / 2.0) / (img_w / 2.0)  # -1..1 归一化

                                # 深度误差计算
                                depth_error = 0.0
                                if depth_mm is not None:
                                    depth_error = float(depth_mm) - float(desired_distance_mm)
                                    depth_error /= 1000.0  # 归一化到米

                                # 计算PID控制
                                depth_output, angular_output = self._compute_pid_control(depth_error, angular_error, dt)

                                # 转换为电机命令
                                linear = -depth_output * 1000  # 转换回mm/s
                                angular = -angular_output * max_angular

                                # 使用速度限制的平滑控制
                                linear = self._smooth_velocity(linear, max_linear, 'linear')
                                angular = self._smooth_velocity(angular, max_angular, 'angular')

                                # 限制输出
                                linear = max(-max_linear, min(max_linear, int(linear)))
                                angular = max(-max_angular, min(max_angular, float(angular)))

                                cmd = {'linear_mm_s': int(linear), 'angular_deg_s': float(angular)}
                                self.pub_nav.publish(String(json.dumps(cmd)))
                            except Exception as e:
                                rospy.logdebug("PID控制失败，回退到基本控制：%s", e)
                                # 如果导航发布失败，则回退到原始电机控制
                                self.pub_motor.publish(Int16(100))
                        else:
                            # 没有可用的结构化检测 — 回退到简单的向前电机控制
                            self.pub_motor.publish(Int16(100))
                        # 超时保护
                        if time.time() - approach_start > float(getattr(mock_config, 'APPROACH_TIMEOUT', 8.0)):
                            break
                        time.sleep(0.05)
                    # 停止运动：停止导航和电机
                    try:
                        self.pub_nav.publish(String(json.dumps({'linear_mm_s': 0, 'angular_deg_s': 0})))
                    except Exception:
                        pass
                    self.pub_motor.publish(Int16(0))
                    if not approached:
                        rospy.loginfo("接近失败：深度=%s", str(self.last_depth_cm))
                        # 重置并进入空闲状态
                        self._target_color = None
                        self._state = 'idle'
                        time.sleep(0.1)
                        continue
                    # 继续进行抓取
                    self._state = 'grabbing'
                # 抓取中
                if self._state == 'grabbing':
                    rospy.loginfo("正在尝试抓取 %s", self._target_color)
                    attempts = []
                    success = False
                    for attempt in range(1, max_retries + 1):
                        depth_before = self.last_depth_cm
                        action_approach = {'name': 'approach', 'depth_before_cm': depth_before, 'timestamp': time.time()}
                        # 使用质心进行最终对准步骤（如果可用）
                        try:
                            if self.last_centroid and (time.time() - (self.last_detection_ts or 0.0)) < 1.0:
                                cx = float(self.last_centroid[0])
                                img_w = float(self.last_image_width or 640)
                                dx = (cx - img_w / 2.0) / (img_w / 2.0)  # -1..1
                                # 抓取前的小角度旋转以居中对准
                                if abs(dx) > 0.05:
                                    ang_sign = -1.0 if dx > 0 else 1.0
                                    rot_cmd = {'linear_mm_s': 0, 'angular_deg_s': float(ang_sign * min(20.0, abs(dx) * 90.0))}
                                    try:
                                        self.pub_nav.publish(String(json.dumps(rot_cmd)))
                                    except Exception:
                                        # 回退到电机转向：通过发布+/-100短时间来实现小角度旋转
                                        self.pub_motor.publish(Int16(100 if ang_sign > 0 else -100))
                                        time.sleep(0.12)
                                        self.pub_motor.publish(Int16(0))
                                    time.sleep(0.08)
                        except Exception:
                            pass
                        # 触发舵机进行抓取（具体动作）
                        grip_angle = int(getattr(mock_config, 'GRIPPER_CLOSE_ANGLE', 90))
                        self.pub_cmd.publish(Int16(grip_angle))
                        action_grip = {'name': 'grip', 'servo_angle': grip_angle, 'timestamp': time.time()}
                        # 通过深度读数评估成功（启发式）
                        if depth_before is not None:
                            success = (depth_before <= pick_distance_cm)
                        else:
                            success = False
                        action_lift = {'name': 'lift', 'result': 'SUCCESS' if success else 'FAIL', 'timestamp': time.time()}
                        attempt_entry = {
                            'attempt': attempt,
                            'depth_cm': depth_before,
                            'actions': [action_approach, action_grip, action_lift],
                            'result': 'SUCCESS' if success else 'FAIL',
                            'timestamp': time.time()
                        }
                        attempts.append(attempt_entry)
                        if success:
                            break
                        time.sleep(0.1)
                    # 写入artifact报告（附加包含尝试次数的JSON行）
                    try:
                        rpt_dir = mock_config.ARTIFACTS_DIR
                        os.makedirs(rpt_dir, exist_ok=True)
                        rpt_file = os.path.join(rpt_dir, 'color_pick_report.jsonl')
                        entry = {'color': self._target_color, 'attempts': attempts}
                        with open(rpt_file, 'a') as f:
                            f.write(json.dumps(entry) + "\n")
                    except Exception:
                        pass
                    # 记录最后动作
                    self._last_action_report = {'color': self._target_color, 'attempts': attempts, 'success': success}
                    if success:
                        rospy.loginfo("抓取成功 %s", self._target_color)
                        self._state = 'returning'
                    else:
                        rospy.loginfo("抓取失败 %s", self._target_color)
                        # 中止并进入空闲状态
                        self._target_color = None
                        self._state = 'idle'
                    # 下次尝试前的小延迟
                    time.sleep(0.05)
                # 返回中
                if self._state == 'returning':
                    rospy.loginfo("正在返回，携带颜色 %s", self._target_color)
                    # 具体的返回运动：反向电机固定持续时间
                    self.pub_motor.publish(Int16(-150))
                    time.sleep(0.45)
                    self.pub_motor.publish(Int16(0))
                    # 执行抓取后的动作A/B/C作为具体的执行器命令
                    try:
                        # 动作A：轻微张开夹爪（释放以显示动作）
                        open_angle = int(getattr(mock_config, 'GRIPPER_OPEN_ANGLE', 30))
                        self.pub_cmd.publish(Int16(open_angle))
                        rospy.loginfo("动作A：设置夹爪到 %d", open_angle)
                        time.sleep(0.18)
                        # 动作B：短距离向前推动
                        self.pub_motor.publish(Int16(100))
                        time.sleep(0.18)
                        self.pub_motor.publish(Int16(0))
                        rospy.loginfo("动作B：向前推动")
                        # 动作C：摆动夹爪+小角度旋转
                        self.pub_cmd.publish(Int16(open_angle + 20))
                        # 原地小角度旋转
                        self.pub_motor.publish(Int16(-120))
                        time.sleep(0.12)
                        self.pub_motor.publish(Int16(0))
                        self.pub_cmd.publish(Int16(open_angle))
                        rospy.loginfo("动作C：摆动并旋转")
                    except Exception as e:
                        rospy.loginfo("抓取后动作失败：%s", e)
                    # 重置状态
                    self._target_color = None
                    self._state = 'idle'
            except Exception:
                import traceback
                traceback.print_exc()
                # 异常时小延迟以避免忙循环
                time.sleep(0.1)

    def _get_adaptive_pid_params(self):
        """
        基于当前状态和性能历史的自适应PID参数。
        """
        base_params = {
            'kp_depth': 0.5,
            'ki_depth': 0.01,
            'kd_depth': 0.1,
            'kp_angular': 0.8,
            'ki_angular': 0.02,
            'kd_angular': 0.15
        }

        try:
            # 基于接近历史的自适应增益
            if hasattr(self, 'pid_state') and self.pid_state['approach_history']:
                history = self.pid_state['approach_history'][-10:]  # 最后10个样本

                # 分析振荡（误差的导数）
                depth_errors = [h.get('depth_error', 0) for h in history]
                angular_errors = [h.get('angular_error', 0) for h in history]

                if len(depth_errors) > 3:
                    # 如果振荡则降低P增益
                    depth_derivatives = np.diff(depth_errors)
                    if np.std(depth_derivatives) > np.mean(np.abs(depth_errors)) * 0.5:
                        base_params['kp_depth'] *= 0.7  # 降低P增益
                        base_params['kd_depth'] *= 1.2  # 增加D增益

                if len(angular_errors) > 3:
                    angular_derivatives = np.diff(angular_errors)
                    if np.std(angular_derivatives) > np.mean(np.abs(angular_errors)) * 0.5:
                        base_params['kp_angular'] *= 0.7
                        base_params['kd_angular'] *= 1.2

                # 自适应积分饱和预防
                if abs(self.pid_state.get('depth_integral', 0)) > 100:
                    base_params['ki_depth'] *= 0.5
                if abs(self.pid_state.get('angular_integral', 0)) > 50:
                    base_params['ki_angular'] *= 0.5

        except Exception:
            pass  # 出错时使用基础参数

        return base_params

    def _compute_pid_control(self, depth_error, angular_error, dt):
        """
        计算具有积分饱和预防的PID控制输出。
        """
        # 深度控制
        depth_integral = self.pid_state['depth_integral'] + depth_error * dt
        depth_derivative = (depth_error - self.pid_state['prev_depth_error']) / dt if dt > 0 else 0

        # 深度积分的反饱和
        integral_limit = 200.0
        depth_integral = max(-integral_limit, min(integral_limit, depth_integral))

        pid_params = self._get_adaptive_pid_params()
        depth_output = (pid_params['kp_depth'] * depth_error +
                       pid_params['ki_depth'] * depth_integral +
                       pid_params['kd_depth'] * depth_derivative)

        # 角度控制
        angular_integral = self.pid_state['angular_integral'] + angular_error * dt
        angular_derivative = (angular_error - self.pid_state['prev_angular_error']) / dt if dt > 0 else 0

        # 角度积分的反饱和
        angular_integral_limit = 100.0
        angular_integral = max(-angular_integral_limit, min(angular_integral_limit, angular_integral))

        angular_output = (pid_params['kp_angular'] * angular_error +
                         pid_params['ki_angular'] * angular_integral +
                         pid_params['kd_angular'] * angular_derivative)

        # 更新状态
        self.pid_state['depth_integral'] = depth_integral
        self.pid_state['angular_integral'] = angular_integral
        self.pid_state['prev_depth_error'] = depth_error
        self.pid_state['prev_angular_error'] = angular_error
        self.pid_state['prev_time'] = time.time()

        # 存储在历史记录中以进行自适应
        self.pid_state['approach_history'].append({
            'depth_error': depth_error,
            'angular_error': angular_error,
            'depth_output': depth_output,
            'angular_output': angular_output,
            'timestamp': time.time()
        })

        # 保持历史记录有界
        if len(self.pid_state['approach_history']) > 50:
            self.pid_state['approach_history'] = self.pid_state['approach_history'][-50:]

        return depth_output, angular_output

    def _smooth_velocity(self, target_velocity, max_velocity, control_type):
        """
        平滑速度变化以防止突兀运动。
        """
        if not hasattr(self, '_velocity_history'):
            self._velocity_history = {'linear': [], 'angular': []}

        history = self._velocity_history[control_type]
        history.append(target_velocity)

        # 只保留最近的历史记录
        if len(history) > 5:
            history.pop(0)

        # 应用指数平滑
        if len(history) >= 2:
            alpha = 0.3  # 平滑因子
            smoothed = history[-2] * (1 - alpha) + target_velocity * alpha
        else:
            smoothed = target_velocity

        # 应用加速度限制
        max_accel = max_velocity * 0.5  # 最大加速度作为最大速度的一部分
        if hasattr(self, '_prev_smoothed_velocity'):
            prev_vel = self._prev_smoothed_velocity.get(control_type, 0)
            vel_change = smoothed - prev_vel
            if abs(vel_change) > max_accel:
                smoothed = prev_vel + max_accel * (1 if vel_change > 0 else -1)

        # 更新历史记录
        if not hasattr(self, '_prev_smoothed_velocity'):
            self._prev_smoothed_velocity = {}
        self._prev_smoothed_velocity[control_type] = smoothed

        return smoothed

    def _compute_detection_stability(self):
        """
        使用多种指标计算检测稳定性。
        """
        if len(self._recent_detections) < 3:
            return 0.0

        colors = [d['color'] for d in self._recent_detections]
        timestamps = [d['ts'] for d in self._recent_detections]

        # 指标1：多数投票比率
        color_counts = {}
        for color in colors:
            color_counts[color] = color_counts.get(color, 0) + 1

        max_count = max(color_counts.values())
        majority_ratio = max_count / len(colors)

        # 指标2：时间一致性（平滑度）
        temporal_score = 1.0
        if len(colors) > 1:
            transitions = sum(1 for i in range(1, len(colors)) if colors[i] != colors[i-1])
            transition_ratio = transitions / (len(colors) - 1)
            temporal_score = 1.0 - transition_ratio  # 较低的转换次数=更高的连续性

        # 指标3：最近性加权（最近的检测更重要）
        recency_weights = []
        current_time = timestamps[-1]
        for ts in timestamps:
            age = current_time - ts
            weight = max(0.1, 1.0 - age / 2.0)  # 在2秒内线性衰减
            recency_weights.append(weight)

        weighted_majority = 0.0
        total_weight = sum(recency_weights)
        if total_weight > 0:
            for i, color in enumerate(colors):
                if color == max(color_counts, key=color_counts.get):
                    weighted_majority += recency_weights[i]
            weighted_majority /= total_weight

        # 使用权重组合指标
        stability_score = (majority_ratio * 0.4 + temporal_score * 0.3 + weighted_majority * 0.3)

        return stability_score

    def _get_most_stable_color(self):
        """
        基于当前检测历史获取最稳定的颜色。
        """
        if not self._recent_detections:
            return None

        color_scores = {}
        current_time = self._recent_detections[-1]['ts']

        for detection in self._recent_detections:
            color = detection['color']
            age = current_time - detection['ts']
            weight = max(0.1, 1.0 - age / 2.0)

            if color not in color_scores:
                color_scores[color] = 0.0
            color_scores[color] += weight

        if color_scores:
            return max(color_scores, key=color_scores.get)
        return None

    def _check_temporal_consistency(self, target_color, window_size=5):
        """
        检查目标颜色是否在最近的历史中被一致检测到。
        """
        if len(self._recent_detections) < window_size:
            return False

        recent_detections = self._recent_detections[-window_size:]
        consistent_count = sum(1 for d in recent_detections if d['color'] == target_color)

        return consistent_count >= window_size * 0.8  # 需要80%的一致性

    def stop(self):
        self._worker_stop.set()
        try:
            self._worker_thread.join(timeout=0.5)
        except Exception:
            pass

def main():
    node = ColorPicker()
    rospy.spin()

if __name__ == '__main__':
    main()


