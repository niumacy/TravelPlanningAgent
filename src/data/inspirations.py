"""灵感推荐数据（v4 新增）。

12 个精选目的地灵感卡片，覆盖不同主题：
- 海滨度假 / 山水风光 / 文化古迹 / 美食之旅 / 城市探索 / 户外冒险

每个灵感包含：
- 标题 / 简介 / 标签 / 推荐时长 / 季节
- 用户点击后自动生成需求文本
"""

from __future__ import annotations


INSPIRATIONS: list[dict] = [
    {
        "icon": "🏖",
        "title": "三亚·阳光海岛",
        "tag": "海滨度假",
        "season": "10月-3月",
        "duration": "5 天",
        "budget": "¥8000-15000",
        "image": "https://images.unsplash.com/photo-1559666126-84f389727b9a?w=400&q=70",
        "highlights": ["亚龙湾", "天涯海角", "蜈支洲岛", "南山寺"],
        "request": (
            "想去三亚玩 5 天，2 个人，总预算 12000，"
            "从北京出发，希望有阳光沙滩和海上项目，"
            "酒店要海景房 4 星以上"
        ),
    },
    {
        "icon": "🏯",
        "title": "京都·古寺禅意",
        "tag": "文化古迹",
        "season": "3月-5月, 10月-11月",
        "duration": "5 天",
        "budget": "¥12000-20000",
        "image": "https://images.unsplash.com/photo-1493997181344-712f2f19d87a?w=400&q=70",
        "highlights": ["清水寺", "岚山", "伏见稻荷", "金阁寺"],
        "request": (
            "11 月想去日本京都玩 5 天，2 人，从上海出发，"
            "总预算 15000，以文化古迹为主（清水寺/岚山/伏见稻荷），"
            "酒店 4 星以上"
        ),
    },
    {
        "icon": "🍜",
        "title": "成都·巴适生活",
        "tag": "美食之旅",
        "season": "全年",
        "duration": "3 天",
        "budget": "¥3000-5000",
        "image": "assets/inspirations/chengdu.png",
        "highlights": ["火锅", "串串", "宽窄巷子", "大熊猫基地"],
        "request": (
            "成都 3 天 2 人美食之旅，从北京出发，预算 4000，"
            "想天天吃火锅串串川菜，酒店 3 星以上即可，"
            "想去大熊猫繁育基地"
        ),
    },
    {
        "icon": "🏔",
        "title": "丽江·雪山秘境",
        "tag": "山水风光",
        "season": "3月-5月, 9月-11月",
        "duration": "6 天",
        "budget": "¥6000-10000",
        "image": "https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?w=400&q=70",
        "highlights": ["玉龙雪山", "束河古镇", "拉市海", "蓝月谷"],
        "request": (
            "想去丽江玩 6 天，2 人，从广州出发，预算 8000，"
            "喜欢自然风光和古城氛围，希望去玉龙雪山，"
            "酒店要有当地特色客栈 4 星"
        ),
    },
    {
        "icon": "🗼",
        "title": "巴黎·浪漫之都",
        "tag": "城市探索",
        "season": "4月-6月, 9月-10月",
        "duration": "7 天",
        "budget": "¥25000-40000",
        "image": "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=400&q=70",
        "highlights": ["埃菲尔铁塔", "卢浮宫", "凯旋门", "塞纳河"],
        "request": (
            "巴黎 7 天深度游，2 人，从北京出发，预算 30000，"
            "想参观卢浮宫、埃菲尔铁塔、凡尔赛宫，"
            "酒店 4 星以上靠近市中心"
        ),
    },
    {
        "icon": "🏝",
        "title": "马尔代夫·蜜月天堂",
        "tag": "海滨度假",
        "season": "11月-4月",
        "duration": "6 天",
        "budget": "¥30000-50000",
        "image": "https://images.unsplash.com/photo-1514282401047-d79a71a590e8?w=400&q=70",
        "highlights": ["水屋别墅", "浮潜", "日落巡航", "沙滩晚餐"],
        "request": (
            "马尔代夫蜜月 6 天，2 人，从上海出发，预算 40000，"
            "想要水屋别墅含早餐，浮潜和沙滩活动要丰富"
        ),
    },
    {
        "icon": "🏛",
        "title": "西安·盛世长安",
        "tag": "文化古迹",
        "season": "3月-5月, 9月-11月",
        "duration": "4 天",
        "budget": "¥4000-7000",
        "image": "assets/inspirations/xian.png",
        "highlights": ["兵马俑", "大唐不夜城", "华清宫", "回民街"],
        "request": (
            "西安 4 天历史文化之旅，2 人，从上海出发，预算 5000，"
            "想看兵马俑和大唐不夜城，尝回民街美食，"
            "酒店 4 星近钟楼"
        ),
    },
    {
        "icon": "🛕",
        "title": "曼谷·微笑之国",
        "tag": "美食之旅",
        "season": "11月-2月",
        "duration": "5 天",
        "budget": "¥6000-10000",
        "image": "https://images.unsplash.com/photo-1508009603885-50cf7c579365?w=400&q=70",
        "highlights": ["大皇宫", "湄南河", "水上市场", "考山路"],
        "request": (
            "曼谷 5 天 4 夜自由行，2 人，从广州出发，预算 8000，"
            "想去大皇宫和湄南河，体验泰式按摩，"
            "酒店 4 星市中心"
        ),
    },
    {
        "icon": "⛰",
        "title": "张家界·阿凡达",
        "tag": "山水风光",
        "season": "4月-10月",
        "duration": "4 天",
        "budget": "¥3500-6000",
        "image": "assets/inspirations/zhangjiajie.png",
        "highlights": ["国家森林公园", "天门山", "玻璃栈道", "凤凰古城"],
        "request": (
            "张家界 4 天 3 夜，2 人，从北京出发，预算 5000，"
            "想看阿凡达取景地和天门山玻璃栈道，"
            "酒店 3 星以上即可"
        ),
    },
    {
        "icon": "🗽",
        "title": "纽约·都市盛宴",
        "tag": "城市探索",
        "season": "4月-6月, 9月-11月",
        "duration": "7 天",
        "budget": "¥30000-50000",
        "image": "https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9?w=400&q=70",
        "highlights": ["自由女神", "时代广场", "中央公园", "大都会博物馆"],
        "request": (
            "纽约 7 天深度游，2 人，从北京出发，预算 40000，"
            "自由女神、时代广场、中央公园必去，"
            "酒店曼哈顿 4 星"
        ),
    },
    {
        "icon": "🏞",
        "title": "桂林·山水甲天下",
        "tag": "山水风光",
        "season": "4月-10月",
        "duration": "4 天",
        "budget": "¥3000-5000",
        "image": "https://images.unsplash.com/photo-1537531383496-f4749b8032cf?w=400&q=70",
        "highlights": ["漓江", "阳朔", "象鼻山", "遇龙河"],
        "request": (
            "桂林阳朔 4 天 3 夜，2 人，从深圳出发，预算 4000，"
            "想坐竹筏游漓江，骑行十里画廊，"
            "酒店阳朔民宿"
        ),
    },
    {
        "icon": "🎒",
        "title": "新疆·西域秘境",
        "tag": "户外冒险",
        "season": "6月-10月",
        "duration": "8 天",
        "budget": "¥12000-18000",
        "image": "https://images.unsplash.com/photo-1565967511849-76a60a516170?w=400&q=70",
        "highlights": ["喀纳斯", "禾木村", "天山天池", "魔鬼城"],
        "request": (
            "新疆北疆 8 天深度游，2 人，从上海出发，预算 15000，"
            "想去喀纳斯、禾木、赛里木湖，"
            "接受自驾/拼车，住宿有特色即可"
        ),
    },
]


def list_inspirations() -> list[dict]:
    return INSPIRATIONS


def filter_by_tag(tag: str) -> list[dict]:
    return [it for it in INSPIRATIONS if it["tag"] == tag]