# safe_exec.py — 安全代码执行沙箱
"""
Agent 生成的 Python 代码在这里安全执行

安全措施：
1. 禁止导入危险模块（os, subprocess, socket...）
2. 限制执行时间（超时自动终止）
3. 限制输出长度
4. 只暴露 pandas 和 matplotlib 等安全对象
5. try-except 捕获所有异常，不会崩溃
"""

import ast
import traceback
from io import StringIO
from contextlib import redirect_stdout, redirect_stderr
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import MAX_EXECUTION_TIME, MAX_OUTPUT_LENGTH, FORBIDDEN_IMPORTS


class CodeExecutionError(Exception):
    """代码执行错误"""
    pass


class SafeExecutor:
    """
    安全代码执行器

    用法：
        executor = SafeExecutor(df=df)  # 传入 pandas DataFrame
        result = executor.execute("print(df.describe())")
        # result = {"success": True, "output": "...", "error": None}
    """

    def __init__(self, **kwargs):
        # 基础安全环境
        self.base_globals = {
            "__builtins__": self._get_safe_builtins(),
        }
        # 添加传入的变量（如 df）
        self.base_globals.update(kwargs)

    def _get_safe_builtins(self) -> dict:
        """返回受限的内置函数（去掉 exec, eval, open 等）"""
        import builtins
        safe = {}
        allowed = [
            "abs", "all", "any", "bool", "dict", "divmod", "enumerate",
            "filter", "float", "format", "frozenset", "hash", "hex",
            "int", "isinstance", "issubclass", "iter", "len", "list",
            "map", "max", "min", "next", "oct", "ord", "pow", "print",
            "range", "repr", "reversed", "round", "set", "slice",
            "sorted", "str", "sum", "tuple", "type", "zip",
            "True", "False", "None", "Exception", "ValueError",
            "TypeError", "KeyError", "IndexError", "AttributeError",
            "RuntimeError", "StopIteration",
        ]
        for name in allowed:
            if hasattr(builtins, name):
                safe[name] = getattr(builtins, name)
        return safe

    def _check_code_safety(self, code: str) -> None:
        """检查代码安全性：禁止导入危险模块"""
        tree = ast.parse(code)

        for node in ast.walk(tree):
            # 检查 import 语句
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module_name = alias.name.split(".")[0]
                    if module_name in FORBIDDEN_IMPORTS:
                        raise CodeExecutionError(
                            f"禁止导入模块: {module_name}"
                        )

            # 检查 from ... import 语句
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    module_name = node.module.split(".")[0]
                    if module_name in FORBIDDEN_IMPORTS:
                        raise CodeExecutionError(
                            f"禁止导入模块: {module_name}"
                        )

            # 检查 __import__ 调用
            elif isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id == "__import__":
                    raise CodeExecutionError("禁止使用 __import__")

    def execute(self, code: str, timeout: int = MAX_EXECUTION_TIME) -> dict:
        """
        安全执行代码，返回执行结果

        Returns:
            {
                "success": bool,
                "output": str,      # stdout 输出
                "error": str|None,  # 错误信息
                "figures": list,    # 生成的图表信息
            }
        """
        # 1. 安全检查
        try:
            self._check_code_safety(code)
        except CodeExecutionError as e:
            return {"success": False, "output": "", "error": str(e), "figures": []}

        # 2. 准备执行环境
        import pandas as pd
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np

        exec_globals = self.base_globals.copy()
        exec_globals.update({
            "pd": pd,
            "plt": plt,
            "np": np,
        })

        # 3. 在线程中执行代码（支持超时）
        stdout = StringIO()
        stderr = StringIO()
        figures_before = set(plt.get_fignums())

        def _run():
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exec(code, exec_globals)

        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(_run)
                future.result(timeout=timeout)

            output = stdout.getvalue()
            if len(output) > MAX_OUTPUT_LENGTH:
                output = output[:MAX_OUTPUT_LENGTH] + f"\n... (截断至 {MAX_OUTPUT_LENGTH} 字符)"

            # 4. 检查是否生成了新图表
            figures_after = set(plt.get_fignums())
            new_figures = figures_after - figures_before
            figure_info = []

            for fig_num in new_figures:
                fig = plt.figure(fig_num)
                figure_info.append({
                    "fig_num": fig_num,
                    "title": fig._suptitle.get_text() if fig._suptitle else "",
                    "num_axes": len(fig.axes),
                })

            return {
                "success": True,
                "output": output,
                "error": stderr.getvalue() or None,
                "figures": figure_info,
            }

        except FuturesTimeoutError:
            return {
                "success": False,
                "output": stdout.getvalue(),
                "error": f"代码执行超时（超过 {timeout} 秒）",
                "figures": [],
            }

        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            return {
                "success": False,
                "output": stdout.getvalue(),
                "error": error_msg,
                "figures": [],
            }

        finally:
            plt.close("all")
