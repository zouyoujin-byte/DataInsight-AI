# chart_tools.py — 图表生成工具

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import json
from pathlib import Path
from datetime import datetime

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import OUTPUT_DIR

# 中文字体支持
plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def save_chart(filename: str = None) -> str:
    """
    保存当前 matplotlib 图表到文件
    返回保存的文件名
    """
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"chart_{timestamp}.png"

    filepath = OUTPUT_DIR / filename
    plt.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close("all")
    return filename


def generate_chart_code(
    chart_type: str,
    df_columns: list,
    x_col: str,
    y_col: str = None,
    title: str = "",
    color: str = None,
) -> str:
    """
    根据图表类型生成 matplotlib 代码模板
    
    这不是直接执行，而是返回代码字符串，交给 SafeExecutor 执行
    """
    color_str = f', color="{color}"' if color else ""

    # 默认标题
    default_titles = {
        "bar": f'{y_col} by {x_col}' if y_col else f'{x_col}',
        "line": f'{y_col} over {x_col}' if y_col else f'{x_col}',
        "scatter": f'{y_col} vs {x_col}' if y_col else f'{x_col}',
        "pie": f'Distribution of {x_col}',
        "hist": f'Distribution of {x_col}',
    }
    title = title or default_titles.get(chart_type, title)

    # 基础代码模板
    base_template = """plt.figure(figsize=(10, 6))
{plot_func}
plt.title("{title}")
{x_label}
{y_label}
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(save_path, dpi=150, bbox_inches="tight")
plt.close("all")"""

    # 根据类型选择绑图函数
    plot_funcs = {
        'bar': f'plt.bar(df["{x_col}"], df["{y_col}"]{color_str})',
        'line': f'plt.plot(df["{x_col}"], df["{y_col}"]{color_str}, marker="o")',
        'scatter': f'plt.scatter(df["{x_col}"], df["{y_col}"]{color_str}, alpha=0.6)',
    }

    if chart_type == "bar" and y_col:
        plot_func = plot_funcs['bar']
    elif chart_type == "line" and y_col:
        plot_func = plot_funcs['line']
    elif chart_type == "scatter" and y_col:
        plot_func = plot_funcs['scatter']
    elif chart_type == "pie":
        return f"""plt.figure(figsize=(8, 8))
counts = df["{x_col}"].value_counts()
plt.pie(counts.values, labels=counts.index, autopct="%1.1f%%")
plt.title("{title}")
plt.tight_layout()
plt.savefig(save_path, dpi=150, bbox_inches="tight")
plt.close("all")"""
    elif chart_type == "hist":
        return f"""plt.figure(figsize=(10, 6))
plt.hist(df["{x_col}"], bins=30{color_str}, edgecolor="black")
plt.title("{title}")
plt.xlabel("{x_col}")
plt.ylabel("Frequency")
plt.tight_layout()
plt.savefig(save_path, dpi=150, bbox_inches="tight")
plt.close("all")"""
    else:
        plot_func = plot_funcs.get('bar', f'plt.bar(df["{x_col}"], df["{y_col}"])')

    x_label = f'plt.xlabel("{x_col}")' if x_col else ''
    y_label = f'plt.ylabel("{y_col}")' if y_col else ''

    return base_template.format(
        plot_func=plot_func,
        title=title,
        x_label=x_label,
        y_label=y_label,
    )
