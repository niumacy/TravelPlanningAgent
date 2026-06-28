# TravelAgent

> 基于大模型的个性化差旅规划智能体 —— 课程作业项目

**底座框架**: Qwen-Agent / DeepPlanning Benchmark (ACL 2026)  
**核心技术**: ReAct 推理链路 + 工具调用 + 状态机规划 + 多约束优化

---

## 项目简介

本项目以 DeepPlanning 为技术底座，构建一个功能完整的个性化差旅规划智能体系统，具备以下核心能力：

- **多 Agent 协作**: 偏好提取 Agent + 预算管理 Agent + 规划执行 Agent
- **ReAct 推理循环**: 每次工具调用均经过 Thought → Action → Observation 推理链路
- **用户偏好记忆**: 跨会话维护用户画像（旅行风格、饮食禁忌、酒店偏好）
- **动态行程调整**: 支持用户中途修改需求，智能重新规划受影响片段
- **预算全程监控**: 出发前分配、过程中记录、结束后汇总

## 项目结构

```
TravelPlanningAgent/
├── src/                          # 核心源代码
│   ├── config.py                 # 全局配置
│   ├── api_client.py             # LLM API 统一客户端（含错误处理）
│   ├── enhanced_agent.py         # 增强版差旅规划 Agent（核心）
│   ├── preference_agent.py        # 用户偏好提取 Agent
│   ├── budget_agent.py           # 预算管理 Agent
│   ├── coordinator.py            # 中央协调器（多 Agent 编排）
│   ├── user_profile.py           # 用户画像管理
│   ├── tools/                    # 工具封装层
│   │   ├── base_tool.py         # 工具基类（含重试/容错）
│   │   ├── flight_tool.py       # 航班查询
│   │   ├── hotel_tool.py        # 酒店查询
│   │   ├── restaurant_tool.py    # 餐厅查询
│   │   ├── attraction_tool.py   # 景点查询
│   │   └── train_tool.py        # 火车查询
│   ├── memory/                   # 记忆模块
│   ├── evaluation/               # 评测模块
│   ├── ui/                       # 交互界面
│   │   ├── console_ui.py         # 命令行界面
│   │   └── web_ui.py            # Streamlit Web 界面
│   └── utils/                    # 工具类
│       ├── rate_limiter.py       # 令牌桶限流器
│       └── usage_tracker.py      # Token 消耗追踪
├── tests/                        # 单元测试
├── scripts/                      # 辅助脚本
├── data/                         # 自定义测试数据
│   └── custom_queries/           # 自定义测试用例
├── experiments/                  # 实验结果目录
│   ├── baseline/                  # Baseline 实验结果
│   ├── enhanced/                  # 增强版实验结果
│   └── custom/                   # 自定义测试结果
└── results/                      # 最终图表输出
    ├── figures/
    └── tables/
```

## 快速开始

### 1. 安装依赖

```bash
# 克隆项目（如果您还没有）
git clone <repo-url>
cd TravelPlanningAgent

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# .\venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 克隆 Qwen-Agent 底座（参考 DeepPlanning benchmark）
git clone https://github.com/QwenLM/Qwen-Agent.git
cd Qwen-Agent && pip install -e . && cd ..
```

### 2. 配置 API Key

```bash
cp .env.example .env
# 编辑 .env，填入您的 DeepSeek API Key
```

### 3. 下载数据集

```bash
# 安装 huggingface_hub
pip install huggingface_hub

# 下载 DeepPlanning 数据集
huggingface-cli download Qwen/DeepPlanning database_zh.zip --repo-type dataset \
  --local-dir benchmark/deepplanning/travelplanning/database
```

### 4. 运行示例

```bash
# 命令行交互
python -m src.ui.console_ui

# Web 界面
streamlit run src/ui/web_ui.py

# 运行单元测试
pytest tests/ -v

# 批量运行自定义测试
python scripts/run_custom_tests.py
```

## 核心模块说明

| 模块 | 文件 | 职责 |
|------|------|------|
| 配置层 | `src/config.py` | 集中管理 API Key、模型参数、路径配置 |
| API 客户端 | `src/api_client.py` | 统一封装 LLM 调用，含 401/429/500 处理 |
| 偏好提取 | `src/preference_agent.py` | 从自然语言提取结构化偏好约束 |
| 预算管理 | `src/budget_agent.py` | 预算分配、支出记录、超支预警 |
| 规划 Agent | `src/enhanced_agent.py` | ReAct 推理循环 + 单日规划 + 约束验证 |
| 中央协调 | `src/coordinator.py` | 多 Agent 编排、冲突检测、消息传递 |
| 工具封装 | `src/tools/*.py` | 封装 DeepPlanning 9 个专项 API |
| 限流器 | `src/utils/rate_limiter.py` | 令牌桶算法，防止 API 429 限流 |
| Web UI | `src/ui/web_ui.py` | Streamlit 可视化交互界面 |

## 评测实验

实验共分四组：

1. **Baseline 复现**: 直接使用 DeepPlanning 原生 API
2. **增强模块对比**: PreferenceAgent + BudgetAgent + Coordinator
3. **不同模型横向**: DeepSeek-V3 / DeepSeek-R1 / GPT-4o / GPT-4o-mini
4. **效率与成本**: LLM 调用次数 / 响应延迟 / Token 消耗

## 参考资料

- DeepPlanning: Benchmarking Long-Horizon Agentic Planning with Verifiable Constraints (ACL 2026)
- Qwen-Agent Framework: https://github.com/QwenLM/Qwen-Agent
- DeepPlanning Dataset: https://huggingface.co/datasets/Qwen/DeepPlanning
- ReAct: Synergizing Reasoning and Acting in Language Models (arXiv:2210.03629)
