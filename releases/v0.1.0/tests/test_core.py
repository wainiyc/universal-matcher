# -*- coding: utf-8 -*-
"""核心逻辑自测脚本（不含 GUI），用于验证表头定位与匹配填充。

路径适配：迁移后 core.py 位于 ../src/，这里把 src 加入 sys.path，
保证 `python tests/test_core.py` 在任意工作目录下均可直接运行。
"""
import os
import sys
import tempfile

import pandas as pd

# 迁移适配：将项目 src/ 加入模块搜索路径（原文件与 core.py 同目录）
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import core


def test_find_header_row():
    print("== 测试 find_header_row ==")
    # 第1行标题、第2行空、第3行表头、第4行起数据
    raw = pd.DataFrame([
        ["学生成绩汇总表", None, None, None],
        [None, None, None, None],
        ["学号", "姓名", "性别", "成绩"],
        ["001", "张三", "男", 88],
        ["002", "李四", "女", 92],
    ])
    hr = core.find_header_row(raw)
    assert hr == 2, f"期望表头行 2，实际 {hr}"
    print(f"  表头行号(0基) = {hr}  ✓")


def test_read_table():
    print("== 测试 read_table（表头不在第1行）==")
    tmp = os.path.join(tempfile.gettempdir(), "test_A.xlsx")
    raw = pd.DataFrame([
        ["学生成绩汇总表", None, None, None],
        ["学号", "姓名", "性别", "成绩"],
        ["001", "张三", "男", 88],
        ["002", "李四", "女", 92],
        ["003", "王五", "男", 77],
    ])
    raw.to_excel(tmp, index=False, header=False)
    df, hr = core.read_table(tmp)
    assert hr == 1, f"期望表头行 1，实际 {hr}"
    assert list(df.columns) == ["学号", "姓名", "性别", "成绩"], list(df.columns)
    assert len(df) == 3
    print(f"  表头行号={hr}，列={list(df.columns)}，行数={len(df)}  ✓")


def test_run_matching():
    print("== 测试 run_matching（多匹配键 + 多填入值 + 歧义）==")
    dfA = pd.DataFrame([
        ["001", "张三", "男", 88],
        ["002", "李四", "女", 92],
        ["003", "王五", "男", 77],
        ["004", "赵六", "男", 85],   # 与下一行键重复且值不同（歧义）
        ["004", "赵六", "男", 81],
        ["006", "钱七", "女", 90],   # 键重复但值一致
        ["006", "钱七", "女", 90],
    ], columns=["学号", "姓名", "性别", "成绩"])

    dfB = pd.DataFrame([
        ["002", None, None],      # 唯一命中 -> 成功
        ["003", None, None],      # 成功
        ["999", None, None],      # 无匹配
        ["004", None, None],      # 命中多行但值不同 -> 歧义
        ["006", None, None],      # 命中多行但值一致 -> 成功
        ["", None, None],         # 空键 -> 无匹配
    ], columns=["学号", "姓名", "成绩"])

    groups = [
        {"use": "匹配键", "colA": "学号", "colB": "学号"},
        {"use": "填入值", "colA": "姓名", "colB": "姓名"},
        {"use": "填入值", "colA": "成绩", "colB": "成绩"},
    ]

    result, b_exc, a_exc, stats = core.run_matching(dfA, dfB, groups)

    print("  统计:", stats)
    assert stats["success"] == 3, stats
    assert stats["b_exc"] == 3, stats      # 999无匹配 / 004歧义 / 空键
    assert stats["a_exc"] == 3, stats      # 001、004、005 未被成功使用
    print("  B异常原因:", list(b_exc["异常原因"]))
    print("  A异常原因:", list(a_exc["异常原因"]))

    # 校验填入值
    assert result.loc[0, "姓名"] == "李四"
    assert result.loc[0, "成绩"] == 92
    assert result.loc[4, "姓名"] == "钱七"
    print("  填入值校验 ✓")
    return result, b_exc, a_exc


def test_read_table_keep_empty_columns():
    print("== 测试 待填充表空列表头保留 ==")
    tmp = os.path.join(tempfile.gettempdir(), "test_B_empty.xlsx")
    # 表格B：学号有数据，姓名/成绩两列完全为空（待填充）
    raw = pd.DataFrame([
        ["学号", "姓名", "成绩"],
        ["001", None, None],
        ["002", None, None],
        ["003", None, None],
    ])
    raw.to_excel(tmp, index=False, header=False)
    df, hr = core.read_table(tmp)
    print("  识别列名:", list(df.columns), " 表头行:", hr)
    assert hr == 0, hr
    assert list(df.columns) == ["学号", "姓名", "成绩"], list(df.columns)
    assert len(df) == 3
    print("  空列表头保留 ✓")


def test_end_to_end_fill_empty():
    print("== 测试 端到端：A 回填到 B 的空列 ==")
    tmpA = os.path.join(tempfile.gettempdir(), "test_ete_A.xlsx")
    tmpB = os.path.join(tempfile.gettempdir(), "test_ete_B.xlsx")
    pd.DataFrame([
        ["学号", "姓名", "成绩"],
        ["001", "张三", 88],
        ["002", "李四", 92],
    ]).to_excel(tmpA, index=False, header=False)
    pd.DataFrame([
        ["学号", "姓名", "成绩"],
        ["002", None, None],
        ["001", None, None],
    ]).to_excel(tmpB, index=False, header=False)

    dfA, hrA = core.read_table(tmpA)
    dfB, hrB = core.read_table(tmpB)
    assert list(dfB.columns) == ["学号", "姓名", "成绩"], list(dfB.columns)

    groups = [
        {"use": "匹配键", "colA": "学号", "colB": "学号"},
        {"use": "填入值", "colA": "姓名", "colB": "姓名"},
        {"use": "填入值", "colA": "成绩", "colB": "成绩"},
    ]
    result, b_exc, a_exc, stats = core.run_matching(dfA, dfB, groups)
    assert stats["success"] == 2, stats
    assert result.loc[0, "姓名"] == "李四"
    assert result.loc[0, "成绩"] == 92
    assert result.loc[1, "姓名"] == "张三"
    assert result.loc[1, "成绩"] == 88
    print("  端到端回填 ✓")


def test_fullwidth_normalize():
    print("== 测试 标准化 ==")
    assert core.normalize("１２３") == "123"           # 全角数字
    assert core.normalize("  AB  ") == "AB"            # 去空白
    assert core.normalize("AB　CD") == "AB CD"         # 全角空格
    assert core.normalize(1.0) == "1"                  # 浮点整数
    assert core.normalize(None) == ""
    print("  标准化 ✓")


if __name__ == "__main__":
    test_find_header_row()
    test_read_table()
    test_read_table_keep_empty_columns()
    test_fullwidth_normalize()
    test_run_matching()
    test_end_to_end_fill_empty()
    print("\n全部核心逻辑测试通过 ✓")
