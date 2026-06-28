"""
根据 DeepPlanning 论文 schema 生成旅行规划数据库 CSV 文件。
Schema 来源：论文 Table 5 - Travel Planning Environment Databases (CSV Files)
"""
import csv
import random
import os
from datetime import date, timedelta, datetime

DB_DIR = "/mnt/data2/home/chenyu/TravelPlanningAgent/benchmark/deepplanning/travelplanning/database"
os.makedirs(DB_DIR, exist_ok=True)

random.seed(42)


# ===== 辅助函数 =====
def _city_lat(city):
    lat_map = {"北京": 39.904, "上海": 31.230, "广州": 23.129, "成都": 30.572, "昆明": 25.040,
               "大理": 25.606, "丽江": 26.872, "杭州": 30.274, "西安": 34.341, "重庆": 29.563,
               "拉萨": 29.650, "黄山": 29.714, "凤凰": 27.947, "张家界": 29.117, "厦门": 24.479,
               "哈尔滨": 45.803, "三亚": 18.252, "南京": 32.060, "武汉": 30.592, "长沙": 28.228}
    return lat_map.get(city, 30.0 + (hash(city) % 100) * 0.1)


def _city_lon(city):
    lon_map = {"北京": 116.407, "上海": 121.473, "广州": 113.264, "成都": 104.066, "昆明": 102.712,
               "大理": 100.267, "丽江": 100.233, "杭州": 120.155, "西安": 108.940, "重庆": 106.551,
               "拉萨": 91.117, "黄山": 118.338, "凤凰": 109.600, "张家界": 110.479, "厦门": 118.089,
               "哈尔滨": 126.634, "三亚": 109.511, "南京": 118.796, "武汉": 114.305, "长沙": 112.938}
    return lon_map.get(city, 120.0 + (hash(city) % 100) * 0.1)


def _geo_dist(origin, dest):
    lat1, lon1 = _city_lat(origin), _city_lon(origin)
    lat2, lon2 = _city_lat(dest), _city_lon(dest)
    return abs(lat1 - lat2) * 111 + abs(lon1 - lon2) * 111


def _flight_price(origin, dest):
    return int(_geo_dist(origin, dest) * 0.9 + 300)


def _flight_duration(origin, dest):
    return int(_geo_dist(origin, dest) / 750 * 60 + 45)


def _train_price(origin, dest):
    return int(_geo_dist(origin, dest) * 0.35)


def _train_duration(origin, dest, train_type):
    dist = _geo_dist(origin, dest)
    speed = {"G": 280, "D": 220, "Z": 150, "K": 100}
    return int(dist / speed.get(train_type, 120) * 60 + 15)


def _gen_flight_no(airline, idx):
    prefixes = {"中国国际航空": "CA", "中国东方航空": "MU", "中国南方航空": "CZ",
                "厦门航空": "MF", "四川航空": "3U", "海南航空": "HU", "深圳航空": "ZH", "山东航空": "SC"}
    return f"{prefixes.get(airline, 'CA')}{random.randint(100, 9999)}"


def _add_minutes(dt_str, minutes):
    dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S") + timedelta(minutes=minutes)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


# ===== 主数据 =====
CITIES = ["北京", "上海", "广州", "成都", "昆明", "大理", "丽江", "杭州", "西安", "重庆", "拉萨", "黄山", "凤凰", "张家界", "厦门", "哈尔滨", "三亚", "南京", "武汉", "长沙"]

