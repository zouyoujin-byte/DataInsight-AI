# create_sample_data.py — 生成测试用的示例 CSV 数据

import pandas as pd
import numpy as np
from pathlib import Path
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import UPLOAD_DIR

np.random.seed(42)

# ─── 示例1：电商销售数据 ───

cities = ["北京", "上海", "广州", "深圳", "成都", "杭州", "武汉", "南京"]
categories = ["电子产品", "服装", "食品", "家居", "图书"]
products = {
    "电子产品": ["手机", "平板", "耳机", "笔记本"],
    "服装": ["T恤", "外套", "裤子", "运动鞋"],
    "食品": ["零食", "饮料", "水果", "牛奶"],
    "家居": ["台灯", "抱枕", "收纳盒", "花瓶"],
    "图书": ["小说", "教材", "漫画", "传记"],
}

rows = []
for _ in range(200):
    category = np.random.choice(categories)
    product = np.random.choice(products[category])
    city = np.random.choice(cities)
    price = round(np.random.uniform(10, 2000), 2)
    quantity = np.random.randint(1, 20)
    month = np.random.randint(1, 13)
    rating = round(np.random.uniform(3.0, 5.0), 1)

    rows.append({
        "订单ID": f"ORD-{np.random.randint(10000, 99999)}",
        "城市": city,
        "品类": category,
        "商品": product,
        "单价": price,
        "数量": quantity,
        "销售额": round(price * quantity, 2),
        "月份": month,
        "评分": rating,
        "是否VIP": np.random.choice(["是", "否"], p=[0.3, 0.7]),
    })

df_sales = pd.DataFrame(rows)
df_sales.to_csv(UPLOAD_DIR / "sales_data.csv", index=False, encoding="utf-8-sig")
print(f"[OK] sales_data.csv: {len(df_sales)} rows")


# ─── 示例2：员工数据 ───

departments = ["技术部", "市场部", "财务部", "人事部", "运营部"]
levels = ["初级", "中级", "高级", "专家"]

rows2 = []
for i in range(100):
    dept = np.random.choice(departments)
    level = np.random.choice(levels)
    years = np.random.randint(0, 20)
    base_salary = {"初级": 8000, "中级": 15000, "高级": 25000, "专家": 40000}[level]
    salary = base_salary + years * 1000 + np.random.randint(-2000, 2000)
    performance = round(np.random.uniform(60, 100), 1)

    rows2.append({
        "员工ID": f"E{i+1001}",
        "部门": dept,
        "职级": level,
        "工作年限": years,
        "月薪": salary,
        "绩效评分": performance,
        "是否在职": np.random.choice(["在职", "离职"], p=[0.85, 0.15]),
    })

df_employee = pd.DataFrame(rows2)
df_employee.to_csv(UPLOAD_DIR / "employee_data.csv", index=False, encoding="utf-8-sig")
print(f"[OK] employee_data.csv: {len(df_employee)} rows")


# --- preview ---
print(f"\n--- sales_data.csv ---")
print(df_sales.head(3).to_string())
print(f"\n--- employee_data.csv ---")
print(df_employee.head(3).to_string())
print(f"\nFiles in: {UPLOAD_DIR}")
