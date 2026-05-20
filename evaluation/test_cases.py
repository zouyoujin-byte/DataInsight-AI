# evaluation/test_cases.py — 评测用例集

"""
评测用例设计原则：
1. 覆盖不同难度：简单查询、聚合分析、多步推理
2. 覆盖不同 Agent 路径：纯分析、分析+可视化、全流程
3. 每个用例有明确的验证标准（关键词 / 数值范围）
4. 分组便于对比不同维度的表现
"""

# 每个用例的结构：
# - id: 唯一标识
# - question: 用户问题
# - filename: 使用的 CSV 文件
# - category: 分类（用于分组统计）
# - expected_keywords: 输出中应包含的关键词（至少命中一个算通过）
# - expected_all_keywords: 输出中应全部包含的关键词（可选，全部命中才算通过）
# - expect_chart: 是否期望生成图表
# - difficulty: easy / medium / hard

TEST_CASES = [
    # ═══════════════════════════════════
    # 简单查询（单步聚合）
    # ═══════════════════════════════════
    {
        "id": "simple_01",
        "question": "一共有多少条订单数据？",
        "filename": "sales_data.csv",
        "category": "simple_query",
        "expected_keywords": ["200"],
        "expect_chart": False,
        "difficulty": "easy",
    },
    {
        "id": "simple_02",
        "question": "数据中有哪些城市？",
        "filename": "sales_data.csv",
        "category": "simple_query",
        "expected_keywords": ["北京", "上海", "广州", "深圳"],
        "expect_chart": False,
        "difficulty": "easy",
    },
    {
        "id": "simple_03",
        "question": "总销售额是多少？",
        "filename": "sales_data.csv",
        "category": "simple_query",
        "expected_keywords": ["销售额"],
        "expect_chart": False,
        "difficulty": "easy",
    },
    # === PLACEHOLDER_MORE_CASES ===
    {
        "id": "simple_04",
        "question": "平均每笔订单的销售额是多少？",
        "filename": "sales_data.csv",
        "category": "simple_query",
        "expected_keywords": ["平均"],
        "expect_chart": False,
        "difficulty": "easy",
    },
    {
        "id": "simple_05",
        "question": "员工数据中有多少人在职？",
        "filename": "employee_data.csv",
        "category": "simple_query",
        "expected_keywords": ["在职"],
        "expect_chart": False,
        "difficulty": "easy",
    },

    # ═══════════════════════════════════
    # 分组聚合分析
    # ═══════════════════════════════════
    {
        "id": "agg_01",
        "question": "哪个城市的总销售额最高？",
        "filename": "sales_data.csv",
        "category": "aggregation",
        "expected_keywords": ["最高", "销售额"],
        "expect_chart": False,
        "difficulty": "easy",
    },
    {
        "id": "agg_02",
        "question": "各品类的销售额分别是多少？按从高到低排列",
        "filename": "sales_data.csv",
        "category": "aggregation",
        "expected_all_keywords": ["电子产品", "服装"],
        "expected_keywords": ["电子产品", "服装", "食品", "家居", "图书"],
        "expect_chart": False,
        "difficulty": "medium",
    },
    {
        "id": "agg_03",
        "question": "各部门的平均月薪是多少？",
        "filename": "employee_data.csv",
        "category": "aggregation",
        "expected_keywords": ["技术部", "市场部", "平均"],
        "expect_chart": False,
        "difficulty": "easy",
    },
    {
        "id": "agg_04",
        "question": "VIP客户和非VIP客户的平均消费金额对比",
        "filename": "sales_data.csv",
        "category": "aggregation",
        "expected_keywords": ["VIP", "平均"],
        "expect_chart": False,
        "difficulty": "medium",
    },
    # === PLACEHOLDER_VIZ_CASES ===

    # ═══════════════════════════════════
    # 可视化请求
    # ═══════════════════════════════════
    {
        "id": "viz_01",
        "question": "画一个各城市销售额的柱状图",
        "filename": "sales_data.csv",
        "category": "visualization",
        "expected_keywords": ["城市", "销售"],
        "expect_chart": True,
        "difficulty": "easy",
    },
    {
        "id": "viz_02",
        "question": "用饼图展示各品类的销售额占比",
        "filename": "sales_data.csv",
        "category": "visualization",
        "expected_keywords": ["品类"],
        "expect_chart": True,
        "difficulty": "medium",
    },
    {
        "id": "viz_03",
        "question": "画一个各部门人数的柱状图",
        "filename": "employee_data.csv",
        "category": "visualization",
        "expected_keywords": ["部门"],
        "expect_chart": True,
        "difficulty": "easy",
    },

    # ═══════════════════════════════════
    # 复杂分析（多步推理）
    # ═══════════════════════════════════
    {
        "id": "complex_01",
        "question": "哪个品类在哪个城市卖得最好？给出具体数据",
        "filename": "sales_data.csv",
        "category": "complex",
        "expected_keywords": ["品类", "城市"],
        "expect_chart": False,
        "difficulty": "hard",
    },
    {
        "id": "complex_02",
        "question": "高级和专家职级的员工，哪个部门的绩效评分最高？",
        "filename": "employee_data.csv",
        "category": "complex",
        "expected_keywords": ["绩效", "部门"],
        "expect_chart": False,
        "difficulty": "hard",
    },
    {
        "id": "complex_03",
        "question": "分析VIP客户的消费特征，和非VIP有什么区别？",
        "filename": "sales_data.csv",
        "category": "complex",
        "expected_keywords": ["VIP"],
        "expect_chart": False,
        "difficulty": "hard",
    },

    # ═══════════════════════════════════
    # 全流程（分析 + 可视化 + 报告）
    # ═══════════════════════════════════
    {
        "id": "full_01",
        "question": "帮我全面分析这份销售数据，生成完整报告",
        "filename": "sales_data.csv",
        "category": "full_pipeline",
        "expected_keywords": ["分析", "报告"],
        "expect_chart": True,
        "difficulty": "hard",
    },
    {
        "id": "full_02",
        "question": "分析各城市的销售表现，画图并给出建议",
        "filename": "sales_data.csv",
        "category": "full_pipeline",
        "expected_keywords": ["城市", "销售"],
        "expect_chart": True,
        "difficulty": "hard",
    },
]
