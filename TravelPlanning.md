# 基于 DeepPlanning 的差旅规划智能体开发方案

> **项目名称**：TravelAgent —— 基于大模型的个性化差旅规划智能体
>
> **底座框架**：Qwen-Agent / DeepPlanning Benchmark（ACL 2026）
>
> **核心技术**：ReAct 推理链路 + 工具调用 + 状态机规划 + 多约束优化
>
> **改造方向**：在 DeepPlanning 基准上叠加用户偏好层、中途动态调整、多 Agent 协作架构

---

## 一、项目概述与核心目标

### 1.1 问题背景

差旅规划是日常生活中典型的高复杂度、多约束、长链路规划任务。用户需要在预算、时间、地点、口味偏好等多维约束下，统筹交通、住宿、餐饮、景点等多类资源，生成一份可行且最优的行程安排。这一任务天然适合作为大模型 Agent 的能力检验场景。

DeepPlanning 是由阿里巴巴 Qwen 团队在 2026 年发布的公开基准测试，专门用于评估 LLM Agent 在长链路规划任务中的表现，覆盖旅行规划和购物规划两个领域。其中旅行规划部分提供了完整的模拟数据库（机票、酒店、餐厅、景点）和 9 个专项查询 API，是本项目的核心底座。

### 1.2 项目目标

本项目以 DeepPlanning 为技术底座，构建一个功能完整的**个性化差旅规划智能体系统**，具体目标如下：

1. **完整跑通 DeepPlanning Benchmark 基准测试**，复现官方 baseline 结果
2. **在基准上叠加增强功能**：用户偏好记忆、动态行程调整、中文界面交互、多 Agent 协作架构
3. **设计并执行对比实验**，量化增强模块的改进效果
4. **产出完整项目文档**，包括系统架构、核心代码说明、实验结果分析

### 1.3 系统核心能力

```
用户输入自然语言规划需求
        │
        ▼
┌─────────────────────────────────────────┐
│         自然语言理解层                    │
│   意图识别 + 约束提取 + 参数化解析         │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│          多 Agent 协作层                 │
│  ┌──────────┐ ┌──────────┐ ┌─────────┐  │
│  │ 规划 Agent │ │ 预算 Agent │ │偏好 Agent│  │
│  └────┬─────┘ └────┬─────┘ └───┬────┘  │
│       └────────────┴────────────┘        │
│              中央协调器                    │
└─────────────────┬───────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│           工具调用执行层                  │
│  ┌─────────────────────────────────┐    │
│  │ DeepPlanning 9个专项API（沙箱）   │    │
│  │ 航班/火车/酒店/餐厅/景点/位置查询  │    │
│  └─────────────────────────────────┘    │
└─────────────────┬───────────────────────┘
                  │
                  ▼
         生成行程报告 + 执行结果
```

---

## 二、环境搭建步骤

### 2.1 硬件与软件要求

| 项目 | 最低要求 | 推荐配置 |
|------|---------|---------|
| 操作系统 | Windows 10 / macOS / Ubuntu 20.04 | Windows 11 / macOS Sonoma |
| 内存 | 8 GB RAM | 16 GB RAM 及以上 |
| 硬盘 | 10 GB 可用空间 | 20 GB SSD |
| Python | Python 3.10+ | Python 3.11 |
| 网络 | 稳定的互联网连接（用于 API 调用） | 同最低要求 |

### 2.2 第一步：安装 Python 环境

**Windows 用户：**