AIRPORTS = {
    "北京": ("PEK", "北京首都国际机场"), "上海": ("PVG", "上海浦东国际机场"),
    "广州": ("CAN", "广州白云国际机场"), "成都": ("CTU", "成都双流国际机场"),
    "昆明": ("KMG", "昆明长水国际机场"), "大理": ("DLU", "大理荒草坝机场"),
    "丽江": ("LJG", "丽江三义机场"), "杭州": ("HGH", "杭州萧山国际机场"),
    "西安": ("XIY", "西安咸阳国际机场"), "重庆": ("CKG", "重庆江北国际机场"),
    "拉萨": ("LXA", "拉萨贡嘎国际机场"), "黄山": ("TXN", "黄山屯溪国际机场"),
    "凤凰": ("JGS", "凤凰古城机场"), "张家界": ("DYG", "张家界荷花国际机场"),
    "厦门": ("XMN", "厦门高崎国际机场"), "哈尔滨": ("HRB", "哈尔滨太平国际机场"),
    "三亚": ("SYX", "三亚凤凰国际机场"), "南京": ("NKG", "南京禄口国际机场"),
    "武汉": ("WUH", "武汉天河国际机场"), "长沙": ("CSX", "长沙黄花国际机场"),
}

AIRLINES = ["中国国际航空", "中国东方航空", "中国南方航空", "厦门航空", "四川航空", "海南航空", "深圳航空", "山东航空"]
AIRCRAFT_TYPES = ["320", "320NEO", "737", "737MAX", "787", "A359", "C909"]
AIRCRAFT_SIZES = ["Large Aircraft", "Medium Aircraft", "Small Aircraft"]
SEAT_STATUSES = ["Sufficient", "Sufficient", "Sufficient", "Limited", "Sold Out"]
DISTRICTS = ["市中心", "景区附近", "火车站旁", "机场附近", "商业区", "大学城附近"]
FACILITIES = [
    ["WiFi", "停车场", "早餐", "健身房"],
    ["WiFi", "停车场", "早餐"],
    ["WiFi", "早餐"],
    ["WiFi", "停车场"],
    ["WiFi", "商务中心", "会议室"],
    ["WiFi", "游泳池", "健身房", "早餐"],
    ["停车场", "早餐"],
]
CUISINES = ["川菜", "粤菜", "湘菜", "鲁菜", "苏菜", "浙菜", "闽菜", "徽菜", "火锅", "烧烤", "西餐", "日料", "韩国料理", "海鲜", "素食", "小吃", "家常菜", "云南菜"]
OPEN_HOURS = ["09:00-21:00", "10:00-22:00", "11:00-22:30", "08:00-20:00", "10:30-21:30"]

