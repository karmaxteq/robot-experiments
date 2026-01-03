import os

# 统一的模拟配置 - 从环境变量读取

def _env_bool(name, default=False):
    v = os.getenv(name)
    if v is None:
        return default
    return v.lower() in ("1", "true", "yes", "on")

# 模拟硬件/串行延迟的延迟秒数
DEFAULT_DELAY = float(os.getenv("MOCK_DELAY", "0.002"))

# 全局调试标志
DEBUG = _env_bool("MOCK_DEBUG", False)

# 注入到模拟传感器读数中的噪声标准差（米）
NOISE_STD = float(os.getenv("MOCK_NOISE_STD", "0.0"))

# 在Rosmaster模拟中启用自动周期性报告
AUTO_REPORT_ENABLED = _env_bool("MOCK_AUTO_REPORT", True)

# 自动报告频率（Hz）
AUTO_REPORT_FREQ = float(os.getenv("MOCK_AUTO_REPORT_FREQ", "5.0"))
# 颜色选择器重试次数
PICKER_RETRIES = int(os.getenv("MOCK_PICKER_RETRIES", "2"))
# 颜色跟踪器过滤
FILTER_WINDOW = int(os.getenv("MOCK_FILTER_WINDOW", "5"))
FILTER_THRESHOLD = int(os.getenv("MOCK_FILTER_THRESHOLD", "3"))

# 生成的工件写入位置（地图等）
ARTIFACTS_DIR = os.getenv("MOCK_ARTIFACTS_DIR", os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'artifacts')))

def ensure_artifacts_dir():
    try:
        os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    except Exception:
        pass