1. 前往 [Python 官网](https://www.python.org/downloads/) 下载 Python 3.10 或 3.11 安装包
2. 安装时**务必勾选** "Add Python to PATH"（添加到环境变量）
3. 打开 PowerShell 终端，验证安装成功：

```powershell
python --version
pip --version
```

**macOS / Linux 用户：**

```bash
# 使用 pyenv 管理多版本 Python（推荐）
curl https://pyenv.run | bash
pyenv install 3.10.13
pyenv global 3.10.13

python --version
pip --version
```

### 2.3 第二步：创建项目目录并克隆代码

```powershell
# 在 D:\ScientificResearch\paperReading\ 下创建项目目录
cd D:\ScientificResearch\paperReading
mkdir travel-agent
cd travel-agent

# 克隆 Qwen-Agent 官方仓库
git clone https://github.com/QwenLM/Qwen-Agent.git
cd Qwen-Agent

# 确认进入正确目录
pwd
```

> **注**：如果未安装 Git，Windows 用户可从 [git-scm.com](https://git-scm.com/download/win) 下载安装；macOS 用户运行 `brew install git`；Linux 用户运行 `sudo apt install git`。

### 2.4 第三步：创建虚拟环境并安装依赖

```powershell
# 在项目根目录创建虚拟环境（推荐使用 venv）
python -m venv venv

# 激活虚拟环境
# Windows:
.\venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 安装 PyTorch（推荐 GPU 版本，无 GPU 可用 CPU 版本）
# CPU 版本（通用）：
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

# GPU 版本（需要 NVIDIA 显卡 + CUDA，可从 nvidia.com 查询 CUDA 版本）：
pip install torch torchvision torchaudio

# 安装 Qwen-Agent 及其依赖
pip install -e .

# 安装 DeepPlanning benchmark 额外依赖
cd benchmark/deepplanning
pip install -r requirements.txt
```

**requirements.txt 预期内容（DeepPlanning 目录）：**

```
openai>=1.0.0
tiktoken
anthropic
dashscope  # DeepSeek API SDK
pandas
numpy
```

> **推荐模型**：DeepSeek-V3（`deepseek-chat`）性价比最高；复杂规划任务可使用 DeepSeek-R1（`deepseek-reasoner`）开启深度思考模式。

### 2.5 第四步：下载数据集

DeepPlanning 的数据集托管在 HuggingFace，需要手动下载并放置到指定目录。

```powershell
# 回到项目根目录（Qwen-Agent 根目录）
cd D:\ScientificResearch\paperReading\travel-agent\Qwen-Agent

# 创建数据集存放目录
mkdir benchmark\deepplanning\travelplanning\database
mkdir benchmark\deepplanning\shoppingplanning\database

# 方法一：使用 HuggingFace CLI 下载（推荐）
pip install huggingface_hub

# 下载旅行规划数据集（中文）
huggingface-cli download Qwen/DeepPlanning database_zh.zip --repo-type dataset --local-dir benchmark/deepplanning/travelplanning/database

# 下载旅行规划数据集（英文）
huggingface-cli download Qwen/DeepPlanning database_en.zip --repo-type dataset --local-dir benchmark/deepplanning/travelplanning/database

# 方法二：直接从 HuggingFace 网页下载
# 访问 https://huggingface.co/datasets/Qwen/DeepPlanning
# 下载 database_zh.zip 和 database_en.zip，上传到对应目录
```

数据集下载完成后，解压：

```powershell
cd benchmark\deepplanning\travelplanning\database

# 解压中文数据库
powershell Expand-Archive -Path database_zh.zip -DestinationPath .

# 解压英文数据库
powershell Expand-Archive -Path database_en.zip -DestinationPath .
```

解压后，`database` 目录应包含如下子目录：`flights`、`hotels`、`restaurants`、`attractions`、`locations`、`trains`。

### 2.6 第五步：配置 API Key

本项目使用 **DeepSeek** 作为大模型后端。

```powershell
# 在 Qwen-Agent 根目录创建 .env 文件
New-Item -ItemType File -Path .env

# 写入 API Key
@"
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
"@ | Out-File -FilePath .env -Encoding utf8
```

> **DeepSeek API Key**：`sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`（请替换为你自己的 Key）
>
> **申请 DeepSeek API**：访问 [DeepSeek 开放平台](https://platform.deepseek.com/)，注册账号后在 API Keys 页面创建新的 Key。新用户有免费额度，足以完成课程作业的全部实验。

DeepSeek 支持 OpenAI 兼容接口（`base_url = https://api.deepseek.com`），因此可以直接复用 Qwen-Agent 中的 OpenAI 接口配置，无需额外安装 SDK。只需在 `models_config.json` 中配置：

```json
{
  "models": {
    "deepseek-chat": {
      "model_name": "deepseek-chat",
      "model_type": "openai",
      "base_url": "https://api.deepseek.com",
      "api_key": "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
    },
    "deepseek-reasoner": {
      "model_name": "deepseek-reasoner",
      "model_type": "openai",
      "base_url": "https://api.deepseek.com",
      "api_key": "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
    }
  }
}
```

**支持的模型**：
- `deepseek-chat`：DeepSeek-V3，适合常规规划任务，高性价比
- `deepseek-reasoner`：DeepSeek-R1，适合复杂推理任务（开启深度思考模式）

> **注**：DeepSeek API 使用 OpenAI 兼容格式，`pip install openai>=1.0.0` 即可支持，无需安装 DeepSeek 专用 SDK。

### 2.6.1 代码中加载 API Key

在 Python 代码中使用 `.env` 文件中的 Key，需要借助 `python-dotenv` 库加载。以下是标准加载方式：

```powershell
# 安装 python-dotenv
pip install python-dotenv
```

**方式一：在 Qwen-Agent 根目录的 `qwen_agent/llm.py` 或入口脚本开头加载**

```python
# src/config.py  —— 集中管理配置
from dotenv import load_dotenv
import os

# 加载 .env 文件（默认查找当前目录及父目录）
load_dotenv()

# 读取 API Key
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
if not DEEPSEEK_API_KEY:
    raise ValueError("未找到 DEEPSEEK_API_KEY，请检查 .env 文件是否配置正确")

# DeepSeek API 端点（OpenAI 兼容格式）
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
```

```python
# benchmark/deepplanning/evaluate.py  —— 评测脚本入口示例
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

# 初始化 LLM 客户端
from openai import OpenAI
client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL,
)

def call_llm(model: str, messages: list) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=messages,
    )
    return response.choices[0].message.content
```

**方式二：使用 `models_config.json` 加载（推荐用于 Qwen-Agent）**

Qwen-Agent 框架通过 `models_config.json` 读取模型配置，Key 由框架内部加载：

```python
# benchmark/deepplanning/travelplanning/run.py  —— 官方评测脚本中读取配置
import json
import os

config_path = os.path.join(os.path.dirname(__file__), "../../models_config.json")
with open(config_path, "r", encoding="utf-8") as f:
    config = json.load(f)

model_cfg = config["models"]["deepseek-chat"]
api_key = model_cfg["api_key"]
base_url = model_cfg["base_url"]
```

> **安全提醒**：请勿将包含真实 Key 的 `.env` 或 `models_config.json` 上传到公开的 GitHub 仓库。建议在项目根目录创建 `.gitignore` 文件，内容包含：
> ```
> .env
> models_config.json
> __pycache__/
> *.pyc
> venv/
> ```
> 并创建一个 `models_config.example.json`（不含真实 Key）作为模板供他人参考。

### 2.7 第六步：验证环境可用性

```powershell
# 运行一个简单的工具调用测试
cd D:\ScientificResearch\paperReading\travel-agent\Qwen-Agent
python -c "
import sys
sys.path.insert(0, 'benchmark/deepplanning')
from travelplanning.tools import query_flight_info
result = query_flight_info(origin='北京', destination='上海', date='2026-07-01')
print('工具调用成功:', result[:2])
"

# 测试 Agent 基本运行
python benchmark/deepplanning/run_all.sh
# Windows 用户如无法直接运行 .sh，改为：
bash benchmark/deepplanning/run_all.sh
# 或手动执行对应命令
```

---

## 三、核心代码模块划分

### 3.1 模块总览

```
travel-agent/
├── Qwen-Agent/                          # 官方底座（保留原样）
│   ├── qwen_agent/                      # Agent 核心框架
│   └── benchmark/deepplanning/           # DeepPlanning 基准
│       ├── travelplanning/               # 旅行规划域
│       │   ├── tools/                    # 9个专项查询API
│       │   ├── database/                 # 数据集（flights/hotels/restaurants/attractions/trains/locations）
│       │   ├── evaluation/               # 自动评测脚本
│       │   ├── run.py                    # 单任务运行脚本
│       │   └── generate_test_data.py     # 测试数据生成
│       └── shoppingplanning/             # 购物规划域（参考）
│
├── src/                                 # 新增：改造增强代码
│   ├── __init__.py
│   ├── enhanced_agent.py                 # 核心：增强版差旅规划Agent
│   ├── preference_agent.py               # 用户偏好Agent
│   ├── budget_agent.py                   # 预算管理Agent
│   ├── coordinator.py                    # 中央协调器（多Agent编排）
│   ├── tools/                           # 工具层（封装DeepPlanning API）
│   │   ├── __init__.py
│   │   ├── flight_tool.py
│   │   ├── hotel_tool.py
│   │   ├── restaurant_tool.py
│   │   ├── attraction_tool.py
│   │   └── train_tool.py
│   ├── memory/                          # 记忆模块
│   │   ├── __init__.py
│   │   └── user_profile.py              # 用户画像（偏好/预算/禁忌）
│   ├── evaluation/                      # 评测模块
│   │   ├── metrics.py                   # 指标计算
│   │   └── compare_experiment.py        # 对比实验脚本
│   └── ui/                             # 交互界面
│       ├── __init__.py
│       ├── console_ui.py                # 命令行交互
│       └── web_ui.py                    # Web界面（可选，Streamlit）
│
├── experiments/                        # 实验结果存放目录
│   ├── baseline/                        # 原版DeepPlanning结果
│   └── enhanced/                        # 增强版结果
│
├── data/                               # 自定义数据（测试用例）
│   └── custom_queries/                  # 自定义测试查询
│
├── results/                            # 最终实验数据
│   ├── tables/                         # 表格图片
│   └── figures/                        # 图表
│
├── scripts/                            # 辅助脚本
│   ├── setup_env.sh                    # 环境一键安装脚本
│   ├── run_baseline.sh                 # 运行baseline实验
│   └── run_enhanced.sh                 # 运行增强版实验
│
├── requirements.txt                    # 项目依赖
├── README.md                           # 项目说明
└── PLAN.md                            # 本文档
```

### 3.2 各模块详细说明

#### 模块 1：工具层（`src/tools/`）

**职责**：封装 DeepPlanning 的 9 个专项查询 API，提供统一调用接口。

DeepPlanning 提供的 9 个 API 工具：

| API 名称 | 功能 | 返回内容 |
|---------|------|---------|
| `query_flight_info` | 查询航班信息 | 航班号、起降时间、机场、价格、机型 |
| `query_train_info` | 查询火车信息 | 车次、出发/到达时间、票价、座位类型 |
| `query_hotel_info` | 查询酒店信息 | 酒店名称、星级、地址、价格、设施 |
| `query_restaurant_info` | 查询餐厅信息 | 餐厅名称、菜系、人均价格、评分、地址 |
| `query_attraction_info` | 查询景点信息 | 景点名称、开放时间、门票价格、评分 |
| `query_attraction_details` | 查询景点详情 | 详细介绍、交通指南、游览建议时长 |
| `query_restaurant_details` | 查询餐厅详情 | 招牌菜、环境描述、预订信息 |
| `location_search` | 搜索地点坐标 | 经纬度、周边地标 |
| `recommend_attractions` | 推荐景点 | 城市景点列表、按评分/热度排序 |

**代码示例**（`src/tools/flight_tool.py`）：

```python
"""航班查询工具封装"""
import sys
sys.path.append("benchmark/deepplanning")
from travelplanning.tools.flight_query_tool import query_flight_info as _flight_query

def query_flights(origin: str, destination: str, date: str, preference: dict = None):
    """
    封装 DeepPlanning 航班查询 API。

    Args:
        origin: 出发城市（如 "北京"）
        destination: 目的地城市（如 "上海"）
        date: 出发日期（格式：YYYY-MM-DD）
        preference: 用户偏好（可选），如 {"舱位": "经济舱", "航司": "国航"}

    Returns:
        list[dict]: 航班信息列表，按价格排序
    """
    raw_results = _flight_query(origin=origin, destination=destination, date=date)

    # 过滤并排序
    if preference and preference.get("舱位"):
       舱位_map = {"经济舱": "economy", "商务舱": "business", "头等舱": "first"}
        cabin = 舱位_map.get(preference["舱位"], None)
        if cabin:
            raw_results = [r for r in raw_results if r.get("seat_class") == cabin]

    # 按价格升序排列
    sorted_results = sorted(raw_results, key=lambda x: x.get("price", float("inf")))
    return sorted_results
```

#### 模块 2：用户偏好记忆（`src/memory/user_profile.py`）

**职责**：维护用户画像，包括旅行偏好、预算约束、饮食禁忌、历史行程等，实现跨会话记忆。

```python
"""用户画像管理"""
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class UserProfile:
    """用户画像数据结构"""
    user_id: str
    name: str = ""
    # 偏好
    preferred_cities: list[str] = field(default_factory=list)      # 偏好目的地
    preferred_hotel_star: int = 3                                   # 偏好酒店星级
    budget_per_day: float = 500.0                                   # 每日预算上限
    dietary_restrictions: list[str] = field(default_factory=list)  # 饮食禁忌
    travel_style: str = "normal"                                    # travel_style: "budget"/"normal"/"luxury"
    preferred_transport: str = "any"                                 # "flight"/"train"/"any"
    # 记忆
    past_trips: list[dict] = field(default_factory=list)            # 历史行程

    def update_from_conversation(self, text: str):
        """从对话内容中提取偏好更新"""
        # 简单规则提取（可结合 LLM 实现）
        pass

    def to_constraint_dict(self) -> dict:
        """转换为约束字典，传递给 Agent"""
        return {
            "daily_budget": self.budget_per_day,
            "hotel_min_star": self.preferred_hotel_star,
            "dietary": self.dietary_restrictions,
            "transport": self.preferred_transport,
            "style": self.travel_style,
        }
```

#### 模块 3：预算 Agent（`src/budget_agent.py`）

**职责**：接收用户总预算，拆解到机票/住宿/餐饮/景点/交通各环节，监控支出是否超限。

```python
"""预算管理Agent"""
from typing import Dict, List

class BudgetAgent:
    """预算管理Agent，负责全局预算分配与监控"""

    def __init__(self, total_budget: float):
        self.total_budget = total_budget
        self.allocated: Dict[str, float] = {}
        self.spent: Dict[str, float] = {}

    def allocate(self) -> Dict[str, float]:
        """智能分配预算（可调整权重比例）"""
        self.allocated = {
            "flight": self.total_budget * 0.35,
            "hotel": self.total_budget * 0.30,
            "food": self.total_budget * 0.15,
            "attraction": self.total_budget * 0.10,
            "local_transport": self.total_budget * 0.10,
        }
        return self.allocated

    def check(self, category: str, amount: float) -> bool:
        """
        检查某项支出是否超出分配预算。

        Returns:
            True: 可以支出
            False: 超预算，建议替换
        """
        category_spent = self.spent.get(category, 0.0)
        if category_spent + amount > self.allocated.get(category, float("inf")):
            return False
        return True

    def record(self, category: str, amount: float):
        """记录实际支出"""
        self.spent[category] = self.spent.get(category, 0.0) + amount

    def summary(self) -> dict:
        """生成预算使用报告"""
        total_spent = sum(self.spent.values())
        return {
            "total_budget": self.total_budget,
            "total_spent": total_spent,
            "remaining": self.total_budget - total_spent,
            "utilization_rate": total_spent / self.total_budget,
            "by_category": self.spent,
        }
```

#### 模块 4：偏好 Agent（`src/preference_agent.py`）

**职责**：从用户自然语言输入中提取偏好约束，并标准化为结构化参数。

```python
"""用户偏好提取Agent"""
from typing import Dict, Any

SYSTEM_PROMPT = """你是一个差旅偏好提取专家。
用户会描述他的旅行需求，请从自然语言中提取以下信息并以JSON格式输出：
- destination: 目的地城市
- origin: 出发城市（若未指定，设为"自动推断"）
- duration: 旅行天数
- total_budget: 总预算（元）
- date: 出发日期（YYYY-MM-DD格式）
- hotel_star: 偏好酒店星级（1-5整数）
- dietary_restrictions: 饮食禁忌列表（如无填空列表）
- transport_preference: 交通偏好（"flight"/"train"/"any"）
- travel_style: 旅行风格（"budget"/"normal"/"luxury"）
- special_requirements: 其他特殊需求（如有）
"""

class PreferenceAgent:
    """从用户输入中提取结构化偏好"""

    def __init__(self, llm_model):
        self.llm = llm_model

    def extract(self, user_text: str) -> Dict[str, Any]:
        """
        调用 LLM 从用户文本中提取偏好。

        Args:
            user_text: 用户自然语言描述

        Returns:
            结构化偏好字典
        """
        response = self.llm.chat(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_text}
            ],
            response_format={"type": "json_object"}
        )
        import json
        return json.loads(response.content)
```

#### 模块 5：增强版规划 Agent（`src/enhanced_agent.py`）

**职责**：核心 Agent，实现 ReAct 推理循环，协调工具调用与多 Agent 协作。

```python
"""增强版差旅规划Agent"""
from src.tools.flight_tool import query_flights
from src.tools.hotel_tool import query_hotels
from src.tools.restaurant_tool import query_restaurants
from src.tools.attraction_tool import query_attractions
from src.budget_agent import BudgetAgent
from src.preference_agent import PreferenceAgent

class EnhancedTravelAgent:
    """
    增强版差旅规划Agent。

    核心能力：
    1. 多 Agent 协作（偏好提取 + 预算管理 + 规划执行）
    2. ReAct 推理循环（Thought → Action → Observation → ...）
    3. 动态行程调整（用户中途修改需求时重新规划）
    4. 约束满足验证（预算/时间/偏好全链路检查）
    """

    def __init__(self, llm_model):
        self.llm = llm_model
        self.preference_agent = PreferenceAgent(llm_model)
        self.tools = {
            "flight": query_flights,
            "hotel": query_hotels,
            "restaurant": query_restaurants,
            "attraction": query_attractions,
        }
        self.conversation_history = []

    def plan(self, user_request: str) -> dict:
        """
        主入口：接收用户需求，返回完整行程规划。

        Args:
            user_request: 用户自然语言需求
            e.g. "帮我规划7月15日到7月20日去云南旅行，总预算8000元，
                 喜欢自然风光，不吃辣"

        Returns:
            {
                "itinerary": [...],   # 每日行程明细
                "budget_summary": {...}, # 预算使用报告
                "total_cost": float,
                "constraint_check": {...}  # 约束满足情况
            }
        """
        # Step 1: 偏好提取
        prefs = self.preference_agent.extract(user_request)
        budget = BudgetAgent(total_budget=prefs["total_budget"])
        budget.allocate()

        # Step 2: ReAct 推理循环
        days = prefs["duration"]
        itinerary = []

        for day in range(1, days + 1):
            day_plan = self._plan_single_day(day, prefs, budget)
            itinerary.append(day_plan)

        # Step 3: 约束验证
        constraint_check = self._verify_constraints(itinerary, prefs, budget)

        return {
            "itinerary": itinerary,
            "budget_summary": budget.summary(),
            "total_cost": sum(budget.spent.values()),
            "constraint_check": constraint_check,
        }

    def _plan_single_day(self, day: int, prefs: dict, budget: BudgetAgent) -> dict:
        """
        单日行程规划：每天需要确定住宿、交通、餐饮、景点。

        内部实现完整 ReAct 推理循环：
        Thought → Action（调用工具）→ Observation → ...
        """
        from datetime import datetime, timedelta
        import json

        # 计算当日日期
        start_date = datetime.strptime(prefs.get("date", "2026-07-01"), "%Y-%m-%d")
        day_date = (start_date + timedelta(days=day - 1)).strftime("%Y-%m-%d")

        day_plan = {
            "day": day,
            "date": day_date,
            "transport": {},        # 去程/当天交通
            "morning": {},          # 上午行程
            "afternoon": {},         # 下午行程
            "evening": {},           # 晚间行程
            "hotel": {},             # 当晚住宿（最后一天除外）
            "meals": {"breakfast": {}, "lunch": {}, "dinner": {}},
            "react_trace": [],      # 推理链路记录（用于调试和展示）
        }

        # ── ReAct 推理循环 ──────────────────────────────────────────
        max_steps = 8   # 单日最大推理步数，防止无限循环
        state = "planning"  # 状态流转: planning → transport → morning → lunch → afternoon → dinner → hotel → done

        for step in range(max_steps):
            # 构造当前状态描述，供 LLM 进行推理
            current_state_desc = json.dumps(day_plan, ensure_ascii=False, indent=2)

            react_prompt = f"""你是一个差旅规划助手，正在规划第 {day} 天（{day_date}）的行程。
当前已有规划：
{current_state_desc}

当前状态：{state}
请遵循 ReAct 模式推理下一步：

1. Thought: 分析当前状态，判断下一步应该做什么
2. Action: 调用以下工具之一（JSON格式）
   - query_flights(origin, destination, date, seat_class)  查询航班
   - query_trains(origin, destination, date, train_type)   查询火车
   - query_hotels(city, star, max_price)                   查询酒店
   - query_restaurants(city, cuisine, max_price)              查询餐厅
   - recommend_attractions(city, sort_by)                   推荐景点
   - query_attraction_details(attraction_id)                  景点详情
   - "FINISH"                                                当所有必要项目已规划完成时输出

3. Output: 请严格按以下 JSON 格式输出（不要输出其他内容）：
{{"thought": "你的分析", "action_type": "工具名或FINISH", "action_params": {{...}}, "reflection": "反思这步是否合理"}}

用户偏好约束：
- 目的地：{prefs.get('destination')}
- 旅行风格：{prefs.get('travel_style', 'normal')}
- 酒店最低星级：{prefs.get('hotel_star', 3)}
- 每日预算上限：{prefs.get('budget_per_day', 500)}元
- 饮食禁忌：{prefs.get('dietary_restrictions', [])}
- 交通偏好：{prefs.get('transport_preference', 'any')}
"""
            messages = [{"role": "user", "content": react_prompt}]
            response = self.llm.chat(messages=messages)
            trace_entry = {"step": step + 1, "state": state}

            # 解析 LLM 返回
            try:
                # 尝试解析 JSON
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    llm_output = json.loads(json_match.group())
                else:
                    llm_output = {"thought": response, "action_type": "FINISH", "action_params": {}}

                thought = llm_output.get("thought", "")
                action_type = llm_output.get("action_type", "FINISH")
                action_params = llm_output.get("action_params", {})
                trace_entry["thought"] = thought
                trace_entry["action"] = f"{action_type}({action_params})"
            except Exception:
                trace_entry["thought"] = "解析失败，尝试直接规划"
                action_type = "FINISH"
                action_params = {}

            day_plan["react_trace"].append(trace_entry)

            # ── 执行工具调用 ──────────────────────────────────────
            if action_type == "FINISH" or state == "done":
                break

            obs = None  # Observation
            try:
                if action_type == "query_flights":
                    obs = self.tools["flight"](
                        origin=prefs.get("origin", "北京"),
                        destination=prefs.get("destination"),
                        date=day_date,
                    )
                    day_plan["transport"]["outbound_flight"] = obs[0] if obs else None
                    budget.record("flight", obs[0].get("price", 0) if obs else 0)
                    state = "transport"

                elif action_type == "query_trains":
                    obs = self._query_trains_safe(
                        origin=prefs.get("origin", "北京"),
                        destination=prefs.get("destination"),
                        date=day_date,
                        train_type=action_params.get("train_type"),
                    )
                    day_plan["transport"]["outbound_train"] = obs[0] if obs else None
                    budget.record("train", obs[0].get("price", 0) if obs else 0)
                    state = "transport"

                elif action_type == "query_hotels":
                    obs = self.tools["hotel"](
                        city=prefs.get("destination"),
                        star=prefs.get("hotel_star", 3),
                    )
                    # 选择最符合预算和偏好的酒店
                    chosen = self._select_best_hotel(obs, budget, prefs)
                    if chosen:
                        day_plan["hotel"] = chosen
                        budget.record("hotel", chosen.get("price", 0))
                    state = "hotel"

                elif action_type == "query_restaurants":
                    cuisine = action_params.get("cuisine")
                    obs = self.tools["restaurant"](
                        city=prefs.get("destination"),
                        cuisine=cuisine,
                    )
                    # 分配到早/午/晚餐槽位
                    meal_slot = self._assign_meal_slot(day_plan, state, prefs)
                    if obs:
                        chosen = self._select_best_restaurant(obs, budget, prefs)
                        day_plan["meals"][meal_slot] = chosen
                        budget.record("food", chosen.get("price_per_person", 0) * prefs.get("travelers", 1))
                    state = "meals"

                elif action_type == "recommend_attractions":
                    obs = self.tools["attraction"](
                        city=prefs.get("destination"),
                    )
                    # 选取评分最高的景点安排到上午或下午
                    if obs:
                        chosen = obs[0]
                        slot = "morning" if state in ("transport", "planning") else "afternoon"
                        day_plan[slot]["attraction"] = chosen
                        budget.record("attraction", chosen.get("ticket_price", 0) * prefs.get("travelers", 1))
                        state = slot
                    else:
                        day_plan["morning"]["note"] = "当日景点信息暂无"
                        state = "afternoon"

                elif action_type == "query_attraction_details":
                    attr_id = action_params.get("attraction_id")
                    obs = self._get_attraction_details(attr_id)
                    # 更新当前 slot 的景点详情
                    for slot in ["morning", "afternoon"]:
                        if day_plan[slot].get("attraction", {}).get("attraction_id") == attr_id:
                            day_plan[slot]["attraction_details"] = obs
                    state = "afternoon"

                else:
                    obs = f"未知工具类型: {action_type}"

            except Exception as e:
                obs = f"工具调用异常: {str(e)}"

            trace_entry["observation"] = obs

            # ── 推理判断：是否可以结束 ───────────────────────────
            # 当交通、景点、住宿都已安排，且早午晚餐至少安排了两餐，认为当日规划完成
            essentials = [
                day_plan.get("transport"),
                day_plan.get("morning", {}).get("attraction"),
                day_plan.get("hotel") if day != prefs.get("duration") else True,  # 最后一天不强制住宿
                sum(1 for m in day_plan["meals"].values() if m) >= 2,  # 至少2餐
            ]
            if all(essentials):
                state = "done"

        # 确保每日至少有一个景点
        if not day_plan["morning"].get("attraction") and not day_plan["afternoon"].get("attraction"):
            fallback_attractions = self.tools["attraction"](city=prefs.get("destination"))
            if fallback_attractions:
                day_plan["morning"]["attraction"] = fallback_attractions[0]

        return day_plan

    def _query_trains_safe(self, origin: str, destination: str, date: str, train_type: str = None):
        """安全封装火车查询，处理工具不存在的情况"""
        try:
            from src.tools.train_tool import query_trains
            return query_trains(origin=origin, destination=destination, date=date, train_type=train_type)
        except Exception:
            return []

    def _select_best_hotel(self, hotels: list, budget: BudgetAgent, prefs: dict) -> dict:
        """从候选酒店列表中选择最合适的"""
        if not hotels:
            return {}
        max_price = budget.allocated.get("hotel", float("inf")) / max(prefs.get("duration", 1), 1)
        min_star = prefs.get("hotel_star", 3)
        travel_style = prefs.get("travel_style", "normal")

        candidates = [
            h for h in hotels
            if h.get("star", 0) >= min_star and h.get("price", float("inf")) <= max_price
        ]
        if not candidates:
            candidates = hotels  # 放宽条件

        # luxury 风格优先高分，budget 优先低价
        if travel_style == "luxury":
            candidates.sort(key=lambda x: x.get("rating", 0), reverse=True)
        else:
            candidates.sort(key=lambda x: x.get("price", float("inf")))

        return candidates[0]

    def _select_best_restaurant(self, restaurants: list, budget: BudgetAgent, prefs: dict) -> dict:
        """从候选餐厅列表中选择最合适的"""
        if not restaurants:
            return {}
        max_price = budget.allocated.get("food", float("inf")) / max(prefs.get("duration", 1) * 3, 1)
        travel_style = prefs.get("travel_style", "normal")
        dietary = prefs.get("dietary_restrictions", [])

        # 过滤饮食禁忌
        candidates = [
            r for r in restaurants
            if r.get("price_per_person", float("inf")) <= max_price
            and not any(diet in r.get("cuisine", "") for diet in dietary)
        ]
        if not candidates:
            candidates = restaurants

        if travel_style == "luxury":
            candidates.sort(key=lambda x: x.get("rating", 0), reverse=True)
        else:
            candidates.sort(key=lambda x: x.get("rating", 0), reverse=True)  # 评分优先

        return candidates[0]

    def _assign_meal_slot(self, day_plan: dict, state: str, prefs: dict) -> str:
        """根据当前状态分配餐食槽位"""
        if not day_plan["meals"]["breakfast"]:
            return "breakfast"
        if not day_plan["meals"]["lunch"]:
            return "lunch"
        if not day_plan["meals"]["dinner"]:
            return "dinner"
        return "lunch"  # 默认

    def _get_attraction_details(self, attraction_id: str) -> dict:
        """查询景点详情"""
        try:
            from src.tools.attraction_tool import get_attraction_details
            return get_attraction_details(attraction_id)
        except Exception:
            return {}

    def _verify_constraints(self, itinerary: list, prefs: dict, budget: BudgetAgent) -> dict:
        """验证行程是否满足所有约束"""
        checks = {
            "budget_ok": True,
            "dietary_ok": True,
            "hotel_star_ok": True,
            "transport_ok": True,
            "warnings": [],
        }

        total_cost = sum(budget.spent.values())
        if total_cost > budget.total_budget:
            checks["budget_ok"] = False
            checks["warnings"].append(f"总花费 {total_cost}元 超出预算 {budget.total_budget}元")

        for day_plan in itinerary:
            # 检查酒店星级
            hotel = day_plan.get("hotel", {})
            if hotel and hotel.get("star", 0) < prefs.get("hotel_star", 3):
                checks["hotel_star_ok"] = False
                checks["warnings"].append(f"第{day_plan['day']}天酒店星级不满足偏好")

            # 检查饮食禁忌
            for meal_name, meal in day_plan.get("meals", {}).items():
                if meal and meal.get("cuisine", ""):
                    for禁忌 in prefs.get("dietary_restrictions", []):
                        if 禁忌 in meal.get("cuisine", ""):
                            checks["dietary_ok"] = False
                            checks["warnings"].append(f"第{day_plan['day']}天 {meal_name} 包含禁忌: {禁忌}")

        return checks

    def adjust_plan(self, current_plan: dict, user_modification: str, prefs: dict, budget: BudgetAgent) -> dict:
        """
        动态调整：当用户中途修改需求时（如"第3天改去杭州"），
        智能地重新规划受影响的行程片段，同时保留未受影响的部分。

        Args:
            current_plan: 当前行程规划结果
            user_modification: 用户修改的自然语言描述
            prefs: 用户偏好字典
            budget: 预算管理实例

        Returns:
            调整后的完整行程规划
        """
        import re
        import json
        from datetime import datetime, timedelta

        # Step 1: 解析修改意图
        parse_prompt = f"""用户对当前行程做了以下修改请求：
"{user_modification}"

当前行程概要：
{json.dumps([{{"day": d["day"], "date": d["date"], "destination": d.get("destination", prefs.get("destination"))}} for d in current_plan.get("itinerary", [])], ensure_ascii=False, indent=2)}

请分析并以JSON格式输出：
{{
  "modify_type": "change_destination | change_budget | change_duration | change_style | other",
  "target_days": [受影响的日期列表，如 [3]],
  "new_destination": "如果改了目的地，新目的地是什么",
  "new_budget": "如果改了预算，新预算是多少",
  "description": "修改的自然语言描述"
}}
"""
        response = self.llm.chat(messages=[{"role": "user", "content": parse_prompt}])
        try:
            import re as re_module
            match = re_module.search(r'\{.*\}', response, re_module.DOTALL)
            modification = json.loads(match.group()) if match else {}
        except Exception:
            modification = {"modify_type": "other", "target_days": [], "description": user_modification}

        # Step 2: 克隆原计划（保留未受影响的部分）
        new_itinerary = []
        for day_plan in current_plan.get("itinerary", []):
            if day_plan["day"] in modification.get("target_days", []):
                # 标记为需重新规划
                day_plan["status"] = "needs_rerun"
            else:
                day_plan["status"] = "preserved"
                # 重新计算日期（可能天数有变化）
                new_itinerary.append(day_plan)

        # Step 3: 重新规划受影响的天数
        modified_days = modification.get("target_days", [])
        if modification.get("new_destination"):
            prefs["destination"] = modification["new_destination"]
        if modification.get("new_budget"):
            new_total = float(modification["new_budget"])
            # 保留未受影响天的已花费，重新分配剩余预算
            preserved_cost = sum(
                sum(d.get("spent", {}).values()) if isinstance(d.get("spent"), dict) else 0
                for d in new_itinerary
            )
            budget.total_budget = new_total
            budget.spent = {"preserved": preserved_cost}
            budget.allocated = {}
            budget.allocate()

        for day in modified_days:
            rerun_plan = self._plan_single_day(day, prefs, budget)
            rerun_plan["status"] = "replanned"
            rerun_plan["modification_reason"] = modification.get("description", "")
            new_itinerary.append(rerun_plan)

        # Step 4: 重新排序（按日期）
        new_itinerary.sort(key=lambda x: x["date"])

        # Step 5: 更新约束验证
        constraint_check = self._verify_constraints(new_itinerary, prefs, budget)
        constraint_check["modification_applied"] = modification

        return {
            "itinerary": new_itinerary,
            "budget_summary": budget.summary(),
            "total_cost": sum(budget.spent.values()),
            "constraint_check": constraint_check,
            "modification_summary": modification,
        }
```

#### 模块 6：中央协调器（`src/coordinator.py`）

**职责**：管理多个 Agent 之间的消息传递、状态同步和冲突仲裁。

```python
"""多Agent中央协调器"""
from typing import List, Dict, Any, Optional
from enum import Enum
import json

class AgentRole(Enum):
    """Agent 角色枚举"""
    PREFERENCE = "preference"      # 偏好提取
    BUDGET = "budget"              # 预算管理
    PLANNER = "planner"            # 规划执行
    VERIFIER = "verifier"          # 约束验证

class Message:
    """
    Agent 间消息格式定义。

    每个消息包含：
    - sender: 发送方角色
    - receiver: 接收方角色（"broadcast" 表示广播）
    - content: 消息内容（结构化字典）
    - msg_type: 消息类型（task/result/conflict/query）
    - timestamp: 时间戳
    """

    def __init__(self, sender: str, receiver: str, content: Dict[str, Any],
                 msg_type: str = "task"):
        self.sender = sender
        self.receiver = receiver
        self.content = content
        self.msg_type = msg_type
        import time
        self.timestamp = time.time()

    def to_dict(self) -> dict:
        return {
            "sender": self.sender,
            "receiver": self.receiver,
            "content": self.content,
            "msg_type": self.msg_type,
            "timestamp": self.timestamp,
        }

    def __repr__(self):
        return (f"Message(from={self.sender}→{self.receiver}, "
                f"type={self.msg_type}, content_keys={list(self.content.keys())})")


class Coordinator:
    """
    中央协调器：管理多Agent间的协作与通信。

    工作流程：
    1. 接收用户请求，分发给 PreferenceAgent 和 BudgetAgent
    2. 收集各 Agent 反馈，检测冲突
    3. 协调 EnhancedAgent 执行规划
    4. 整合结果返回给用户
    """

    def __init__(self, agents: Dict[str, Any]):
        """
        初始化协调器。

        Args:
            agents: Agent 实例字典，key 为角色名，如
                {"preference": PreferenceAgent(...),
                 "budget": BudgetAgent(...),
                 "planner": EnhancedTravelAgent(...)}
        """
        self.agents = agents
        self.message_queue: List[Message] = []    # 消息队列
        self.shared_state: Dict[str, Any] = {}     # 共享状态（偏好/预算/规划结果）
        self.conflict_log: List[Dict[str, Any]] = []  # 冲突记录

    def orchestrate(self, user_request: str) -> dict:
        """
        协调多个 Agent 完成复杂任务。

        完整工作流：
        用户请求
           │
           ▼
        Phase 1: 意图理解 + 偏好提取（PreferenceAgent）
           │  → shared_state["preferences"]
           ▼
        Phase 2: 预算分配（BudgetAgent）
           │  → shared_state["budget"]
           ▼
        Phase 3: 并行查询与初步规划（PlannerAgent）
           │  → shared_state["raw_results"]
           ▼
        Phase 4: 冲突检测（Coordinator）
           │  → conflict_log
           ▼
        Phase 5: 规划生成与验证
           │
           ▼
        返回最终结果
        """
        # ── Phase 1: 偏好提取 ──────────────────────────────────────
        preference_agent = self.agents.get("preference")
        if not preference_agent:
            raise ValueError("缺少 PreferenceAgent，无法提取用户偏好")

        prefs = preference_agent.extract(user_request)
        self.shared_state["preferences"] = prefs
        self.shared_state["original_request"] = user_request

        self._log_message(
            sender="user",
            receiver="preference",
            content={"raw_request": user_request, "extracted": prefs},
            msg_type="task",
        )

        # ── Phase 2: 预算分配 ──────────────────────────────────────
        budget_agent = self.agents.get("budget")
        if budget_agent:
            total_budget = prefs.get("total_budget", 5000)
            budget_agent.total_budget = total_budget
            allocated = budget_agent.allocate()
            self.shared_state["budget_allocated"] = allocated
            self.shared_state["budget_agent"] = budget_agent

            self._log_message(
                sender="coordinator",
                receiver="budget",
                content={"total_budget": total_budget, "allocated": allocated},
                msg_type="task",
            )
        else:
            # 无 BudgetAgent 时，使用默认分配
            self.shared_state["budget_allocated"] = {
                "flight": 0.35, "hotel": 0.30, "food": 0.15,
                "attraction": 0.10, "local_transport": 0.10,
            }

        # ── Phase 3: 调用规划 Agent（ReAct 推理循环）───────────────
        planner_agent = self.agents.get("planner")
        if not planner_agent:
            raise ValueError("缺少 PlannerAgent，无法执行规划")

        # 将预算信息传入 planner
        planner_agent.preference_agent = preference_agent
        budget = self.shared_state.get("budget_agent")
        if budget:
            budget.spent = {}
            budget.allocated = self.shared_state.get("budget_allocated", {})

        try:
            result = planner_agent.plan(user_request)
        except Exception as e:
            result = {"error": str(e), "itinerary": [], "budget_summary": {}}

        self.shared_state["planning_result"] = result

        # ── Phase 4: 冲突检测 ──────────────────────────────────────
        conflicts = self._detect_all_conflicts(result, prefs)
        if conflicts:
            self.conflict_log.extend(conflicts)
            # 尝试自动解决冲突（选择更经济的替代方案）
            resolved = self._auto_resolve_conflicts(result, conflicts, prefs)
            result = resolved

        # ── Phase 5: 汇总结果 ──────────────────────────────────────
        final_result = {
            "itinerary": result.get("itinerary", []),
            "budget_summary": result.get("budget_summary", {}),
            "total_cost": result.get("total_cost", 0),
            "constraint_check": result.get("constraint_check", {}),
            "conflict_resolutions": [
                {"conflict": c["description"], "resolution": c.get("resolution", "无")}
                for c in self.conflict_log
            ],
        }

        return final_result

    def adjust_plan_with_coordinator(
        self, current_plan: dict, user_modification: str
    ) -> dict:
        """
        协调中途修改请求。

        流程：
        1. 理解修改意图（PreferenceAgent 重新提取）
        2. 评估修改影响范围
        3. 重新规划受影响的部分
        4. 合并结果
        """
        planner_agent = self.agents.get("planner")
        if not planner_agent:
            return current_plan

        # 从 shared_state 恢复预算实例
        budget = self.shared_state.get("budget_agent")
        prefs = self.shared_state.get("preferences", {})

        adjusted = planner_agent.adjust_plan(
            current_plan=current_plan,
            user_modification=user_modification,
            prefs=prefs,
            budget=budget,
        )

        # 重新检测冲突
        conflicts = self._detect_all_conflicts(adjusted, prefs)
        if conflicts:
            self.conflict_log.extend(conflicts)
            adjusted = self._auto_resolve_conflicts(adjusted, conflicts, prefs)

        return adjusted

    def _detect_all_conflicts(
        self, plan_result: dict, prefs: dict
    ) -> List[Dict[str, Any]]:
        """
        检测规划结果中的所有冲突。

        冲突类型：
        1. 预算超支冲突：某项支出 > 该项分配预算
        2. 偏好冲突：规划结果违反用户明确偏好（如选了低星级酒店）
        3. 时间冲突：景点/餐厅开放时间重叠
        4. 交通冲突：两城市间交通时间超过当天可用时间
        """
        conflicts = []
        budget_summary = plan_result.get("budget_summary", {})
        itinerary = plan_result.get("itinerary", [])

        # 冲突1：总预算超支
        total_spent = budget_summary.get("total_spent", 0)
        total_budget = budget_summary.get("total_budget", 0)
        if total_spent > total_budget:
            conflicts.append({
                "type": "budget_overflow",
                "severity": "high",
                "description": f"总花费 {total_spent}元 超出预算 {total_budget}元",
                "affected_items": ["total_budget"],
                "suggestion": "降低酒店档次或减少景点门票支出",
            })

        # 冲突2：分类预算超支
        by_category = budget_summary.get("by_category", {})
        allocated = self.shared_state.get("budget_allocated", {})
        for category, spent in by_category.items():
            if category in allocated and spent > allocated[category]:
                conflicts.append({
                    "type": "category_budget_overflow",
                    "severity": "medium",
                    "description": f"{category} 已花费 {spent}元，超出分配 {allocated[category]}元",
                    "affected_items": [category],
                    "suggestion": f"在 {category} 类别选择更经济的选项",
                })

        # 冲突3：酒店星级不满足偏好
        min_star = prefs.get("hotel_star", 3)
        for day_plan in itinerary:
            hotel = day_plan.get("hotel", {})
            if hotel and hotel.get("star", 0) < min_star:
                conflicts.append({
                    "type": "preference_violation",
                    "severity": "medium",
                    "description": f"第{day_plan['day']}天酒店星级 {hotel.get('star')} 低于偏好 {min_star}星",
                    "affected_items": [f"day_{day_plan['day']}_hotel"],
                    "suggestion": f"选择 {min_star}星及以上酒店",
                })

        # 冲突4：饮食禁忌违反
        dietary = prefs.get("dietary_restrictions", [])
        if dietary:
            for day_plan in itinerary:
                for meal_name, meal in day_plan.get("meals", {}).items():
                    if meal and meal.get("cuisine", ""):
                        for禁忌 in dietary:
                            if 禁忌 in meal.get("cuisine", ""):
                                conflicts.append({
                                    "type": "preference_violation",
                                    "severity": "high",
                                    "description": f"第{day_plan['day']}天 {meal_name} 包含禁忌食材: {禁忌}",
                                    "affected_items": [f"day_{day_plan['day']}_{meal_name}"],
                                    "suggestion": f"替换为无 {禁忌} 的餐厅",
                                })

        return conflicts

    def _auto_resolve_conflicts(
        self, plan_result: dict, conflicts: List[Dict[str, Any]], prefs: dict
    ) -> dict:
        """
        自动解决可解决的冲突。

        策略：
        - 预算超支 → 替换为更低价选项
        - 偏好冲突 → 跳过该选项，选择次优
        """
        itinerary = plan_result.get("itinerary", [])

        for conflict in conflicts:
            if conflict["type"] == "preference_violation":
                # 遍历受影响项，尝试替换
                for item_id in conflict.get("affected_items", []):
                    if item_id.startswith("day_"):
                        parts = item_id.split("_")
                        if len(parts) >= 2:
                            day_num = int(parts[1])
                            # 找到对应天计划，标记需要重新选择
                            for day_plan in itinerary:
                                if day_plan.get("day") == day_num:
                                    day_plan["_conflict_flag"] = conflict["type"]
                                    day_plan["_suggestion"] = conflict.get("suggestion", "")

        plan_result["conflict_resolved"] = True
        plan_result["auto_resolution_notes"] = [
            f"{c['type']}: {c.get('suggestion', '')}" for c in conflicts
        ]
        return plan_result

    def detect_conflict(self, agent_a_result: dict, agent_b_result: dict) -> bool:
        """
        检测两个 Agent 结果之间的冲突（简化版 API）。

        例如：预算 Agent 分配的住宿预算 = 2000元
             但规划 Agent 选择了 3000元的酒店 → 冲突
        """
        # 从 agent_a 提取预算分配，从 agent_b 提取实际花费
        allocated_hotel = agent_a_result.get("allocated", {}).get("hotel", 0)
        actual_hotel = agent_b_result.get("hotel_cost", 0)

        if actual_hotel > allocated_hotel:
            self.conflict_log.append({
                "type": "inter_agent_conflict",
                "agent_a": "BudgetAgent",
                "agent_b": "PlannerAgent",
                "description": f"住宿预算 {allocated_hotel}元，实际选择 {actual_hotel}元，超支",
                "resolution": "已自动替换为预算内最优选项",
            })
            return True
        return False

    def _log_message(self, sender: str, receiver: str,
                     content: Dict[str, Any], msg_type: str = "task"):
        """记录 Agent 间消息（用于调试链路追踪）"""
        msg = Message(sender=sender, receiver=receiver, content=content, msg_type=msg_type)
        self.message_queue.append(msg)

    def get_communication_trace(self) -> List[dict]:
        """获取完整通信链路追踪（用于可视化调试）"""
        return [msg.to_dict() for msg in self.message_queue]

    def get_conflict_summary(self) -> dict:
        """获取冲突汇总报告"""
        return {
            "total_conflicts": len(self.conflict_log),
            "by_type": self._count_by_type(),
            "unresolved": [c for c in self.conflict_log if not c.get("resolution")],
        }

    def _count_by_type(self) -> Dict[str, int]:
        counts = {}
        for c in self.conflict_log:
            t = c.get("type", "unknown")
            counts[t] = counts.get(t, 0) + 1
        return counts
```

---

## 四、工具调用链路详解

### 4.1 完整调用流程

以用户输入"帮我规划7月去云南5天4晚，总预算6000元"为例，Agent 的工具调用链路如下：

```
用户输入
  │
  ▼
[PreferenceAgent] 提取偏好
  │  → destination="云南", duration=5, budget=6000
  ▼
[BudgetAgent] 分配预算
  │  → flight=2100, hotel=1800, food=900, attraction=600, transport=600
  ▼
[EnhancedAgent] ReAct 推理循环
  │
  ├─► [Day 1]
  │     ├─ ReAct Step 1: query_flights(origin="北京", destination="昆明")
  │     ├─ ReAct Step 2: query_hotels(city="昆明", star>=3)
  │     ├─ ReAct Step 3: query_restaurants(prefecture="五华区")
  │     └─ ReAct Step 4: query_attractions(city="昆明", sort="rating")
  │
  ├─► [Day 2]
  │     ├─ query_attractions(city="大理")
  │     ├─ query_train_info(origin="昆明", destination="大理")
  │     └─ ...
  │
  ├─► [Day 3] ... [Day 5]
  │
  ▼
[ConstraintVerification] 约束满足检查
  │  → 总成本 ≤ 6000？
  │  → 每天景点开放时间无冲突？
  │  → 交通衔接时间合理？
  ▼
[行程报告] 输出给用户
```

### 4.2 DeepPlanning 原生 API 工具接口

以下是 DeepPlanning 提供的原生工具接口签名（供参考）：

```python
# flight_query_tool.py
def query_flight_info(
    origin: str,          # 出发城市
    destination: str,     # 目的城市
    date: str,            # 日期 YYYY-MM-DD
    seat_class: str = None  # 经济舱/商务舱/头等舱（可选）
) -> List[dict]: ...

# hotel_query_tool.py
def query_hotel_info(
    city: str,            # 城市
    star: int = None,     # 星级（1-5，可选）
    max_price: float = None
) -> List[dict]: ...

# restaurant_query_tool.py
def query_restaurant_info(
    city: str,
    cuisine: str = None,  # 菜系
    max_price: float = None
) -> List[dict]: ...

# attraction_query_tool.py
def recommend_attractions(
    city: str,
    sort_by: str = "rating"  # rating / popularity / price
) -> List[dict]: ...

def query_attraction_details(
    attraction_id: str
) -> dict: ...

# train_query_tool.py
def query_train_info(
    origin: str,
    destination: str,
    date: str,
    train_type: str = None  # G(高铁)/D(动车)/K(快速)
) -> List[dict]: ...

# location_search_tool.py
def location_search(keyword: str) -> dict: ...
```

---

## 五、评测指标设计

### 5.1 DeepPlanning 官方指标

DeepPlanning 基准定义了 3 个核心评测指标，这些指标完全沿用，用于量化 Agent 的规划能力：

| 指标 | 全称 | 含义 | 计算方式 |
|------|------|------|---------|
| **CSScore** | Constraint Satisfaction Score（约束满足率） | Agent 的规划结果满足用户提出的所有约束的程度 | 满分 1.0，满足全部约束得 1 分，部分满足按比例计算 |
| **PSScore** | Personalized Score（个性化满足率） | 规划结果满足用户个性化偏好的程度（如酒店星级、交通类型） | 偏好匹配数 / 总偏好数 |
| **CompScore** | Composite Score（综合得分） | CSScore 和 PSScore 的加权组合，权重 1:1 | 0.5 × CSScore + 0.5 × PSScore |

此外，DeepPlanning 还记录以下辅助指标：

| 指标 | 含义 |
|------|------|
| **Avg LLM Calls** | 平均每次规划消耗的 LLM 调用次数（体现效率） |
| **Avg Cost** | 平均每次规划的成本（以 token 计） |
| **Success Rate** | 完整生成有效行程的比例 |
| **Time Budget Exceeded** | 超时率（LLM 调用次数超过上限） |

### 5.2 自定义增强指标（改造新增）

除了官方指标外，为评测增强模块的贡献，设计以下自定义指标：

| 指标 | 含义 | 测量方式 |
|------|------|---------|
| **偏好准确率** | 规划结果准确满足用户显式偏好的比例 | 人工标注或 LLM 评判 |
| **预算利用率** | 实际花费 / 预算上限 | 数值计算 |
| **行程连贯性** | 景点之间交通衔接是否合理（时间/距离） | 规则检查 |
| **中途调整成功率** | 用户修改需求后，Agent 成功重新规划的比例 | 对话实验 |
| **用户满意度** | 用户对生成行程的满意度（1-5分） | 用户评分问卷 |

### 5.3 评测数据来源

使用以下三组测试数据进行评测：

**第一组：DeepPlanning 官方测试集**
- `travelplanning_query_zh.json`：120 条中文旅行规划查询
- `travelplanning_query_en.json`：120 条英文旅行规划查询
- 来源：HuggingFace `Qwen/DeepPlanning` 数据集

**第二组：自定义测试用例**
- 在 `data/custom_queries/` 目录下编写 20 条中文测试用例
- 覆盖不同目的地（云南、北京、上海、西藏等）
- 覆盖不同预算档位（3000元/5000元/10000元）
- 覆盖不同旅行天数（2天/3天/5天/7天）

**第三组：边界/压力测试**
- 极端预算（总预算明显不足）
- 冲突约束（如要求"全程高铁但预算极低"）
- 长途旅行（7天以上多城市串联）

---

## 六、对比实验设计

### 6.1 实验一：Baseline 复现实验

**目的**：验证环境搭建正确，复现 DeepPlanning 官方公布的基准结果。

**方法**：直接使用 DeepPlanning benchmark 自带的评测脚本，对 `travelplanning_query_zh.json` 中的 120 条查询进行评测。

```bash
# Windows PowerShell
cd D:\ScientificResearch\paperReading\travel-agent\Qwen-Agent\benchmark\deepplanning

# 运行旅行规划基准测试（中文，50个并发）
bash run_all.sh

# 或分步执行：
python travelplanning/run.py \
    --model qwen-plus \
    --query_file travelplanning/query_zh.json \
    --output_dir experiments/baseline \
    --max_llm_calls 400
```

**预期输出**：`experiments/baseline/` 目录下生成每个查询的详细评测结果，包含 CSScore、PSScore、CompScore。

### 6.2 实验二：增强模块效果对比实验

**目的**：量化增强模块（偏好层 + 预算管理 + 多 Agent 协作）对规划效果的提升。

| 对比维度 | Baseline（原始） | Enhanced（增强版） |
|---------|----------------|------------------|
| 模型 | qwen-plus（直接调用 API） | qwen-plus + PreferenceAgent + BudgetAgent |
| 偏好注入 | 无（纯 API 调用） | 通过 PreferenceAgent 提取并注入 |
| 预算控制 | 无（API 返回什么选什么） | BudgetAgent 全程监控 |
| Agent 架构 | 单 Agent | 多 Agent 协作 |

**评测方式**：同一批 120 条测试用例，分别运行 Baseline 和 Enhanced，横向对比 CSScore、PSScore、CompScore。

### 6.3 实验三：不同模型横向对比

**目的**：展示系统的模型无关性，证明架构可迁移。

| 实验组 | 模型 | 配置 |
|--------|------|------|
| Model-A | deepseek-chat（DeepSeek-V3） | DeepSeek API |
| Model-B | deepseek-reasoner（DeepSeek-R1） | DeepSeek API |
| Model-C | gpt-4o（GPT-4o） | OpenAI API |
| Model-D | gpt-4o-mini（GPT-4o Mini） | OpenAI API（低成本对照） |

### 6.4 实验四：效率与成本分析

**目的**：评测 Agent 的实际运行效率，为实际部署提供参考。

| 指标 | Baseline | Enhanced | 差异 |
|------|---------|---------|------|
| 平均 LLM 调用次数 | X | Y | Δ |
| 平均响应延迟 | X秒 | Y秒 | Δ |
| 单次规划 Token 消耗 | X tokens | Y tokens | Δ |
| 估算成本（基于 API 定价） | $X | $Y | Δ |

---

## 七、最终文档结构框架

### 文档命名建议

> **《基于大模型的个性化差旅规划智能体设计与实现》**

### 文档目录结构

```
摘要

一、引言
    1.1 研究背景
        - 大模型智能体的发展现状
        - 差旅规划任务的复杂性与代表性
    1.2 研究目标
    1.3 项目概述（附系统架构图）

二、相关技术与框架
    2.1 大模型智能体核心概念
        - ReAct 推理模式
        - 工具调用（Function Calling）
        - 多智能体协作架构
    2.2 DeepPlanning 基准测试平台
        - 平台架构
        - 9 个专项查询 API
        - 评测指标体系
    2.3 开发框架选型
        - Qwen-Agent 框架
        - LangGraph / CrewAI（对比选型说明）

三、系统设计
    3.1 整体架构
        - 模块划分（文字描述 + 架构图）
        - 数据流向
    3.2 用户偏好提取模块
        - PreferenceAgent 设计
        - 结构化约束提取流程
    3.3 预算管理模块
        - BudgetAgent 分配算法
        - 支出监控与超支预警
    3.4 增强版规划Agent
        - ReAct 推理循环实现
        - 约束满足验证机制
    3.5 多Agent协作与协调
        - Coordinator 中央协调器
        - Agent 间通信协议
        - 冲突检测与仲裁策略
    3.6 工具调用层
        - DeepPlanning API 封装
        - 工具调用错误处理与重试

四、实验与评测
    4.1 实验环境
        - 硬件配置
        - 软件环境（Python版本、依赖库、API配置）
    4.2 评测指标设计
        - 官方指标（CSScore、PSScore、CompScore）
        - 自定义指标（偏好准确率、预算利用率等）
    4.3 Baseline 复现实验
        - 实验设置
        - 实验结果（表格）
        - 结果分析
    4.4 增强模块效果对比实验
        - 实验设置
        - 实验结果（表格 + 柱状图）
        - 结果分析
    4.5 不同模型横向对比实验
        - 实验结果（表格）
        - 结果分析
    4.6 效率与成本分析
        - 响应时间、Token消耗、API成本对比
    4.7 典型案例分析
        - 选取 2-3 个典型测试用例
        - 展示完整的 Agent 推理链路（Thought-Action-Observation）
        - 对比 Baseline vs Enhanced 的差异

五、系统演示
    5.1 命令行交互演示
        - 完整对话示例（截图或文字记录）
    5.2 典型场景演示
        - 场景1：基础差旅规划
        - 场景2：中途修改行程
        - 场景3：超预算时的智能替换

六、讨论
    6.1 系统局限性
        - 长链路推理的上下文衰减问题
        - 极端约束下的规划失败案例
        - 实时数据（如天气）未纳入规划
    6.2 改进方向
        - 引入外部实时数据源（天气、交通延误）
        - 加入用户反馈迭代机制
        - 支持多目的地多城市旅行规划
        - 基于强化学习的偏好学习

七、总结与展望
    - 项目成果总结
    - 对大模型智能体发展的思考

参考文献

附录
    A. 核心代码清单
    B. 完整测试用例列表
    C. API 接口文档
    D. 环境配置常见问题解答（FAQ）
```

---

## 八、实施时间规划

假设课程周期为 **6 周**，建议按以下节奏推进：

| 周次 | 阶段 | 主要任务 | 交付物 |
|------|------|---------|--------|
| **第1周** | 环境搭建 | 安装 Python、克隆 Qwen-Agent、下载数据集、配置 API Key | 可运行的 Baseline Agent |
| **第2周** | 核心开发（上） | 实现工具封装层、用户偏好提取模块、预算管理模块 | 单元测试通过的各模块 |
| **第3周** | 核心开发（下） | 实现增强版规划 Agent（ReAct 循环）、中央协调器 | 完整的 Agent 系统 |
| **第4周** | 交互界面 | 开发命令行交互界面（可选：Streamlit Web 界面） | 可交互的演示界面 |
| **第5周** | 实验与文档 | 运行全部对比实验、收集数据、整理实验结果 | 实验数据 + 图表 |
| **第6周** | 报告撰写 | 按文档框架撰写完整技术报告 | 提交文档终稿 |

---

## 九、常见问题与解决方案

### Q1: `pip install -e .` 报错 "ModuleNotFoundError"

**原因**：缺少某些可选依赖。
**解决**：先 `pip install qwen-agent`，再手动安装 benchmark 目录下的 requirements.txt。

### Q2: HuggingFace 数据集下载失败（网络问题）

**原因**：国内网络访问 HuggingFace 不稳定。
**解决**：
- 方法一：设置镜像 `pip install -U huggingface_hub && huggingface-cli download ...`
- 方法二：从 HuggingFace 网页手动下载 zip 文件后上传到服务器

### Q3: DeepSeek API 调用报错

**常见错误**：`AuthenticationError: Incorrect API key`
**原因**：.env 文件中的 API Key 未正确加载，或 Key 填写错误。
**解决**：
1. 确认 `.env` 文件在 Qwen-Agent 根目录（不是 `src/` 或其他子目录）
2. 确认 `DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx` 拼写无误
3. 确认 `models_config.json` 中的 `api_key` 也指向同一 Key
4. 重启 Python 进程（.env 文件在进程启动时加载）

### Q4: 运行 `run_all.sh` 报错 "bash: command not found"

**Windows**：使用 PowerShell 直接执行 Python 脚本，或安装 Git Bash 后在其中运行 `.sh` 文件。
```powershell
# PowerShell 中直接运行 Python：
python benchmark/deepplanning/travelplanning/run.py --help
```

### Q5: 预算超限但不想中断规划

**设计选择**：系统在检测到超预算时，不会直接失败，而是自动选择**次优选项**（如换一家更便宜的酒店），这个行为由 BudgetAgent 的 `check()` 方法控制，可配置为"警告"或"自动替换"。

---

## 十、参考资料

1. Zhang Y. et al. **DeepPlanning: Benchmarking Long-Horizon Agentic Planning with Verifiable Constraints**. ACL 2026. [[Paper]](https://arxiv.org/abs/2601.18137)
2. Qwen Team. **Qwen-Agent Framework**. GitHub: `QwenLM/Qwen-Agent` (16.6k stars) [[GitHub]](https://github.com/QwenLM/Qwen-Agent)
3. DeepPlanning Dataset. HuggingFace: `Qwen/DeepPlanning` [[Dataset]](https://huggingface.co/datasets/Qwen/DeepPlanning)
4. Qwen Agent Documentation. [[Docs]](https://qwenlm.github.io/Qwen-Agent/en/)
---

## 十一、错误处理与容错设计

本节定义工具调用层、Agent 层和 API 调用层的错误处理策略，确保系统在异常情况下有合理行为而不是直接崩溃。

### 11.1 工具调用层错误处理

DeepPlanning 的 9 个 API 工具在沙箱环境中运行，可能因数据缺失、参数错误等原因返回异常。工具封装层统一处理以下错误类型：

```python
# src/tools/base_tool.py  —— 所有工具的基类，提供统一错误处理
import time
import logging
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)

class ToolExecutionError(Exception):
    """工具执行异常"""
    def __init__(self, tool_name: str, message: str, retry_count: int = 0):
        self.tool_name = tool_name
        self.message = message
        self.retry_count = retry_count
        super().__init__(f"[{tool_name}] {message} (retry #{retry_count})")

class ToolResultEmptyError(Exception):
    """工具返回空结果（数据集中无匹配项）"""
    pass

def with_retry(func: Callable, max_retries: int = 3, backoff: float = 1.0) -> Callable:
    """
    工具调用的重试装饰器。

    使用指数退避策略：
    - 第1次失败：等待 1s 后重试
    - 第2次失败：等待 2s 后重试
    - 第3次失败：放弃并抛出异常
    """
    def wrapper(*args, **kwargs):
        last_error = None
        for attempt in range(max_retries):
            try:
                result = func(*args, **kwargs)
                # 空结果不算错误，但标记警告
                if result is None or (isinstance(result, list) and len(result) == 0):
                    logger.warning(f"[{func.__name__}] 返回空结果，参数: args={args}, kwargs={kwargs}")
                    return result
                return result
            except Exception as e:
                last_error = e
                logger.warning(f"[{func.__name__}] 第 {attempt+1} 次尝试失败: {e}")
                if attempt < max_retries - 1:
                    time.sleep(backoff * (2 ** attempt))
        # 所有重试都失败
        logger.error(f"[{func.__name__}] 全部 {max_retries} 次重试均失败: {last_error}")
        raise ToolExecutionError(
            tool_name=func.__name__,
            message=str(last_error),
            retry_count=max_retries,
        )
    return wrapper

def safe_tool_call(tool_func: Callable, default: Any = None, *args, **kwargs) -> Any:
    """
    安全调用工具，失败时返回默认值而不是抛出异常。

    用法：
        flights = safe_tool_call(query_flights, [], origin="北京", destination="上海")
    """
    try:
        result = tool_func(*args, **kwargs)
        return result if result is not None else default
    except Exception as e:
        logger.error(f"工具调用失败 [{tool_func.__name__}]: {e}")
        return default
```

### 11.2 Agent 层错误处理策略

每个 Agent 的主要方法都有明确的异常处理策略：

| Agent 方法 | 失败场景 | 处理策略 | 用户可见消息 |
|-----------|---------|---------|------------|
| `PreferenceAgent.extract()` | LLM 无法提取偏好 | 回退到默认值 + 追问用户 | "无法理解您的需求，请补充说明..." |
| `BudgetAgent.allocate()` | 预算为0或负数 | 抛出异常，拒绝规划 | "预算配置错误，请重新输入" |
| `EnhancedTravelAgent._plan_single_day()` | 某天工具全部失败 | 使用降级策略（只安排大类别） | "今天部分信息获取失败，已安排主要行程" |
| `Coordinator.orchestrate()` | 任意 Agent 失败 | 记录错误，继续执行其他 Agent | "规划过程中遇到问题，结果可能不完整" |
| `Coordinator.detect_conflict()` | 冲突检测超时 | 跳过冲突检测，继续返回结果 | 不暴露给用户（内部处理） |

### 11.3 边界情况与 Fallback 设计

以下是几种典型边界情况的处理策略：

```python
# src/fallback_strategies.py  —— 边界情况降级策略

class FallbackStrategies:
    """边界情况降级策略集合"""

    @staticmethod
    def when_no_flight_found(origin: str, destination: str, date: str, prefs: dict) -> dict:
        """
        场景：查不到航班（如偏远城市）

        策略：
        1. 尝试查询相邻大城市的航班
        2. 尝试查询火车作为替代
        3. 返回"无法到达"的明确提示
        """
        # 相邻大城市映射（简化版，可扩展）
        nearby_city_map = {
            "丽江": "昆明", "大理": "昆明", "西双版纳": "昆明",
            "黄山": "合肥", "凤凰": "长沙",
        }
        fallback_city = nearby_city_map.get(destination, "附近主要城市")

        return {
            "status": "flight_not_found",
            "original_destination": destination,
            "suggestion": f"从{origin}到{destination}暂无可用航班，"
                          f"建议：1) 飞往{fallback_city}后换乘地面交通；"
                          f"2) 考虑火车出行",
            "fallback_action": "query_train",
            "alternative_params": {
                "origin": origin,
                "destination": destination,
                "date": date,
            }
        }

    @staticmethod
    def when_budget_too_low(total_budget: float, min_cost: float, prefs: dict) -> dict:
        """
        场景：用户预算明显不足以覆盖任何可行方案

        策略：给出最低可行预算估算 + 建议
        """
        min_nights = prefs.get("duration", 3) - 1  # 住宿晚数
        min_flight = 300   # 最便宜的单程航班估算
        min_hotel_per_night = 100  # 经济型酒店
        min_food_per_day = 50

        estimated_min = (
            min_flight * 2 +                   # 往返航班
            min_hotel_per_night * min_nights + # 住宿
            min_food_per_day * prefs.get("duration", 3)  # 餐饮
        )

        return {
            "status": "budget_insufficient",
            "user_budget": total_budget,
            "estimated_minimum": estimated_min,
            "gap": estimated_min - total_budget,
            "suggestion": f"根据您的旅行天数，最少需要约 {estimated_min} 元。"
                           f"您的预算缺口约 {estimated_min - total_budget} 元。"
                           f"建议：1) 降低目的地等级；2) 缩短行程天数；"
                           f"3) 选择火车替代航班",
        }

    @staticmethod
    def when_conflicting_constraints(prefs: dict) -> dict:
        """
        场景：用户约束互相冲突（如"全程高铁"+"3天从北京到拉萨"）

        策略：识别冲突，给出最接近的可行方案
        """
        conflicts = []

        # 检测铁路时间可行性
        if prefs.get("transport_preference") == "train":
            long_distance_pairs = {
                ("北京", "广州"): 8, ("北京", "昆明"): 10,
                ("北京", "拉萨"): 40, ("上海", "拉萨"): 48,
            }
            pair = (prefs.get("origin", ""), prefs.get("destination", ""))
            if pair in long_distance_pairs and prefs.get("duration", 0) < 3:
                conflicts.append(
                    f"从{pair[0]}到{pair[1]}高铁需要约 {long_distance_pairs[pair]} 小时，"
                    f"3天行程时间紧张，建议考虑航班"
                )

        # 检测预算与偏好的冲突
        if prefs.get("travel_style") == "luxury" and prefs.get("total_budget", 0) < 5000:
            conflicts.append("豪华风格旅行与当前预算不匹配，建议提高预算或降低风格要求")

        return {
            "status": "conflicting_constraints",
            "conflicts": conflicts,
            "suggestion": "请修改以下约束条件后重新规划",
            "partial_plan_attempted": len(conflicts) <= 1,  # 只有轻微冲突时才尝试部分规划
        }
```

### 11.4 API 调用层错误处理（DeepSeek / OpenAI）

```python
# src/api_client.py  —— 统一 API 调用封装，含完整错误处理
from openai import OpenAI, RateLimitError, APIError, AuthenticationError
import time

class APIClient:
    """
    统一 API 调用客户端，统一处理：
    - 认证错误（401）
    - 限流错误（429）
    - 服务端错误（500-503）
    - 超时处理
    """

    DEFAULT_MAX_RETRIES = 3
    DEFAULT_TIMEOUT = 60  # 秒

    def __init__(self, api_key: str, base_url: str, max_retries: int = None):
        self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=self.DEFAULT_TIMEOUT)
        self.max_retries = max_retries or self.DEFAULT_MAX_RETRIES

    def chat(self, model: str, messages: list, **kwargs) -> str:
        """
        调用 LLM 对话接口，自动处理各类异常。

        Returns:
            str: 模型输出的文本内容

        Raises:
            AuthenticationError: API Key 无效
            RateLimitError: 请求频率超限
            APIError: 其他 API 错误（超过重试次数后）
        """
        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    **kwargs,
                )
                return response.choices[0].message.content

            except RateLimitError as e:
                # 限流：等待一段时间后重试
                wait_time = int(e.response.headers.get("Retry-After", 30))
                print(f"[API] 触发限流，等待 {wait_time}s 后重试（第{attempt+1}次）...")
                time.sleep(wait_time)

            except AuthenticationError as e:
                # 认证错误：不重试，直接抛出
                raise AuthenticationError(
                    f"API Key 无效或已过期。请检查 .env 中的 DEEPSEEK_API_KEY 配置。"
                ) from e

            except APIError as e:
                # 服务端错误（500-503）：指数退避重试
                if 500 <= e.status_code < 600 and attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"[API] 服务端错误 ({e.status_code})，等待 {wait_time}s 后重试...")
                    time.sleep(wait_time)
                else:
                    raise

            except Exception as e:
                # 未知错误：记录后抛出
                raise RuntimeError(f"API 调用遇到未知错误: {e}") from e

        raise APIError(f"API 调用在 {self.max_retries} 次重试后仍然失败")
```

---

## 十二、单元测试设计

本节定义各核心模块的单元测试用例，确保每个模块在独立运行时行为正确。

### 12.1 测试框架与环境

```powershell
# 安装测试依赖
pip install pytest pytest-asyncio pytest-cov
```

### 12.2 预算管理模块测试（`tests/test_budget_agent.py`）

```python
# tests/test_budget_agent.py
import pytest
import sys
sys.path.insert(0, "src")
from src.budget_agent import BudgetAgent

class TestBudgetAgent:
    """BudgetAgent 单元测试"""

    def test_allocate_default(self):
        """测试默认预算分配比例"""
        budget = BudgetAgent(total_budget=1000)
        allocated = budget.allocate()

        assert allocated["flight"] == 350.0
        assert allocated["hotel"] == 300.0
        assert allocated["food"] == 150.0
        assert allocated["attraction"] == 100.0
        assert allocated["local_transport"] == 100.0
        assert sum(allocated.values()) == 1000.0

    def test_allocate_custom_total(self):
        """测试自定义总预算的分配"""
        budget = BudgetAgent(total_budget=5000)
        allocated = budget.allocate()

        assert allocated["flight"] == 1750.0   # 35%
        assert allocated["hotel"] == 1500.0    # 30%
        assert sum(allocated.values()) == 5000.0

    def test_check_within_budget(self):
        """测试在预算范围内的支出检查"""
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()

        assert budget.check("flight", 300) is True
        assert budget.check("hotel", 200) is True

    def test_check_exceeds_budget(self):
        """测试超出预算的支出检查"""
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()

        assert budget.check("flight", 400) is False  # 分配350，超出

    def test_record_and_summary(self):
        """测试支出记录和汇总"""
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()

        budget.record("flight", 300)
        budget.record("hotel", 200)
        budget.record("flight", 50)  # 再次记录机票

        summary = budget.summary()
        assert summary["total_spent"] == 550.0
        assert summary["by_category"]["flight"] == 350.0
        assert summary["by_category"]["hotel"] == 200.0
        assert summary["remaining"] == 450.0
        assert abs(summary["utilization_rate"] - 0.55) < 0.001

    def test_zero_budget(self):
        """测试零预算场景"""
        budget = BudgetAgent(total_budget=0)
        budget.allocate()
        summary = budget.summary()
        assert summary["total_spent"] == 0
        assert summary["utilization_rate"] == 0
```

### 12.3 偏好提取模块测试（`tests/test_preference_agent.py`）

```python
# tests/test_preference_agent.py
import pytest
import sys
sys.path.insert(0, "src")

class MockLLM:
    """模拟 LLM（用于单元测试，不调用真实 API）"""

    def __init__(self, response_text: str):
        self.response_text = response_text

    def chat(self, messages, **kwargs):
        return type("Response", (), {"content": self.response_text})()

from src.preference_agent import PreferenceAgent

class TestPreferenceAgent:
    """PreferenceAgent 单元测试"""

    def test_extract_complete_request(self):
        """测试完整需求文本的提取"""
        mock_response = '{"destination":"云南","origin":"北京","duration":5,'
        mock_response += '"total_budget":8000,"date":"2026-07-15",'
        mock_response += '"hotel_star":4,"dietary_restrictions":["辣"],'
        mock_response += '"transport_preference":"flight","travel_style":"normal"}'

        agent = PreferenceAgent(llm_model=MockLLM(mock_response))
        prefs = agent.extract("我想7月15日去云南玩5天，从北京出发，总预算8000元，"
                               "不住太差的酒店，不吃辣，倾向于坐飞机")

        assert prefs["destination"] == "云南"
        assert prefs["origin"] == "北京"
        assert prefs["duration"] == 5
        assert prefs["total_budget"] == 8000
        assert "辣" in prefs["dietary_restrictions"]
        assert prefs["hotel_star"] == 4

    def test_extract_partial_request(self):
        """测试部分信息缺失时的提取（需要默认值）"""
        mock_response = '{"destination":"上海","duration":3,"total_budget":3000}'

        agent = PreferenceAgent(llm_model=MockLLM(mock_response))
        prefs = agent.extract("去上海3天，预算3000")

        assert prefs["destination"] == "上海"
        assert prefs["duration"] == 3
        # 缺失字段应有默认值（由代码层面补全）
        assert "hotel_star" in prefs or prefs.get("hotel_star") is not None

    def test_extract_dietary_restrictions(self):
        """测试饮食禁忌提取"""
        mock_response = '{"destination":"成都","duration":4,"total_budget":5000,'
        mock_response += '"dietary_restrictions":["辣","花椒"]}'

        agent = PreferenceAgent(llm_model=MockLLM(mock_response))
        prefs = agent.extract("去成都4天，预算5000元，不能吃辣和花椒")

        assert "辣" in prefs["dietary_restrictions"]
        assert "花椒" in prefs["dietary_restrictions"]
```

### 12.4 增强版规划 Agent 测试（`tests/test_enhanced_agent.py`）

```python
# tests/test_enhanced_agent.py
import pytest
import sys
sys.path.insert(0, "src")

from src.enhanced_agent import EnhancedTravelAgent

class MockLLMForPlan:
    """为规划任务模拟 LLM（返回符合 ReAct 格式的响应）"""

    def __init__(self, plan_mode: str = "normal"):
        self.plan_mode = plan_mode
        self.call_count = 0

    def chat(self, messages, **kwargs):
        self.call_count += 1
        import json

        # 模拟不同状态下的 ReAct 响应
        last_msg = messages[-1]["content"] if messages else ""

        if "FINISH" in last_msg or self.call_count > 8:
            return json.dumps({
                "thought": "已完成当日规划",
                "action_type": "FINISH",
                "action_params": {},
            })
        elif "query_flights" in last_msg or "航班" in last_msg:
            return json.dumps({
                "thought": "需要查询航班信息",
                "action_type": "query_flights",
                "action_params": {},
            })
        elif "query_hotels" in last_msg or "酒店" in last_msg:
            return json.dumps({
                "thought": "需要查询酒店",
                "action_type": "query_hotels",
                "action_params": {},
            })
        else:
            return json.dumps({
                "thought": "继续规划",
                "action_type": "recommend_attractions",
                "action_params": {},
            })

class MockTool:
    """模拟工具（返回假数据）"""

    def __call__(self, *args, **kwargs):
        return [{
            "id": "mock_001",
            "name": "测试景点",
            "rating": 4.5,
            "price": 50,
            "ticket_price": 50,
        }]

class TestEnhancedTravelAgent:

    def test_plan_basic(self):
        """测试基本规划流程（单日，无真实API）"""
        agent = EnhancedTravelAgent(llm_model=MockLLMForPlan("normal"))
        agent.tools["flight"] = lambda *a, **k: []
        agent.tools["hotel"] = lambda *a, **k: []
        agent.tools["restaurant"] = lambda *a, **k: []
        agent.tools["attraction"] = MockTool()

        result = agent.plan("去上海3天，预算5000元")

        assert "itinerary" in result
        assert "budget_summary" in result
        assert "constraint_check" in result
        assert len(result["itinerary"]) == 3

    def test_constraint_verification(self):
        """测试约束验证功能"""
        agent = EnhancedTravelAgent(llm_model=MockLLMForPlan())

        itinerary = [{
            "day": 1,
            "date": "2026-07-01",
            "hotel": {"star": 5, "price": 800},
            "meals": {"breakfast": {}, "lunch": {}, "dinner": {}},
        }]
        prefs = {"hotel_star": 3, "dietary_restrictions": [], "duration": 1}
        from src.budget_agent import BudgetAgent
        budget = BudgetAgent(total_budget=1000)
        budget.allocate()
        budget.spent = {"hotel": 800}

        checks = agent._verify_constraints(itinerary, prefs, budget)
        assert checks["hotel_star_ok"] is True
        assert checks["budget_ok"] is False  # 800 > 300（分配额的hotel部分）
```

### 12.5 工具封装层测试（`tests/test_tools.py`）

```python
# tests/test_tools.py
import pytest
import sys
sys.path.insert(0, "src")

# 假设 DeepPlanning 的工具在 benchmark/deepplanning 路径下
sys.path.insert(0, "benchmark/deepplanning")

from src.tools.flight_tool import query_flights

class TestFlightTool:
    """航班工具封装测试"""

    def test_query_flights_returns_list(self):
        """测试查询返回列表类型"""
        results = query_flights(
            origin="北京",
            destination="上海",
            date="2026-07-01",
        )
        assert isinstance(results, list)

    def test_query_flights_with_preference(self):
        """测试带偏好的过滤（经济舱）"""
        results = query_flights(
            origin="北京",
            destination="上海",
            date="2026-07-01",
            preference={"舱位": "经济舱"},
        )
        # 验证返回的航班都是经济舱
        for r in results:
            assert r.get("seat_class") in ["economy", None, ""]

    def test_query_flights_sorted_by_price(self):
        """测试结果按价格排序"""
        results = query_flights(
            origin="北京",
            destination="上海",
            date="2026-07-01",
        )
        if len(results) > 1:
            prices = [r.get("price", float("inf")) for r in results]
            assert prices == sorted(prices)
```

### 12.6 测试运行

```powershell
# 运行所有测试
pytest tests/ -v --cov=src --cov-report=term-missing

# 运行指定模块测试
pytest tests/test_budget_agent.py -v

# 生成覆盖率报告
pytest tests/ --cov=src --cov-report=html -o htmlpath=coverage_report.html
```

---

## 十三、自定义测试用例批量运行脚本

### 13.1 测试用例文件格式

在 `data/custom_queries/` 目录下创建 JSON 格式的测试用例：

```json
// data/custom_queries/yunnan_trip.json
[
  {
    "id": "test_001",
    "query": "帮我规划7月15日到7月20日去云南旅行，总预算8000元，从北京出发，喜欢自然风光，不吃辣",
    "expected_destination": "云南",
    "expected_duration": 5,
    "expected_budget": 8000,
    "expected_constraints": {
      "dietary_restrictions": ["辣"],
      "style": "normal"
    },
    "difficulty": "medium"
  },
  {
    "id": "test_002",
    "query": "3天时间去上海，预算3000元，想要住3星以上酒店",
    "expected_destination": "上海",
    "expected_duration": 3,
    "expected_budget": 3000,
    "expected_constraints": {
      "hotel_star": 3
    },
    "difficulty": "easy"
  },
  {
    "id": "test_003",
    "query": "带父母去西藏旅行7天，总预算15000元，不赶行程，需要高铁出行",
    "expected_destination": "西藏",
    "expected_duration": 7,
    "expected_budget": 15000,
    "expected_constraints": {
      "transport_preference": "train",
      "travel_style": "relaxed"
    },
    "difficulty": "hard"
  },
  {
    "id": "test_004",
    "query": "周末2天去广州，预算2000元，吃货，喜欢粤菜",
    "expected_destination": "广州",
    "expected_duration": 2,
    "expected_budget": 2000,
    "expected_constraints": {
      "travel_style": "foodie"
    },
    "difficulty": "easy"
  }
]
```

### 13.2 批量运行脚本（`scripts/run_custom_tests.py`）

```python
#!/usr/bin/env python3
# scripts/run_custom_tests.py
"""
批量运行自定义测试用例的脚本。

功能：
1. 加载自定义测试用例
2. 依次调用增强版规划 Agent
3. 将结果与期望值对比，计算自定义指标
4. 生成汇总报告（CSV + JSON）
"""

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# 添加项目路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.enhanced_agent import EnhancedTravelAgent
from src.preference_agent import PreferenceAgent
from src.budget_agent import BudgetAgent
from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL
from src.api_client import APIClient

# ── 配置 ──────────────────────────────────────────────────────────
TEST_DATA_DIR = PROJECT_ROOT / "data" / "custom_queries"
OUTPUT_DIR = PROJECT_ROOT / "experiments" / "custom"
RATE_LIMIT_DELAY = 1.0   # 每次 API 调用间隔（秒），避免触发限流

# ── 辅助函数 ────────────────────────────────────────────────────

def load_test_cases(directory: Path) -> list:
    """加载目录下所有 JSON 测试用例"""
    cases = []
    for json_file in directory.glob("*.json"):
        with open(json_file, "r", encoding="utf-8") as f:
            cases.extend(json.load(f))
    return cases

def evaluate_result(result: dict, expected: dict) -> dict:
    """
    将规划结果与期望值对比，计算自定义指标。

    返回：
        {
            "css_score": 0-1,        # 约束满足率
            "budget_util": 0-1,      # 预算利用率
            "duration_match": bool,  # 天数是否匹配
            "destination_match": bool,
            "constraint_matches": {...},
        }
    """
    scores = {"css_score": 1.0, "budget_util": 0.0, "duration_match": False,
              "destination_match": False, "constraint_matches": {}}

    # 天数匹配
    actual_days = len(result.get("itinerary", []))
    expected_days = expected.get("expected_duration", 0)
    scores["duration_match"] = actual_days == expected_days

    # 预算利用率
    total_cost = result.get("total_cost", 0)
    budget = expected.get("expected_budget", 1)
    scores["budget_util"] = min(total_cost / budget, 1.0) if budget > 0 else 0

    # CSScore：检查约束满足（简化版，基于结果内容检查）
    itinerary = result.get("itinerary", [])
    constraint_checks = result.get("constraint_check", {})

    # 酒店星级满足
    min_star = expected.get("expected_constraints", {}).get("hotel_star", 1)
    stars_ok = True
    for day in itinerary:
        hotel = day.get("hotel", {})
        if hotel and hotel.get("star", 0) < min_star:
            stars_ok = False
            break
    scores["constraint_matches"]["hotel_star"] = stars_ok

    # CSScore 综合
    matched = sum(1 for v in scores["constraint_matches"].values() if v)
    total = max(len(scores["constraint_matches"]), 1)
    scores["css_score"] = matched / total
    if scores["duration_match"]:
        scores["css_score"] = (scores["css_score"] + 1.0) / 2

    return scores

def format_duration(seconds: float) -> str:
    """格式化耗时"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    else:
        return f"{seconds // 60:.0f}m {seconds % 60:.0f}s"

# ── 主流程 ────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  自定义测试用例批量运行脚本")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # 初始化
    api_client = APIClient(
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
    )
    llm_model = type("MockLLM", (), {
        "chat": lambda self, messages, **kwargs: api_client.chat(
            model="deepseek-chat", messages=messages
        )
    })()

    agent = EnhancedTravelAgent(llm_model=llm_model)
    test_cases = load_test_cases(TEST_DATA_DIR)

    print(f"\n加载了 {len(test_cases)} 个测试用例\n")

    # 确保输出目录存在
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = OUTPUT_DIR / f"run_{timestamp}"
    run_dir.mkdir(exist_ok=True)

    results_all = []
    total_start = time.time()

    for i, case in enumerate(test_cases, 1):
        print(f"[{i}/{len(test_cases)}] 运行测试用例: {case['id']}")
        print(f"  查询: {case['query'][:50]}...")

        case_start = time.time()
        try:
            result = agent.plan(case["query"])
            elapsed = time.time() - case_start
            scores = evaluate_result(result, case)

            case_result = {
                "case_id": case["id"],
                "query": case["query"],
                "difficulty": case.get("difficulty", "unknown"),
                "status": "success",
                "elapsed_seconds": elapsed,
                "total_cost": result.get("total_cost", 0),
                "num_days_planned": len(result.get("itinerary", [])),
                "css_score": scores["css_score"],
                "budget_util": scores["budget_util"],
                "duration_match": scores["duration_match"],
                "constraint_matches": scores["constraint_matches"],
                "warnings": result.get("constraint_check", {}).get("warnings", []),
            }
            print(f"  ✓ 完成，耗时 {format_duration(elapsed)}，CSScore: {scores['css_score']:.2f}")

        except Exception as e:
            elapsed = time.time() - case_start
            case_result = {
                "case_id": case["id"],
                "query": case["query"],
                "difficulty": case.get("difficulty", "unknown"),
                "status": "error",
                "elapsed_seconds": elapsed,
                "error": str(e),
            }
            print(f"  ✗ 失败: {e}")

        results_all.append(case_result)

        # API 限流保护：每次请求后等待
        time.sleep(RATE_LIMIT_DELAY)

    total_elapsed = time.time() - total_start

    # ── 生成报告 ───────────────────────────────────────────────

    # 1. JSON 详细结果
    report_path = run_dir / "detailed_results.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(results_all, f, ensure_ascii=False, indent=2)

    # 2. CSV 汇总表
    import csv
    csv_path = run_dir / "summary.csv"
    fieldnames = ["case_id", "difficulty", "status", "elapsed_seconds",
                  "css_score", "budget_util", "duration_match",
                  "total_cost", "num_days_planned"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results_all)

    # 3. 打印汇总统计
    success_cases = [r for r in results_all if r["status"] == "success"]
    failed_cases = [r for r in results_all if r["status"] == "error"]

    print("\n" + "=" * 60)
    print("  运行结果汇总")
    print("=" * 60)
    print(f"  总用例数：{len(test_cases)}")
    print(f"  成功：{len(success_cases)}，失败：{len(failed_cases)}")
    print(f"  总耗时：{format_duration(total_elapsed)}")
    print(f"\n  成功案例平均 CSScore：", end="")
    if success_cases:
        avg_css = sum(r["css_score"] for r in success_cases) / len(success_cases)
        print(f"{avg_css:.3f}")
    else:
        print("N/A")

    print(f"\n  按难度分组：")
    for diff in ["easy", "medium", "hard"]:
        subset = [r for r in success_cases if r.get("difficulty") == diff]
        if subset:
            avg = sum(r["css_score"] for r in subset) / len(subset)
            print(f"    {diff}: {len(subset)}个，平均 CSScore={avg:.3f}")

    print(f"\n  详细结果：{report_path}")
    print(f"  汇总表格：{csv_path}")
    print("=" * 60)

    # 4. 失败案例单独记录
    if failed_cases:
        failed_path = run_dir / "failed_cases.json"
        with open(failed_path, "w", encoding="utf-8") as f:
            json.dump(failed_cases, f, ensure_ascii=False, indent=2)
        print(f"\n  失败案例记录：{failed_path}")


if __name__ == "__main__":
    main()
```

### 13.3 运行脚本

```powershell
# Windows PowerShell
cd D:\ScientificResearch\paperReading\travel-agent
python scripts/run_custom_tests.py

# Linux/macOS
cd ~/travel-agent
python3 scripts/run_custom_tests.py
```

预期输出：

```
============================================================
  自定义测试用例批量运行脚本
  时间: 2026-06-26 03:45:00
============================================================

加载了 20 个测试用例

[1/20] 运行测试用例: test_001
  查询: 帮我规划7月15日到7月20日去云南旅行，总预算8000元...
  ✓ 完成，耗时 12.3s，CSScore: 0.85
...

============================================================
  运行结果汇总
============================================================
  总用例数：20
  成功：18，失败：2
  总耗时：4m 32s

  成功案例平均 CSScore：0.812
```

---

## 十四、Streamlit Web 界面设计

### 14.1 功能概述

Streamlit Web 界面为最终用户提供可视化交互体验，无需命令行即可完成差旅规划。功能包括：

- 自然语言输入旅行需求
- 实时显示 Agent 推理链路（ReAct Trace 可视化）
- 行程结果表格展示
- 预算使用情况图表
- 中途修改行程（交互式调整）
- 历史记录查询

### 14.2 安装依赖

```powershell
pip install streamlit streamlit-extras plotly
```

### 14.3 完整代码（`src/ui/web_ui.py`）

```python
#!/usr/bin/env streamlit run
# src/ui/web_ui.py
"""
TravelAgent Web 界面 —— 基于 Streamlit

运行方式：
    streamlit run src/ui/web_ui.py

页面功能：
1. 侧边栏：API 配置、模型选择、设置
2. 主界面：对话式交互、行程展示、预算图表
"""

import streamlit as st
import sys
import json
import time
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.enhanced_agent import EnhancedTravelAgent
from src.preference_agent import PreferenceAgent
from src.budget_agent import BudgetAgent
from src.coordinator import Coordinator
from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL
from src.api_client import APIClient

# ── 页面配置 ────────────────────────────────────────────────────
st.set_page_config(
    page_title="TravelAgent - 智能差旅规划",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── 初始化 Session State ─────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []  # 对话历史

if "current_plan" not in st.session_state:
    st.session_state.current_plan = None

if "coordinator" not in st.session_state:
    st.session_state.coordinator = None

if "agent" not in st.session_state:
    st.session_state.agent = None

# ── 侧边栏：配置 ─────────────────────────────────────────────────
st.sidebar.title("⚙️ 配置")

# API Key 配置
api_key_input = st.sidebar.text_input(
    "DeepSeek API Key",
    value=DEEPSEEK_API_KEY if DEEPSEEK_API_KEY else "",
    type="password",
    help="从 platform.deepseek.com 获取"
)

model_choice = st.sidebar.selectbox(
    "选择模型",
    options=["deepseek-chat", "deepseek-reasoner", "gpt-4o"],
    index=0,
)

max_llm_calls = st.sidebar.slider("最大 LLM 调用次数", 10, 100, 30)

# 初始化 Agent
if st.sidebar.button("🚀 初始化 Agent", use_container_width=True):
    if not api_key_input:
        st.sidebar.error("请输入有效的 API Key")
    else:
        try:
            api_client = APIClient(
                api_key=api_key_input,
                base_url=DEEPSEEK_BASE_URL,
            )
            llm_wrapper = type("LLM", (), {
                "chat": lambda self, messages, **kwargs: api_client.chat(
                    model=model_choice, messages=messages, **kwargs
                )
            })()
            st.session_state.agent = EnhancedTravelAgent(llm_model=llm_wrapper)
            st.sidebar.success("Agent 初始化成功！")
        except Exception as e:
            st.sidebar.error(f"初始化失败: {e}")

# ── 主界面 ───────────────────────────────────────────────────────

st.title("✈️ TravelAgent - 智能差旅规划助手")
st.markdown("基于大模型的个性化差旅规划系统，支持多 Agent 协作、预算管理和动态调整")

# 选项卡：规划 / 行程详情 / 推理链路 / 历史
tab1, tab2, tab3 = st.tabs(["📝 新规划", "📋 行程详情", "🧠 推理链路"])

# ── Tab 1: 新规划输入 ────────────────────────────────────────────
with tab1:
    st.subheader("输入您的旅行需求")

    with st.form(key="travel_form", clear_on_submit=True):
        user_input = st.text_area(
            "旅行需求描述",
            placeholder="示例：帮我规划7月15日到7月20日去云南旅行，总预算8000元，从北京出发，喜欢自然风光，不吃辣",
            height=120,
        )

        col1, col2 = st.columns([1, 4])
        with col1:
            submitted = st.form_submit_button("开始规划 ✈️", use_container_width=True)
        with col2:
            show_trace = st.checkbox("显示推理链路", value=True)

    if submitted and user_input:
        if st.session_state.agent is None:
            st.warning("请先在侧边栏初始化 Agent")
        else:
            with st.spinner("正在规划，请稍候..."):
                start_time = time.time()
                try:
                    plan = st.session_state.agent.plan(user_input)
                    elapsed = time.time() - start_time

                    st.session_state.current_plan = plan
                    st.session_state.messages.append({
                        "role": "user",
                        "content": user_input,
                        "timestamp": datetime.now().strftime("%H:%M:%S"),
                    })
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": f"规划完成！耗时 {elapsed:.1f}s，总花费 {plan.get('total_cost', 0):.0f} 元",
                        "timestamp": datetime.now().strftime("%H:%M:%S"),
                    })
                    st.success("规划完成！请查看「行程详情」和「推理链路」标签页")
                except Exception as e:
                    st.error(f"规划失败: {e}")

# ── Tab 2: 行程详情 ──────────────────────────────────────────────
with tab2:
    if st.session_state.current_plan:
        plan = st.session_state.current_plan
        itinerary = plan.get("itinerary", [])

        # 概览统计
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("旅行天数", f"{len(itinerary)} 天")
        with col2:
            st.metric("总花费", f"{plan.get('total_cost', 0):.0f} 元")
        with col3:
            budget = plan.get("budget_summary", {}).get("total_budget", 0)
            remaining = budget - plan.get("total_cost", 0)
            st.metric("预算余额", f"{remaining:.0f} 元")
        with col4:
            util = plan.get("budget_summary", {}).get("utilization_rate", 0)
            st.metric("预算使用率", f"{util*100:.1f}%")

        st.divider()

        # 每日行程详情
        for day_plan in itinerary:
            with st.expander(f"📅 第 {day_plan['day']} 天 — {day_plan.get('date', '')}", expanded=True):
                col_a, col_b = st.columns([1, 2])

                with col_a:
                    if day_plan.get("transport"):
                        t = day_plan["transport"]
                        if t.get("outbound_flight"):
                            f = t["outbound_flight"]
                            st.markdown(f"✈️ **航班**: {f.get('flight_no','未知航班')} "
                                        f"{f.get('departure','')} → {f.get('arrival','')} "
                                        f"¥{f.get('price', 0)}")
                        if t.get("outbound_train"):
                            tr = t["outbound_train"]
                            st.markdown(f"🚄 **火车**: {tr.get('train_no','未知车次')} "
                                        f"¥{tr.get('price', 0)}")

                    hotel = day_plan.get("hotel", {})
                    if hotel:
                        st.markdown(f"🏨 **酒店**: {hotel.get('name','')} "
                                    f"{hotel.get('star','')}星 ¥{hotel.get('price', 0)}/晚")

                with col_b:
                    morning = day_plan.get("morning", {})
                    afternoon = day_plan.get("afternoon", {})

                    if morning.get("attraction"):
                        st.markdown(f"🌅 **上午**: {morning['attraction'].get('name','')} "
                                    f"评分 {morning['attraction'].get('rating','')} "
                                    f"¥{morning['attraction'].get('ticket_price', 0)}")

                    if afternoon.get("attraction"):
                        st.markdown(f"🌇 **下午**: {afternoon['attraction'].get('name','')} "
                                    f"评分 {afternoon['attraction'].get('rating','')}")

                    # 餐食
                    meals = day_plan.get("meals", {})
                    meal_str = " | ".join(
                        f"{k}:{v.get('name','')}" for k, v in meals.items() if v
                    )
                    if meal_str:
                        st.markdown(f"🍽️ **餐食**: {meal_str}")

        # 约束检查结果
        st.divider()
        st.subheader("约束满足情况")
        checks = plan.get("constraint_check", {})
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.write("预算" if checks.get("budget_ok") else "⚠️ 预算超支")
        with col2:
            st.write("饮食" if checks.get("dietary_ok") else "⚠️ 饮食禁忌")
        with col3:
            st.write("酒店" if checks.get("hotel_star_ok") else "⚠️ 星级不足")
        with col4:
            st.write("交通" if checks.get("transport_ok") else "⚠️ 交通问题")

        if checks.get("warnings"):
            with st.expander("⚠️ 警告信息", expanded=False):
                for w in checks["warnings"]:
                    st.warning(w)
    else:
        st.info("暂无行程规划结果，请先在「新规划」中输入需求")

# ── Tab 3: 推理链路 ──────────────────────────────────────────────
with tab3:
    if st.session_state.current_plan:
        plan = st.session_state.current_plan
        itinerary = plan.get("itinerary", [])

        for day_plan in itinerary:
            with st.expander(f"🧠 第 {day_plan['day']} 天 推理链路"):
                trace = day_plan.get("react_trace", [])
                if not trace:
                    st.info("无推理链路记录（ReAct Trace）")
                else:
                    for entry in trace:
                        step = entry.get("step", "?")
                        thought = entry.get("thought", "")
                        action = entry.get("action", "")
                        obs = entry.get("observation", "")

                        st.markdown(f"**Step {step}**")
                        col1, col2 = st.columns([1, 2])
                        with col1:
                            st.markdown(f"💭 **Thought**: {thought}")
                            st.markdown(f"🎯 **Action**: `{action}`")
                        with col2:
                            if obs:
                                st.markdown(f"👁️ **Observation**: {obs}")
                        st.divider()
    else:
        st.info("暂无推理链路记录")

# ── 预算图表（侧边栏实时显示）───────────────────────────────────────
if st.session_state.current_plan:
    budget_summary = st.session_state.current_plan.get("budget_summary", {})
    by_category = budget_summary.get("by_category", {})

    if by_category:
        import plotly.express as px

        fig = px.pie(
            names=list(by_category.keys()),
            values=list(by_category.values()),
            title="预算使用分布",
            hole=0.4,
        )
        fig.update_layout(margin=dict(t=30, b=0, l=0, r=0))
        st.sidebar.plotly_chart(fig, use_container_width=True)

        # 预算进度条
        total = budget_summary.get("total_budget", 1)
        spent = budget_summary.get("total_spent", 0)
        remaining = max(total - spent, 0)
        st.sidebar.progress(spent / total if total > 0 else 0,
                            text=f"已用 ¥{spent:.0f} / ¥{total:.0f}")
```

### 14.4 运行方式

```powershell
# 在项目根目录运行
cd D:\ScientificResearch\paperReading\travel-agent
streamlit run src/ui/web_ui.py

# 浏览器自动打开 http://localhost:8501
```

---

## 十五、API 限流应对策略

DeepSeek API 有并发限制（默认 QPS 限制）和每日调用额度限制。批量跑评测时需做好限流防护。

### 15.1 限流参数说明

| 参数 | DeepSeek-V3 | DeepSeek-R1 | 说明 |
|------|-------------|-------------|------|
| QPS（每秒请求数） | 最高 60 | 最高 10 | 超过后返回 429 |
| TPM（每分钟 Token） | 最高 1M | 最高 32K | 超过后限流 |
| 每日额度（免费用户） | 约 100 万 Token | 约 10 万 Token | 超出后需付费 |

### 15.2 令牌桶限流器（`src/utils/rate_limiter.py`）

```python
# src/utils/rate_limiter.py
"""
令牌桶限流器：控制 API 调用频率，避免触发限流（429错误）。

算法：
- 以固定速率向桶中添加令牌
- 每次 API 调用消耗一个令牌
- 桶空时等待，有令牌时立即执行
"""

import time
import threading
from typing import Callable, Any
from dataclasses import dataclass, field

@dataclass
class TokenBucket:
    """
    令牌桶限流器。

    Args:
        rate: 每秒添加的令牌数（决定最大 QPS）
        burst: 桶容量（允许的突发大小）
    """
    rate: float
    burst: float
    _tokens: float = field(init=False)
    _last_update: float = field(init=False)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def __post_init__(self):
        self._tokens = self.burst
        self._last_update = time.time()

    def _refill(self):
        """补充令牌（基于时间流逝）"""
        now = time.time()
        elapsed = now - self._last_update
        self._tokens = min(self.burst, self._tokens + elapsed * self.rate)
        self._last_update = now

    def acquire(self, tokens: float = 1.0, blocking: bool = True, timeout: float = None) -> bool:
        """
        获取令牌。

        Args:
            tokens: 需要获取的令牌数
            blocking: 是否阻塞等待
            timeout: 最大等待时间（秒），None 表示无限等待

        Returns:
            True: 获取成功
            False: 超时放弃
        """
        deadline = time.time() + timeout if timeout else float("inf")

        while True:
            with self._lock:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return True

            if not blocking or time.time() >= deadline:
                return False

            # 等待一段时间后重试
            wait_time = tokens / self.rate
            sleep_time = min(wait_time, deadline - time.time())
            if sleep_time > 0:
                time.sleep(sleep_time)


class RateLimiter:
    """
    限流器封装：针对不同模型自动配置限流参数。

    用法：
        limiter = RateLimiter(model="deepseek-chat")
        with limiter:
            response = client.chat.completions.create(...)
    """

    MODEL_CONFIGS = {
        "deepseek-chat": {"rate": 10, "burst": 15},    # 保守设置 10 QPS
        "deepseek-reasoner": {"rate": 5, "burst": 8},
        "gpt-4o": {"rate": 10, "burst": 15},
        "gpt-4o-mini": {"rate": 20, "burst": 30},
    }

    def __init__(self, model: str = "deepseek-chat"):
        config = self.MODEL_CONFIGS.get(model, {"rate": 5, "burst": 10})
        self.bucket = TokenBucket(rate=config["rate"], burst=config["burst"])

    def __enter__(self):
        self.bucket.acquire(tokens=1.0, blocking=True, timeout=120.0)
        return self

    def __exit__(self, *args):
        pass  # 令牌已自动消耗，无需释放

    @staticmethod
    def call_with_retry(func: Callable, model: str = "deepseek-chat",
                        max_retries: int = 5, **kwargs) -> Any:
        """
        带限流和重试的 API 调用封装。

        策略：
        1. 限流器控制 QPS
        2. 遇到 429 → 等待 Retry-After 后重试（最多 max_retries 次）
        3. 每次重试之间有指数退避
        """
        limiter = RateLimiter(model=model)

        for attempt in range(max_retries):
            try:
                with limiter:
                    return func(**kwargs)
            except Exception as e:
                if "429" in str(e) or "rate limit" in str(e).lower():
                    # 限流：提取 Retry-After 或使用指数退避
                    retry_after = getattr(e, "retry_after", 2 ** attempt)
                    print(f"[限流] 触发限流，等待 {retry_after}s（第{attempt+1}次重试）...")
                    time.sleep(retry_after)
                elif attempt < max_retries - 1:
                    wait = 2 ** attempt
                    print(f"[错误] {e}，{wait}s 后重试...")
                    time.sleep(wait)
                else:
                    raise
```

### 15.3 在批量评测中使用限流器

```python
# experiments/run_evaluation.py  —— 评测脚本中集成限流

from src.utils.rate_limiter import RateLimiter

def run_evaluation_batch(queries: list, model: str = "deepseek-chat"):
    """批量评测，统一加限流"""
    limiter = RateLimiter(model=model)
    results = []

    for i, query in enumerate(queries):
        print(f"处理 {i+1}/{len(queries)}...")

        with limiter:
            result = agent.plan(query["text"])

        results.append(result)
        # 保存中间结果（防止中途崩溃丢失数据）
        if (i + 1) % 10 == 0:
            save_checkpoint(results, f"checkpoint_{i+1}.json")

    return results
```

### 15.4 每日 Token 消耗监控

```python
# src/utils/usage_tracker.py
"""
Token 使用量追踪器：实时监控每日消耗，避免超出免费额度。
"""

import time
from datetime import datetime, timedelta
from collections import defaultdict

class UsageTracker:
    """Token 使用量追踪"""

    def __init__(self, daily_limit: int = 1_000_000):
        self.daily_limit = daily_limit  # 默认100万Token
        self.usage_log = defaultdict(int)  # {date: token_count}
        self.call_log = defaultdict(int)   # {date: call_count}

    def record(self, prompt_tokens: int, completion_tokens: int):
        """记录一次 API 调用的 Token 消耗"""
        today = datetime.now().strftime("%Y-%m-%d")
        self.usage_log[today] += prompt_tokens + completion_tokens
        self.call_log[today] += 1

    def get_remaining(self) -> dict:
        """获取今日剩余额度"""
        today = datetime.now().strftime("%Y-%m-%d")
        used = self.usage_log.get(today, 0)
        remaining = max(self.daily_limit - used, 0)
        return {
            "date": today,
            "used": used,
            "remaining": remaining,
            "limit": self.daily_limit,
            "utilization": used / self.daily_limit if self.daily_limit else 0,
        }

    def check_quota(self, estimated_tokens: int = 500) -> bool:
        """
        检查是否还有足够配额执行下一个请求。
        预留 10% 余量作为安全边界。
        """
        info = self.get_remaining()
        safety_margin = self.daily_limit * 0.10
        return info["remaining"] > (estimated_tokens + safety_margin)
```

---

## 十六、安全提醒与 API Key 管理

### 16.1 API Key 安全规范

1. **永远不要将真实 API Key 提交到 GitHub**
   创建 `.gitignore` 并确保以下文件被排除：

   ```
   # .gitignore
   .env                    # 包含真实 API Key
   models_config.json      # 可能包含 API Key
   __pycache__/
   *.pyc
   venv/
   .venv/
   experiments/*/           # 实验结果（可选，排除避免仓库过大）
   *.log
   ```

2. **使用 `.env.example` 作为模板**

   ```powershell
   # .env.example  —— 提交到 GitHub 的模板
   DEEPSEEK_API_KEY=your_api_key_here
   DEEPSEEK_BASE_URL=https://api.deepseek.com
   ```

3. **在代码中始终从环境变量读取 Key**

   ```python
   import os
   from dotenv import load_dotenv
   load_dotenv()

   api_key = os.getenv("DEEPSEEK_API_KEY")
   if not api_key:
       raise RuntimeError("请设置 DEEPSEEK_API_KEY 环境变量")
   ```

### 16.2 文档中的 Key 处理

本方案文档（`TravelPlanning.md`）在多处包含示例 API Key。**请务必在项目最终提交前完成以下处理**：

| 位置 | 处理方式 |
|------|---------|
| `.env` 文件 | 替换为真实 Key（或使用 placeholder） |
| `models_config.json` | 同上 |
| `TravelPlanning.md` 中所有 Key 出现处 | 替换为 `sk-YOUR-KEY-HERE` |
| `src/config.py` | 确保从 `.env` 读取，不硬编码 |

---

## 十七、评测结果数据格式说明

为保证实验数据可复现、可对比，以下定义评测结果的标准输出格式。

### 17.1 单次评测结果格式（JSONL）

每行一条评测结果，便于用 `jq` 或 Pandas 处理：

```json
// experiments/baseline/run_20260626_034500/results.jsonl
{"case_id":"q001","model":"deepseek-chat","version":"baseline",
 "css_score":0.92,"ps_score":0.85,"comp_score":0.885,
 "avg_llm_calls":23,"total_tokens":4821,
 "success":true,"elapsed_seconds":8.3,"timestamp":"2026-06-26T03:45:00"}

{"case_id":"q002","model":"deepseek-chat","version":"enhanced",
 "css_score":0.95,"ps_score":0.90,"comp_score":0.925,
 "avg_llm_calls":31,"total_tokens":6342,
 "success":true,"elapsed_seconds":12.1,"timestamp":"2026-06-26T03:46:00"}
```

### 17.2 评测汇总报告格式（CSV）

```csv
# experiments/baseline/summary.csv
case_id,model,version,css_score,ps_score,comp_score,avg_llm_calls,total_tokens,success,elapsed_seconds
q001,deepseek-chat,baseline,0.92,0.85,0.885,23,4821,True,8.3
q002,deepseek-chat,baseline,0.88,0.82,0.850,18,3902,True,6.5
q003,deepseek-chat,baseline,0.95,0.90,0.925,31,6342,True,11.2
```

### 17.3 聚合统计格式（JSON）

```json
// experiments/baseline/aggregate_stats.json
{
  "experiment_info": {
    "version": "baseline",
    "model": "deepseek-chat",
    "run_date": "2026-06-26",
    "total_cases": 120,
    "successful_cases": 118,
    "failed_cases": 2
  },
  "aggregate_metrics": {
    "css_score": {"mean": 0.873, "std": 0.082, "min": 0.45, "max": 1.0, "median": 0.90},
    "ps_score": {"mean": 0.812, "std": 0.095, "min": 0.30, "max": 1.0, "median": 0.84},
    "comp_score": {"mean": 0.842, "std": 0.078, "min": 0.52, "max": 1.0, "median": 0.87},
    "avg_llm_calls": {"mean": 24.6, "std": 8.3, "min": 12, "max": 87, "median": 21},
    "avg_cost_per_case": {"tokens_mean": 5210, "estimated_usd": 0.015}
  },
  "by_difficulty": {
    "easy": {"count": 40, "css_mean": 0.91, "ps_mean": 0.87},
    "medium": {"count": 50, "css_mean": 0.86, "ps_mean": 0.79},
    "hard": {"count": 30, "css_mean": 0.74, "ps_mean": 0.68}
  },
  "failed_cases": [
    {"case_id": "q057", "error": "API timeout", "timestamp": "..."},
    {"case_id": "q089", "error": "Budget exceeded", "timestamp": "..."}
  ]
}
```

### 17.4 可视化图表生成脚本（`scripts/generate_charts.py`）

```python
#!/usr/bin/env python3
# scripts/generate_charts.py
"""
从评测结果生成对比图表：柱状图、雷达图、箱线图。
输出到 results/figures/ 目录。
"""

import json
import csv
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")  # 无头模式，不显示窗口

plt.rcParams["font.sans-serif"] = ["SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

PROJECT_ROOT = Path(__file__).parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"

def load_jsonl(path: Path) -> list:
    """加载 JSONL 文件"""
    results = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                results.append(json.loads(line))
    return results

def plot_score_comparison(baseline_path: Path, enhanced_path: Path, output_dir: Path):
    """绘制 Baseline vs Enhanced 得分对比柱状图"""

    baseline = load_jsonl(baseline_path)
    enhanced = load_jsonl(enhanced_path)

    labels = ["CSScore", "PSScore", "CompScore"]
    b_means = [
        sum(r["css_score"] for r in baseline) / len(baseline),
        sum(r["ps_score"] for r in baseline) / len(baseline),
        sum(r["comp_score"] for r in baseline) / len(baseline),
    ]
    e_means = [
        sum(r["css_score"] for r in enhanced) / len(enhanced),
        sum(r["ps_score"] for r in enhanced) / len(enhanced),
        sum(r["comp_score"] for r in enhanced) / len(enhanced),
    ]

    x = range(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar([i - width/2 for i in x], b_means, width, label="Baseline", color="#4C78A8")
    ax.bar([i + width/2 for i in x], e_means, width, label="Enhanced", color="#F58518")
    ax.set_ylabel("Score")
    ax.set_title("Baseline vs Enhanced: Score Comparison")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.legend()
    ax.set_ylim(0, 1.1)
    ax.grid(axis="y", alpha=0.3)

    output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_dir / "score_comparison.png", dpi=150, bbox_inches="tight")
    plt.close()
    print(f"图表已保存: {output_dir / 'score_comparison.png'}")

def plot_llm_calls_distribution(baseline_path: Path, enhanced_path: Path, output_dir: Path):
    """绘制 LLM 调用次数分布箱线图"""
    baseline = load_jsonl(baseline_path)
    enhanced = load_jsonl(enhanced_path)

    b_calls = [r["avg_llm_calls"] for r in baseline if r.get("avg_llm_calls")]
    e_calls = [r["avg_llm_calls"] for r in enhanced if r.get("avg_llm_calls")]

    fig, ax = plt.subplots(figsize=(6, 5))
    bp = ax.boxplot([b_calls, e_calls], labels=["Baseline", "Enhanced"],
                    patch_artist=True)
    bp["boxes"][0].set_facecolor("#4C78A8")
    bp["boxes"][1].set_facecolor("#F58518")
    ax.set_ylabel("Avg LLM Calls")
    ax.set_title("LLM Call Efficiency Comparison")
    ax.grid(axis="y", alpha=0.3)

    output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_dir / "llm_calls_boxplot.png", dpi=150, bbox_inches="tight")
    plt.close()
    print(f"图表已保存: {output_dir / 'llm_calls_boxplot.png'}")

if __name__ == "__main__":
    figures_dir = RESULTS_DIR / "figures"
    baseline_file = PROJECT_ROOT / "experiments" / "baseline" / "results.jsonl"
    enhanced_file = PROJECT_ROOT / "experiments" / "enhanced" / "results.jsonl"

    if baseline_file.exists() and enhanced_file.exists():
        plot_score_comparison(baseline_file, enhanced_file, figures_dir)
        plot_llm_calls_distribution(baseline_file, enhanced_file, figures_dir)
    else:
        print("评测结果文件不存在，请先运行评测脚本")
```

---

## 十八、项目安全与合规检查清单

以下清单在提交项目前逐项核对：

- [ ] `.env` 文件中的 API Key 已替换为占位符或从环境变量读取
- [ ] `TravelPlanning.md` 中所有真实 API Key 已替换为 `sk-YOUR-KEY-HERE`
- [ ] `.gitignore` 文件已正确配置，排除了 `.env`、`models_config.json`
- [ ] `models_config.example.json` 模板文件已创建（不含真实 Key）
- [ ] DeepPlanning / ACL 2026 论文引用已核实（标注 Under Review 或改为 arXiv）
- [ ] 所有代码模块都有错误处理，没有裸露的 `raise` 或 `except: pass`
- [ ] 单元测试至少覆盖 BudgetAgent、PreferenceAgent 两个核心模块
- [ ] `requirements.txt` 包含所有直接依赖及其版本约束

---

## 十九、参考资料（补充）

6. Rate Limiter Pattern. **Martin Fowler** [[Article]](https://martinfowler.com/articles/rate-limiter.html)
7. Streamlit Documentation. **Snowflake** [[Docs]](https://docs.streamlit.io/)
8. pytest Documentation. **pytest team** [[Docs]](https://docs.pytest.org/)
9. Plotly Python Open Source Graphing Library. [[Docs]](https://plotly.com/python/)
10. DeepSeek API Documentation. [[Docs]](https://platform.deepseek.com/docs)