ATTRACTION_TEMPLATES = {
    "北京": [
        ("故宫博物院", "Historical", "明清皇宫", 60, "08:30", "17:00"),
        ("八达岭长城", "Natural", "万里长城", 45, "07:00", "18:00"),
        ("颐和园", "Historical", "皇家园林", 30, "06:30", "20:00"),
        ("天坛公园", "Historical", "祭祀建筑", 15, "06:00", "21:00"),
        ("圆明园遗址", "Historical", "遗址公园", 10, "07:00", "19:00"),
        ("天安门广场", "Historical", "政治中心", 0, "05:00", "22:00"),
        ("北海公园", "Recreational", "皇家园林", 10, "06:00", "21:00"),
        ("鸟巢", "Modern", "体育场馆", 80, "09:00", "21:00"),
        ("798艺术区", "Cultural", "艺术区", 0, "09:00", "19:00"),
        ("雍和宫", "Religious", "藏传佛教", 25, "09:00", "17:00"),
    ],
    "上海": [
        ("外滩", "Modern", "万国建筑", 0, "00:00", "23:59"),
        ("东方明珠", "Modern", "城市地标", 180, "09:00", "21:00"),
        ("豫园", "Historical", "古典园林", 40, "09:00", "16:45"),
        ("上海迪士尼度假区", "Recreational", "主题乐园", 475, "08:30", "21:30"),
        ("田子坊", "Cultural", "里弄文化", 0, "10:00", "23:00"),
        ("上海博物馆", "Cultural", "博物馆", 0, "09:00", "17:00"),
        ("南京路步行街", "Modern", "商业街", 0, "00:00", "23:59"),
        ("朱家角古镇", "Historical", "江南古镇", 20, "08:30", "17:00"),
        ("上海野生动物园", "Natural", "动物园", 165, "08:00", "17:00"),
        ("新天地", "Modern", "历史街区", 0, "00:00", "23:59"),
    ],
    "成都": [
        ("大熊猫繁育研究基地", "Natural", "大熊猫", 55, "07:30", "18:00"),
        ("宽窄巷子", "Cultural", "老成都", 0, "00:00", "23:59"),
        ("武侯祠", "Historical", "三国圣地", 50, "08:00", "20:00"),
        ("锦里古街", "Cultural", "古街", 0, "00:00", "23:59"),
        ("都江堰景区", "Historical", "水利工程", 90, "08:00", "18:00"),
        ("青城山", "Natural", "道教名山", 60, "08:00", "18:00"),
        ("杜甫草堂", "Historical", "文化遗址", 50, "08:00", "18:30"),
        ("春熙路", "Modern", "商业街", 0, "00:00", "23:59"),
        ("金沙遗址博物馆", "Cultural", "博物馆", 70, "09:00", "18:00"),
        ("三星堆博物馆", "Cultural", "博物馆", 72, "08:30", "18:00"),
    ],
    "昆明": [
        ("滇池", "Natural", "高原湖泊", 0, "00:00", "23:59"),
        ("石林风景区", "Natural", "喀斯特地貌", 130, "08:00", "18:00"),
        ("云南民族村", "Cultural", "民族风情", 90, "09:00", "17:00"),
        ("翠湖公园", "Recreational", "城市公园", 0, "06:00", "23:00"),
        ("金马碧鸡坊", "Historical", "历史建筑", 0, "00:00", "23:59"),
        ("大观公园", "Recreational", "园林公园", 20, "07:00", "19:00"),
        ("黑龙潭公园", "Natural", "古园林", 0, "07:30", "20:00"),
        ("昆明动物园", "Natural", "动物园", 20, "08:00", "17:30"),
        ("云南大学", "Cultural", "高等学府", 0, "00:00", "23:59"),
        ("西山龙门", "Natural", "道教石窟", 75, "08:30", "17:30"),
    ],
    "大理": [
        ("洱海", "Natural", "高原湖泊", 0, "00:00", "23:59"),
        ("大理古城", "Historical", "千年古城", 0, "00:00", "23:59"),
        ("苍山", "Natural", "雪峰云海", 40, "08:30", "17:00"),
        ("三塔景区", "Historical", "佛教圣地", 75, "08:00", "18:00"),
        ("双廊古镇", "Cultural", "白族古镇", 0, "00:00", "23:59"),
        ("喜洲古镇", "Cultural", "白族古镇", 0, "00:00", "23:59"),
        ("南诏风情岛", "Natural", "湖心岛", 50, "08:00", "18:00"),
        ("崇圣寺", "Religious", "佛教寺院", 65, "08:00", "18:30"),
        ("花甸坝", "Natural", "高山花卉", 20, "08:00", "17:00"),
        ("周城扎染", "Cultural", "手工艺", 0, "09:00", "18:00"),
    ],
    "丽江": [
        ("丽江古城", "Historical", "世界文化遗产", 0, "00:00", "23:59"),
        ("玉龙雪山", "Natural", "纳西神山", 130, "06:30", "18:00"),
        ("泸沽湖", "Natural", "高原湖泊", 0, "00:00", "23:59"),
        ("束河古镇", "Historical", "茶马古镇", 30, "07:30", "18:30"),
        ("蓝月谷", "Natural", "冰川峡谷", 0, "08:00", "17:00"),
        ("黑龙潭", "Natural", "雪山倒影", 0, "07:00", "19:00"),
        ("拉市海", "Natural", "高原湿地", 30, "08:00", "17:00"),
        ("虎跳峡", "Natural", "峡谷奇观", 65, "08:00", "17:00"),
        ("白沙古镇", "Cultural", "纳西古镇", 0, "00:00", "23:59"),
        ("印象丽江演出", "Cultural", "实景演出", 280, "14:00", "15:30"),
    ],
    "杭州": [
        ("西湖风景名胜区", "Natural", "人间天堂", 0, "00:00", "23:59"),
        ("灵隐寺", "Religious", "禅宗古刹", 75, "06:30", "18:00"),
        ("千岛湖", "Natural", "天下第一秀水", 130, "08:00", "17:00"),
        ("宋城", "Cultural", "主题公园", 310, "09:30", "21:30"),
        ("西溪湿地", "Natural", "城市绿肺", 80, "08:00", "17:30"),
        ("雷峰塔", "Historical", "古塔", 40, "08:00", "20:00"),
        ("断桥残雪", "Natural", "西湖十景", 0, "00:00", "23:59"),
        ("苏堤春晓", "Natural", "西湖长堤", 0, "00:00", "23:59"),
        ("岳王庙", "Historical", "民族英雄", 25, "07:30", "18:00"),
        ("清河坊街", "Cultural", "历史街区", 0, "00:00", "23:59"),
    ],
    "西安": [
        ("秦始皇兵马俑", "Historical", "世界第八奇迹", 120, "08:30", "19:00"),
        ("大雁塔", "Historical", "唐代名塔", 50, "08:00", "17:00"),
        ("西安城墙", "Historical", "古城垣", 54, "08:00", "22:00"),
        ("回民街", "Cultural", "美食街区", 0, "00:00", "23:59"),
        ("大唐芙蓉园", "Cultural", "唐代园林", 120, "09:00", "22:00"),
        ("华清池", "Historical", "皇家温泉", 120, "07:30", "18:00"),
        ("钟楼", "Historical", "古城标志", 30, "08:30", "20:00"),
        ("大明宫遗址公园", "Historical", "遗址公园", 60, "09:00", "18:00"),
        ("永兴坊", "Cultural", "美食街区", 0, "09:00", "23:00"),
        ("碑林博物馆", "Cultural", "书法碑刻", 65, "08:00", "18:00"),
    ],
    "重庆": [
        ("洪崖洞", "Modern", "山城夜景", 0, "00:00", "23:59"),
        ("解放碑", "Modern", "商业中心", 0, "00:00", "23:59"),
        ("武隆天生三桥", "Natural", "喀斯特地貌", 125, "08:00", "16:00"),
        ("长江三峡", "Natural", "峡谷风光", 0, "08:00", "18:00"),
        ("磁器口古镇", "Cultural", "千年古镇", 0, "00:00", "23:59"),
        ("大足石刻", "Cultural", "石雕艺术", 140, "08:30", "18:00"),
        ("鹅岭公园", "Recreational", "城市公园", 0, "07:00", "22:00"),
        ("李子坝轻轨站", "Modern", "网红打卡", 0, "00:00", "23:59"),
        ("重庆动物园", "Natural", "动物园", 30, "09:00", "17:00"),
        ("南山一棵树观景台", "Natural", "夜景观景台", 30, "09:00", "23:00"),
    ],
}


