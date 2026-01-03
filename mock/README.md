实验的统一模拟
===========================

位置
--------
`experiments/mock/`

目的
-------
此目录包含ROS（rospy）、常见消息类型和Rosmaster硬件库的统一轻量级模拟。
它被实验的演示和测试脚本使用，以便它们可以在没有完整ROS安装或物理硬件的情况下运行。

如何使用
----------
使用模拟有三种方法：

- 添加到PYTHONPATH：

  ```bash
  export PYTHONPATH=/path/to/project/experiments/mock:$PYTHONPATH
  python3 experiments/exp1_firmware/scripts/run_buzzer_demo.py
  ```

- 或者让演示脚本自动包含模拟：大多数演示脚本在运行时插入统一模拟路径（它们设置`COMMON_MOCK`），因此您可以直接运行它们：

  ```bash
  python3 experiments/exp1_firmware/scripts/run_buzzer_demo.py
  ```

- 使用帮助脚本运行所有带有模拟的演示：

  ```bash
  python3 experiments/exp2_lidar/scripts/run_all_exp2_demos.py
  ```

提供的模块/API
----------------------
- `rospy`（轻量级）：init_node、Publisher、Subscriber、spin、shutdown、loginfo、params、bus
- `std_msgs.msg`：`Int16`、`String`
- `geometry_msgs.msg`：`Vector3`、`Twist`
- `sensor_msgs.msg`：`LaserScan`
- `serial`：`Serial`模拟，将写入捕获到`.written`
- `Rosmaster_Lib`：简化的`Rosmaster`类，具有常用的方法（set_beep、set_pwm_servo、set_motor、set_car_motion等）

兼容性说明
-------------------
- 模拟是有意设计为最小化的。它提供了实验演示和测试脚本使用的接口。它不是完整ROS安装的直接替代品。
- 如果您需要额外的ROS消息或API（例如tf、nav_msgs），我们可以相应地扩展模拟。

扩展模拟
------------------
在`experiments/mock/`下添加模块，遵循相同的结构：

- `rospy.py` - 消息总线、发布/订阅、日志记录
- `std_msgs/msg.py` - 消息类型的简单类
- `...` 等。

映射到`py_install/Rosmaster_Lib`
------------------------------------
`experiments/mock/Rosmaster_Lib.py`实现了原始API的简化子集，以便演示可以练习典型行为。如果您想要完全匹配，请参考`py_install/Rosmaster_Lib/Rosmaster_Lib.py`，我们可以实现额外的函数。

配置
-------------
模拟通过环境变量接受配置（或通过导入`experiments.mock.config`）：

- `MOCK_DELAY`（浮点数）：硬件/串行延迟秒数（默认0.002）
- `MOCK_DEBUG`（布尔）：启用调试日志记录（默认False）
- `MOCK_NOISE_STD`（浮点数）：注入到Rosmaster模拟返回的运动数据中的标准差（米）（默认0.0）
- `MOCK_AUTO_REPORT`（布尔）：启用模拟自动报告（默认True）
- `MOCK_ARTIFACTS_DIR`（路径）：写入生成工件（地图）的目录（默认`experiments/artifacts`）

示例：

```bash
export MOCK_DEBUG=1
export MOCK_DELAY=0.01
python3 experiments/exp2_lidar/scripts/run_gmapping_demo.py
```


