"""项目配置文件：集中管理所有可配置参数。"""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件（查找当前目录及父目录）
_dotenv_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=_dotenv_path)

# ── API 配置 ────────────────────────────────────────────────────────────────
DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

# ── 模型配置 ───────────────────────────────────────────────────────────────
DEFAULT_MODEL: str = os.getenv("DEFAULT_MODEL", "deepseek-chat")

MODEL_CONFIGS: dict = {
    "deepseek-chat": {
        "model_name": "deepseek-chat",
        "model_type": "openai",
        "base_url": DEEPSEEK_BASE_URL,
        "api_key": DEEPSEEK_API_KEY,
        "max_tokens": 4096,
        "temperature": 0.7,
    },
    "deepseek-reasoner": {
        "model_name": "deepseek-reasoner",
        "model_type": "openai",
        "base_url": DEEPSEEK_BASE_URL,
        "api_key": DEEPSEEK_API_KEY,
        "max_tokens": 8192,
        "temperature": 0.3,
    },
    "gpt-4o": {
        "model_name": "gpt-4o",
        "model_type": "openai",
        "base_url": OPENAI_BASE_URL,
        "api_key": OPENAI_API_KEY,
        "max_tokens": 4096,
        "temperature": 0.7,
    },
    "gpt-4o-mini": {
        "model_name": "gpt-4o-mini",
        "model_type": "openai",
        "base_url": OPENAI_BASE_URL,
        "api_key": OPENAI_API_KEY,
        "max_tokens": 4096,
        "temperature": 0.7,
    },
}

# ── Agent 配置 ─────────────────────────────────────────────────────────────
MAX_REACT_STEPS_PER_DAY: int = 8
MAX_TOTAL_REACT_STEPS: int = 64
LLM_TIMEOUT: int = 60  # 秒
TOOL_MAX_RETRIES: int = 3
TOOL_RETRY_BACKOFF: float = 1.0  # 秒

# ── 预算分配权重 ───────────────────────────────────────────────────────────
BUDGET_WEIGHTS: dict = {
    "flight": 0.35,
    "hotel": 0.30,
    "food": 0.15,
    "attraction": 0.10,
    "local_transport": 0.10,
}

# ── 路径配置 ───────────────────────────────────────────────────────────────
PROJECT_ROOT: Path = Path(__file__).parent.parent
BENCHMARK_ROOT: Path = PROJECT_ROOT / "benchmark" / "deepplanning"
DATA_DIR: Path = PROJECT_ROOT / "data"
EXPERIMENTS_DIR: Path = PROJECT_ROOT / "experiments"
RESULTS_DIR: Path = PROJECT_ROOT / "results"

# ── 评测配置 ───────────────────────────────────────────────────────────────
DEEPPLANNING_QUERY_ZH: Path = BENCHMARK_ROOT / "travelplanning" / "query_zh.json"
DEEPPLANNING_QUERY_EN: Path = BENCHMARK_ROOT / "travelplanning" / "query_en.json"

# ── API 限流配置 ───────────────────────────────────────────────────────────
RATE_LIMIT_CONFIGS: dict = {
    "deepseek-chat": {"rate": 10, "burst": 15},
    "deepseek-reasoner": {"rate": 5, "burst": 8},
    "gpt-4o": {"rate": 10, "burst": 15},
    "gpt-4o-mini": {"rate": 20, "burst": 30},
}

# ── 日志配置 ───────────────────────────────────────────────────────────────
import logging

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

def get_model_config(model_name: str) -> dict:
    """根据模型名获取配置，不存在则抛出异常。"""
    if model_name not in MODEL_CONFIGS:
        raise ValueError(f"未知模型: {model_name}，可选: {list(MODEL_CONFIGS.keys())}")
    return MODEL_CONFIGS[model_name]