# ========================
# 1. 航班数据库 flights.csv
# ========================
print("生成 flights.csv ...")
with open(f"{DB_DIR}/flights.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow([
        "origin_city", "destination_city", "dep_date",
        "dep_station_code", "dep_station_name", "arr_station_code", "arr_station_name",
        "dep_datetime", "arr_datetime", "duration",
        "flight_no", "airline", "manufacturer",
        "equip_type", "equip_size",
        "seat_class", "seat_status", "price",
        "segment_index", "route_index"
    ])

    route_idx = 1
    for origin in CITIES:
        for dest in CITIES:
            if origin == dest:
                continue
            origin_code, origin_name = AIRPORTS.get(origin, ("UNK", origin))
            dest_code, dest_name = AIRPORTS.get(dest, ("UNK", dest))
            base_price = _flight_price(origin, dest)

            for day_offset in range(30):
                dep_date_str = (date.today() + timedelta(days=day_offset)).strftime("%Y-%m-%d")
                num_flights = random.randint(3, 6)
                for fi in range(num_flights):
                    dep_hour = random.choice([7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21])
                    dep_min = random.choice([0, 15, 30, 45])
                    dep_dt = f"{dep_date_str} {dep_hour:02d}:{dep_min:02d}:00"
                    duration_min = _flight_duration(origin, dest)
                    arr_dt = _add_minutes(dep_dt, duration_min)
                    airline = random.choice(AIRLINES)
                    flight_no = _gen_flight_no(airline, fi)
                    equip = random.choice(AIRCRAFT_TYPES)
                    mfg = "Boeing" if equip.startswith("7") else "Airbus" if equip.startswith("3") else "COMAC"
                    size = random.choice(AIRCRAFT_SIZES)
                    seat_status = random.choice(SEAT_STATUSES)

                    for seat_idx, (seat_cls, seat_pct) in enumerate([
                        ("Economy Class", 1.0), ("Business Class", 1.5), ("First Class", 2.5)
                    ]):
                        price = int(base_price * seat_pct * (1 + random.uniform(-0.1, 0.1)))
                        seat_stat = seat_status if seat_idx == 0 else ("Sufficient" if random.random() > 0.2 else "Limited")
                        w.writerow([
                            origin, dest, dep_date_str,
                            origin_code, origin_name, dest_code, dest_name,
                            dep_dt, arr_dt, duration_min,
                            flight_no, airline, mfg, equip, size,
                            seat_cls, seat_stat, price,
                            seat_idx + 1, route_idx
                        ])
                    route_idx += 1

