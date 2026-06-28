"""TravelAgent 包入口：支持多种运行模式。

用法:
    python -m src                  # 控制台交互模式（默认）
    python -m src --web            # 启动 Streamlit Web 界面（默认端口 7860）
    python -m src --web --port 8501  # 自定义端口
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).parent.parent
WEB_UI_PATH = PROJECT_ROOT / "src" / "ui" / "web_ui.py"


def _run_console() -> None:
    """运行控制台交互模式。"""
    from src.ui.console_ui import main

    main()


def _run_web(port: int = 7860, host: str = "localhost") -> None:
    """启动 Streamlit Web 界面。

    使用 subprocess 调用 streamlit run，避免直接 import 触发
    set_page_config / set_infer_option 等只能在主入口执行的副作用。
    """
    if not WEB_UI_PATH.exists():
        print(f"[错误] 找不到 Web UI 文件: {WEB_UI_PATH}")
        sys.exit(1)

    print("=" * 60)
    print("🚀 TravelAgent Web UI 启动中...")
    print(f"   入口文件: {WEB_UI_PATH.relative_to(PROJECT_ROOT)}")
    print(f"   端口:     {port}")
    print(f"   浏览器:   http://{host}:{port}")
    print("=" * 60)

    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(WEB_UI_PATH),
        "--server.port",
        str(port),
        "--server.address",
        host,
        "--server.headless",
        "true",  # 跳过首次启动的邮箱注册弹窗
        "--browser.gatherUsageStats",
        "false",
        "--theme.base",
        "light",
        "--theme.primaryColor",
        "#6366F1",
        "--client.toolbarMode",
        "minimal",
        "--client.showErrorDetails",
        "true",
    ]

    try:
        subprocess.run(cmd, cwd=str(PROJECT_ROOT), check=False)
    except FileNotFoundError:
        print("[错误] 未找到 streamlit，请先安装：pip install streamlit")
        sys.exit(1)


def main() -> None:
    """解析命令行参数，分发到对应模式。"""
    parser = argparse.ArgumentParser(
        prog="python -m src",
        description="TravelAgent 智能差旅规划系统",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="启动 Streamlit Web 界面（默认端口 7860）",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=7860,
        help="Web 模式下的端口（默认 7860）",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="localhost",
        help="Web 模式下的监听地址（默认 localhost）",
    )
    args = parser.parse_args()

    if args.web:
        _run_web(port=args.port, host=args.host)
    else:
        _run_console()


if __name__ == "__main__":
    main()