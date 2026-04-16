MOCK_TRAVEL_DB = {
    "北京": {
        "pois": [
            {"name": "故宫", "type": "history", "ticket": 60},
            {"name": "天安门广场", "type": "landmark", "ticket": 0},
            {"name": "颐和园", "type": "park", "ticket": 30},
            {"name": "八达岭长城", "type": "history", "ticket": 40},
            {"name": "南锣鼓巷", "type": "culture", "ticket": 0},
        ],
        "foods": ["北京烤鸭", "铜锅涮肉", "炸酱面", "豆汁"],
        "hotels": {
            "low": "7天酒店（经济型）",
            "medium": "全季酒店（舒适型）",
            "high": "瑰丽酒店（高端型）",
        },
        "weather": "未来几天北京天气晴到多云，白天较舒适，早晚略凉，适合步行和景点游览。",
        "transport_daily": 35,
        "food_daily_per_person": 120,
    },
    "上海": {
        "pois": [
            {"name": "外滩", "type": "landmark", "ticket": 0},
            {"name": "豫园", "type": "culture", "ticket": 40},
            {"name": "东方明珠", "type": "landmark", "ticket": 180},
            {"name": "上海博物馆", "type": "museum", "ticket": 0},
            {"name": "迪士尼乐园", "type": "themepark", "ticket": 499},
        ],
        "foods": ["生煎包", "小笼包", "本帮菜", "蟹粉面"],
        "hotels": {
            "low": "如家酒店（经济型）",
            "medium": "桔子酒店（舒适型）",
            "high": "浦东香格里拉（高端型）",
        },
        "weather": "未来几天上海可能有阵雨，建议随身携带雨具，室内外行程搭配安排更合适。",
        "transport_daily": 40,
        "food_daily_per_person": 130,
    },
    "杭州": {
        "pois": [
            {"name": "西湖", "type": "park", "ticket": 0},
            {"name": "灵隐寺", "type": "culture", "ticket": 75},
            {"name": "西溪湿地", "type": "park", "ticket": 80},
            {"name": "河坊街", "type": "culture", "ticket": 0},
            {"name": "雷峰塔", "type": "landmark", "ticket": 40},
        ],
        "foods": ["东坡肉", "龙井虾仁", "片儿川", "葱包烩"],
        "hotels": {
            "low": "汉庭酒店（经济型）",
            "medium": "亚朵酒店（舒适型）",
            "high": "君悦酒店（高端型）",
        },
        "weather": "杭州未来几天气温适中，西湖周边适合慢节奏游览，建议安排半天以上步行行程。",
        "transport_daily": 30,
        "food_daily_per_person": 110,
    },
}