print(f"  flights.csv 完成，共 {route_idx - 1} 条航线")

# ========================
# 2. 火车数据库 trains.csv
# ========================
print("生成 trains.csv ...")
TRAIN_STATIONS = {c: f"{c}站" for c in CITIES}
with open(f"{DB_DIR}/trains.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow([
        "origin_city", "destination_city", "date",
        "dep_station_name", "arr_station_name",
        "dep_datetime", "arr_datetime", "duration_minutes",
        "train_no", "train_type", "price",
        "seat_type", "seat_status", "route_index"
    ])

    route_idx = 1
    for origin in CITIES:
        for dest in CITIES:
            if origin == dest:
                continue
            base_price = _train_price(origin, dest)
            for day_offset in range(30):
                dep_date_str = (date.today() + timedelta(days=day_offset)).strftime("%Y-%m-%d")
                for type_code in ["G", "D", "Z"]:
                    for fi in range(random.randint(1, 3)):
                        dep_hour = random.choice([6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22])
                        dep_dt = f"{dep_date_str} {dep_hour:02d}:00:00"
                        duration_min = _train_duration(origin, dest, type_code)
                        arr_dt = _add_minutes(dep_dt, duration_min)
                        train_no = f"{type_code}{random.randint(100, 9999):04d}"
                        seat_types = [
                            ("二等座" if type_code in "GD" else "硬座", 1.0),
                            ("一等座" if type_code in "GD" else "硬卧", 1.4),
                            ("商务座" if type_code == "G" else "软卧", 2.0),
                        ]
                        for seat_type, seat_pct in seat_types:
                            price = int(base_price * seat_pct * (1 + random.uniform(-0.1, 0.1)))
                            seat_stat = random.choice(SEAT_STATUSES[:2])
                            w.writerow([
                                origin, dest, dep_date_str,
                                TRAIN_STATIONS[origin], TRAIN_STATIONS[dest],
                                dep_dt, arr_dt, duration_min,
                                train_no, type_code, price, seat_type, seat_stat, route_idx
                            ])
                        route_idx += 1

print(f"  trains.csv 完成，共 {route_idx - 1} 条路线")

