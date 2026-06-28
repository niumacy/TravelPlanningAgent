"""命令行交互界面。"""

from __future__ import annotations

import sys
import logging
from typing import Any

from src.enhanced_agent import EnhancedTravelAgent
from src.coordinator import Coordinator
from src.preference_agent import PreferenceAgent
from src.budget_agent import BudgetAgent
from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

logger = logging.getLogger(__name__)


class ConsoleUI:
    """命令行交互界面"""

    BANNER = """
╔══════════════════════════════════════════════════════╗
║         TravelAgent  智能差旅规划助手                 ║
║  基于大模型的个性化差旅规划智能体                     ║
╚══════════════════════════════════════════════════════╝
"""

    HELP_TEXT = """
可用命令：
  plan <需求描述>   开始规划，如：plan 帮我规划去云南3天，预算5000元
  adjust <修改描述> 修改当前行程，如：adjust 第2天改去杭州
  show              显示当前行程
  budget            显示预算报告
  trace             显示推理链路
  history           显示对话历史
  help              显示帮助
  exit / quit       退出
"""

    def __init__(self, llm_model: Any):
        self.agent = EnhancedTravelAgent(llm_model)
        self.current_plan: dict[str, Any] | None = None
        self.conversation: list[dict[str, str]] = []

    def run(self) -> None:
        """启动交互循环"""
        print(self.BANNER)
        print("输入 help 查看可用命令，输入 exit 退出。\n")

        while True:
            try:
                user_input = input("\n[TravelAgent] > ").strip()
            except (KeyboardInterrupt, EOFError):
                print("\n\n再见！")
                break

            if not user_input:
                continue

            # 解析命令
            if user_input.lower() in ("exit", "quit", "q"):
                print("再见！祝您旅途愉快！")
                break

            if user_input.lower() == "help":
                print(self.HELP_TEXT)
                continue

            if user_input.lower() == "show":
                self._show_plan()
                continue

            if user_input.lower() == "budget":
                self._show_budget()
                continue

            if user_input.lower() == "trace":
                self._show_trace()
                continue

            if user_input.lower() == "history":
                self._show_history()
                continue

            # 处理 plan / adjust 命令
            parts = user_input.split(" ", 1)
            cmd = parts[0].lower()
            content = parts[1] if len(parts) > 1 else ""

            if cmd == "plan":
                if not content:
                    print("请提供需求描述，如：plan 帮我规划去云南3天，预算5000元")
                    continue
                self._handle_plan(content)

            elif cmd == "adjust":
                if not self.current_plan:
                    print("当前没有行程规划，请先使用 plan 命令规划行程。")
                    continue
                if not content:
                    print("请提供修改描述，如：adjust 第2天改去杭州")
                    continue
                self._handle_adjust(content)

            else:
                # 尝试当作 plan 命令处理
                self._handle_plan(user_input)

    def _handle_plan(self, request: str) -> None:
        """执行规划命令"""
        print(f"\n🧠 正在分析需求并规划行程，请稍候...")
        try:
            result = self.agent.plan(request)
            self.current_plan = result
            self.conversation.append({"role": "user", "content": request})
            self.conversation.append({"role": "assistant", "content": "规划完成"})
            self._print_result_summary(result)
        except Exception as e:
            logger.error(f"规划失败: {e}")
            print(f"\n❌ 规划失败: {e}")

    def _handle_adjust(self, modification: str) -> None:
        """执行调整命令"""
        print(f"\n🔄 正在根据您的修改重新规划...")
        try:
            result = self.agent.adjust_plan(
                current_plan=self.current_plan,
                user_modification=modification,
            )
            self.current_plan = result
            self.conversation.append({"role": "user", "content": modification})
            self.conversation.append({"role": "assistant", "content": "调整完成"})
            print("✅ 行程已更新！")
            self._print_result_summary(result)
        except Exception as e:
            logger.error(f"调整失败: {e}")
            print(f"\n❌ 调整失败: {e}")

    def _show_plan(self) -> None:
        if not self.current_plan:
            print("当前没有行程规划。")
            return
        self._print_result_summary(self.current_plan)

    def _show_budget(self) -> None:
        if not self.current_plan:
            print("当前没有行程规划。")
            return
        summary = self.current_plan.get("budget_summary", {})
        print("\n💰 预算报告")
        print(f"  总预算：{summary.get('total_budget', 0):.0f} 元")
        print(f"  已花费：{summary.get('total_spent', 0):.0f} 元")
        print(f"  剩余：{summary.get('remaining', 0):.0f} 元")
        print(f"  利用率：{summary.get('utilization_pct', 0):.1f}%")
        if summary.get("warnings"):
            print("  ⚠️  警告：")
            for w in summary["warnings"]:
                print(f"      {w}")

    def _show_trace(self) -> None:
        if not self.current_plan:
            print("当前没有行程规划。")
            return
        itinerary = self.current_plan.get("itinerary", [])
        for day_plan in itinerary:
            print(f"\n📅 第 {day_plan['day']} 天 推理链路：")
            trace = day_plan.get("react_trace", [])
            if not trace:
                print("  （无推理链路记录）")
                continue
            for entry in trace:
                print(f"  Step {entry.get('step', '?')}: 💭 {entry.get('thought', '')[:60]}")
                print(f"         🎯 {entry.get('action', '')}")
                obs = entry.get("observation", "")
                if obs:
                    print(f"         👁️  {str(obs)[:80]}")

    def _show_history(self) -> None:
        if not self.conversation:
            print("暂无对话历史。")
            return
        for msg in self.conversation:
            role = "👤" if msg["role"] == "user" else "🤖"
            print(f"{role} {msg['content'][:100]}")

    def _print_result_summary(self, result: dict[str, Any]) -> None:
        """打印规划结果摘要"""
        itinerary = result.get("itinerary", [])
        budget = result.get("budget_summary", {})
        total_cost = result.get("total_cost", 0)
        constraint_check = result.get("constraint_check", {})

        print(f"\n{'='*50}")
        print(f"  规划完成！共 {len(itinerary)} 天，总花费 {total_cost:.0f} 元")
        print(f"{'='*50}")

        # 约束满足情况
        checks = {
            "预算": constraint_check.get("budget_ok", False),
            "酒店": constraint_check.get("hotel_star_ok", False),
            "饮食": constraint_check.get("dietary_ok", False),
        }
        status_parts = [f"{k} {'✅' if v else '⚠️'}" for k, v in checks.items()]
        print(f"  约束满足：{' '.join(status_parts)}")

        # 每日概览
        print(f"\n  每日行程概览：")
        for day in itinerary:
            date = day.get("date", "")
            flight = day.get("transport", {}).get("outbound", {})
            hotel = day.get("hotel", {})
            morning_attr = day.get("morning", {}).get("attraction", {})
            afternoon_attr = day.get("afternoon", {}).get("attraction", {})

            flight_str = f"✈️ {flight.get('flight_no', '')}" if flight else ""
            hotel_str = f"🏨 {hotel.get('name', '')[:12]}" if hotel else ""
            morning_str = morning_attr.get("name", "") if morning_attr else ""
            afternoon_str = afternoon_attr.get("name", "") if afternoon_attr else ""

            print(f"  Day{day['day']} | {date} | {flight_str:<12} | {morning_str:<12} | {afternoon_str:<12} | {hotel_str}")

        # 警告
        warnings = constraint_check.get("warnings", [])
        if warnings:
            print(f"\n  ⚠️  约束警告（{len(warnings)} 条）：")
            for w in warnings:
                print(f"     - {w}")


def main() -> None:
    """入口函数"""
    from src.api_client import APIClient

    api_key = DEEPSEEK_API_KEY
    if not api_key:
        print("错误：请设置 DEEPSEEK_API_KEY 环境变量，或创建 .env 文件。")
        print("参见 .env.example 了解配置方法。")
        sys.exit(1)

    try:
        api_client = APIClient(
            api_key=api_key,
            base_url=DEEPSEEK_BASE_URL,
            model="deepseek-chat",
        )

        llm_wrapper = type("LLM", (), {
            "chat": lambda self, messages, **kwargs: api_client.chat(
                model="deepseek-chat", messages=messages, **kwargs
            )
        })()

        ui = ConsoleUI(llm_model=llm_wrapper())
        ui.run()

    except KeyboardInterrupt:
        print("\n\n已退出。")
    except Exception as e:
        logger.error(f"启动失败: {e}")
        print(f"启动失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