# ========================
# 3. 酒店数据库 hotels.csv
# ========================
print("生成 hotels.csv ...")
with open(f"{DB_DIR}/hotels.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow([
        "hotel_id", "hotel_name", "city", "district",
        "star", "address", "price",
        "facilities", "rating",
        "checkin_time", "checkout_time",
        "latitude", "longitude"
    ])

    hotel_id = 1
    for city in CITIES:
        base_price = {"拉萨": 500, "黄山": 400, "丽江": 380, "凤凰": 280, "张家界": 350,
                      "北京": 480, "上海": 520, "广州": 420, "杭州": 450, "成都": 380,
                      "西安": 320, "重庆": 300, "大理": 300, "昆明": 280}.get(city, 300)
        for star in [2, 3, 3, 4, 4, 4, 5, 5]:
            for rep in range(random.randint(2, 4)):
                name = f"{city}{random.choice(['国际', '商务', '度假', '花园', '湖畔', '温泉'])}酒店"
                price = int(base_price * (star / 3.0) * (1 + random.uniform(-0.15, 0.15)))
                facilities = random.choice(FACILITIES)
                lat = _city_lat(city) + random.uniform(-0.03, 0.03)
                lon = _city_lon(city) + random.uniform(-0.03, 0.03)
                w.writerow([
                    f"H{hotel_id:05d}", name, city, random.choice(DISTRICTS),
                    star, f"{city}市某区某路{random.randint(1, 200)}号", price,
                    "|".join(facilities), round(random.uniform(3.5, 5.0), 1),
                    "14:00", "12:00",
                    f"{lat:.6f}", f"{lon:.6f}"
                ])
                hotel_id += 1

print(f"  hotels.csv 完成，共 {hotel_id - 1} 家酒店")

# ========================
# 4. 餐厅数据库 restaurants.csv
# ========================
print("生成 restaurants.csv ...")
with open(f"{DB_DIR}/restaurants.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow([
        "restaurant_id", "restaurant_name", "cuisine", "city", "district",
        "address", "price_per_person", "rating", "opening_hours",
        "latitude", "longitude"
    ])

    rest_id = 1
    for city in CITIES:
        base_price = {"北京": 80, "上海": 85, "广州": 70, "成都": 55, "昆明": 50,
                      "杭州": 75, "西安": 50, "重庆": 45, "拉萨": 65, "大理": 45}.get(city, 55)
        for cuisine in CUISINES:
            for rep in range(random.randint(2, 4)):
                name = f"{city}{random.choice(['味道', '食府', '酒楼', '餐馆', '小馆', '阁', '居', '楼'])}"
                price = int(base_price * random.uniform(0.6, 1.5))
                lat = _city_lat(city) + random.uniform(-0.02, 0.02)
                lon = _city_lon(city) + random.uniform(-0.02, 0.02)
                w.writerow([
                    f"R{rest_id:05d}", name, cuisine, city, random.choice(DISTRICTS),
                    f"{city}市某区某路{random.randint(1, 100)}号",
                    price, round(random.uniform(3.5, 5.0), 1),
                    random.choice(OPEN_HOURS),
                    f"{lat:.6f}", f"{lon:.6f}"
                ])
                rest_id += 1

print(f"  restaurants.csv 完成，共 {rest_id - 1} 家餐厅")

# ========================
# 5. 景点数据库 attractions.csv
# ========================
print("生成 attractions.csv ...")
with open(f"{DB_DIR}/attractions.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow([
        "attraction_id", "name", "city", "district",
        "attraction_type", "description",
        "rating", "popularity",
        "opening_time", "closing_time", "closing_dates",
        "min_visit_hours", "max_visit_hours",
        "ticket_price", "currency",
        "latitude", "longitude"
    ])

    attr_id = 1
    for city, templates in ATTRACTION_TEMPLATES.items():
        for (name, attr_type, desc, price, open_t, close_t) in templates:
            lat = _city_lat(city) + random.uniform(-0.02, 0.02)
            lon = _city_lon(city) + random.uniform(-0.02, 0.02)
            min_h = random.randint(2, 3)
            max_h = min_h + random.randint(1, 3)
            w.writerow([
                f"A{attr_id:05d}", name, city, random.choice(DISTRICTS),
                attr_type, desc,
                round(random.uniform(4.0, 4.9), 1),
                random.randint(3000, 15000),
                open_t, close_t, "",
                min_h, max_h,
                price, "CNY",
                f"{lat:.6f}", f"{lon:.6f}"
            ])
            attr_id += 1

    for city in CITIES:
        if city in ATTRACTION_TEMPLATES:
            continue
        for i in range(8):
            name = f"{city}{random.choice(['风景区', '公园', '博物馆', '古镇', '寺庙', '广场'])}"
            attr_type = random.choice(["Natural", "Historical", "Cultural", "Recreational"])
            price = random.choice([0, 20, 30, 50, 60, 80])
            lat = _city_lat(city) + random.uniform(-0.02, 0.02)
            lon = _city_lon(city) + random.uniform(-0.02, 0.02)
            w.writerow([
                f"A{attr_id:05d}", name, city, random.choice(DISTRICTS),
                attr_type, f"{city}著名景点",
                round(random.uniform(3.8, 4.8), 1),
                random.randint(2000, 10000),
                "08:00", "17:30", "",
                2, 4, price, "CNY",
                f"{lat:.6f}", f"{lon:.6f}"
            ])
            attr_id += 1

print(f"  attractions.csv 完成，共 {attr_id - 1} 个景点")

# ========================
# 6. 位置数据库 location_db.csv
# ========================
print("生成 location_db.csv ...")
with open(f"{DB_DIR}/location_db.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["poi_name", "latitude", "longitude", "poi_type"])
    for city in CITIES:
        lat, lon = _city_lat(city), _city_lon(city)
        w.writerow([city, f"{lat:.6f}", f"{lon:.6f}", "city"])
        w.writerow([f"{city}市中心", f"{lat+0.01:.6f}", f"{lon+0.01:.6f}", "landmark"])
        w.writerow([f"{city}火车站", f"{lat-0.01:.6f}", f"{lon+0.005:.6f}", "transport"])
        w.writerow([f"{city}机场", f"{lat+0.02:.6f}", f"{lon-0.01:.6f}", "transport"])

    for city, templates in ATTRACTION_TEMPLATES.items():
        lat, lon = _city_lat(city), _city_lon(city)
        for (name, *_) in templates[:5]:
            w.writerow([name, f"{lat + random.uniform(-0.02, 0.02):.6f}",
                         f"{lon + random.uniform(-0.02, 0.02):.6f}", "attraction"])

print("  location_db.csv 完成")

# ========================
# 7. 餐厅位置数据库 restaurant_location.csv
# ========================
print("生成 restaurant_location.csv ...")
with open(f"{DB_DIR}/restaurant_location.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["poi_name", "latitude", "longitude", "poi_type"])
    with open(f"{DB_DIR}/restaurants.csv", "r", encoding="utf-8") as rf:
        for row in csv.DictReader(rf):
            w.writerow([row["restaurant_name"], row["latitude"], row["longitude"], "restaurant"])

print("  restaurant_location.csv 完成")

# ========================
print("\n=== 所有数据库文件生成完毕 ===")
for fname in ["flights.csv", "trains.csv", "hotels.csv", "restaurants.csv", "attractions.csv", "location_db.csv", "restaurant_location.csv"]:
    fpath = os.path.join(DB_DIR, fname)
    if os.path.exists(fpath):
        size = os.path.getsize(fpath)
        count = sum(1 for _ in open(fpath, encoding="utf-8")) - 1
        print(f"  {fname}: {count} 行, {size // 1024} KB")
