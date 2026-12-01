# -*- coding: utf-8 -*-
"""
核心匹配逻辑（与界面无关，可独立测试）
========================================
- 表头行自动定位  find_header_row()
- 键值标准化      normalize() / full_to_half()
- 读取表格        read_table()
- 匹配 + 填充      run_matching()
- 结果输出        write_output()
"""
import os
import math
from collections import defaultdict

import pandas as pd

# 常见表头关键词，用于表头定位加分
HEADER_KEYWORDS = [
    "姓名", "编号", "代码", "名称", "日期", "金额", "数量", "单位", "备注",
    "学号", "工号", "性别", "年龄", "电话", "手机", "地址", "状态", "类型",
    "类别", "序号", "部门", "班级", "身份证", "订单", "客户", "产品", "规格",
    "id", "name", "code", "date", "amount", "num", "no", "phone",
    "address", "status", "type", "key", "value",
]


def full_to_half(s):
    """全角字符转半角（含全角空格 -> 半角空格）。"""
    out = []
    for ch in s:
        code = ord(ch)
        if code == 0x3000:            # 全角空格
            out.append(" ")
        elif 0xFF01 <= code <= 0xFF5E:  # 全角 ASCII
            out.append(chr(code - 0xFEE0))
        else:
            out.append(ch)
    return "".join(out)


def normalize(v):
    """
    键值比较前的统一标准化：
    1) 转为字符串
    2) 去首尾空白、合并内部连续空白为单个空格
    3) 全角 -> 半角
    4) 浮点整数（如 1.0）归一为整数（"1"）
    5) 空值（None/NaN）归一为空字符串
    """
    if v is None:
        return ""
    if isinstance(v, float):
        if math.isnan(v):
            return ""
        if v.is_integer():
            return str(int(v))
        return str(v)
    s = str(v).strip()
    s = full_to_half(s)
    s = " ".join(s.split())
    return s


def is_blank(v):
    return normalize(v) == ""


def find_header_row(df_raw):
    """
    表头行自动定位。

    规则：在前 1~20 行内，找「非空单元格最多 + 下方有数据」的行作为表头行，
    并辅以常见关键词加分。分数相同时取更靠前的行（表头通常在数据之前）。

    参数:
        df_raw: pd.DataFrame，header=None 读入的原始表。
    返回:
        int: 0 起始的表头行号。
    """
    n_rows, n_cols = df_raw.shape
    limit = min(20, n_rows)
    best_row = 0
    best_score = -1

    for i in range(limit):
        row = df_raw.iloc[i]
        non_empty = sum(1 for v in row if not is_blank(v))

        # 下方（最多看后续 3 行）是否有数据
        below_count = 0
        for j in range(i + 1, min(i + 4, n_rows)):
            below_count += sum(1 for v in df_raw.iloc[j] if not is_blank(v))

        # 关键词加分
        kw_bonus = 0
        for v in row:
            nv = normalize(v)
            if not nv:
                continue
            for kw in HEADER_KEYWORDS:
                if kw in nv:
                    kw_bonus += 1

        score = non_empty + kw_bonus * 3 + (1 if below_count > 0 else 0)
        if score > best_score:
            best_score = score
            best_row = i

    return best_row


def _read_raw(path):
    """header=None 读取原始表，用于定位表头行。"""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        try:
            return pd.read_csv(path, header=None, dtype=object, encoding="utf-8-sig")
        except UnicodeDecodeError:
            return pd.read_csv(path, header=None, dtype=object, encoding="gbk")
    elif ext in (".xlsx", ".xlsm"):
        return pd.read_excel(path, header=None, dtype=object, engine="openpyxl")
    elif ext == ".xls":
        return pd.read_excel(path, header=None, dtype=object)
    else:
        raise ValueError(f"不支持的文件类型：{ext}（请使用 .xlsx / .xls / .xlsm / .csv）")


def _read_final(path, header_row):
    """按指定表头行读取最终 DataFrame。"""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        try:
            df = pd.read_csv(path, header=header_row, encoding="utf-8-sig")
        except UnicodeDecodeError:
            df = pd.read_csv(path, header=header_row, encoding="gbk")
    elif ext in (".xlsx", ".xlsm"):
        df = pd.read_excel(path, header=header_row, engine="openpyxl")
    elif ext == ".xls":
        df = pd.read_excel(path, header=header_row)
    else:
        raise ValueError(f"不支持的文件类型：{ext}")

    df = df.dropna(axis=0, how="all").reset_index(drop=True)  # 去掉整行全空

    # 仅删除「表头为空 且 数据全空」的列；保留「有表头但暂无数据」的列
    # （待填充表中要写入数据的列往往是空列，必须保留其表头）。
    drop_cols = [c for c in df.columns if _header_is_blank(c) and df[c].dropna().empty]
    if drop_cols:
        df = df.drop(columns=drop_cols)

    df = clean_columns(df)
    return df


def _header_is_blank(col):
    """判断表头是否为空（含 pandas 自动生成的 Unnamed 列名）。"""
    if col is None:
        return True
    if isinstance(col, float) and math.isnan(col):
        return True
    s = str(col).strip()
    if s == "" or s.lower() == "nan":
        return True
    if s.lower().startswith("unnamed:"):
        return True
    return False


def clean_columns(df):
    """规范化列名：空表头 -> 列N；重名列名 -> 加序号后缀。"""
    cols = []
    counts = {}
    for idx, c in enumerate(df.columns):
        if _header_is_blank(c):
            name = f"列{idx + 1}"
        else:
            name = str(c).strip()
        if name in counts:
            counts[name] += 1
            name = f"{name}({counts[name]})"
        else:
            counts[name] = 0
        cols.append(name)
    df.columns = cols
    return df


def read_table(path, header_row=None):
    """
    读取表格并返回 (df, header_row)。

    header_row 为 None 时自动定位；否则使用指定行号（0 起始）。
    """
    df_raw = _read_raw(path)
    if header_row is None:
        header_row = find_header_row(df_raw)
    else:
        header_row = int(header_row)
        if header_row < 0:
            header_row = 0
    df = _read_final(path, header_row)
    return df, header_row


def _key_is_empty(key):
    return all(not c for c in key)


def _unique_col(df, name):
    if name not in df.columns:
        return name
    i = 2
    while f"{name}_{i}" in df.columns:
        i += 1
    return f"{name}_{i}"


def run_matching(dfA, dfB, groups):
    """
    执行匹配填充。

    参数:
        dfA: 表格A（数据来源）
        dfB: 表格B（待填充）
        groups: [{"use": "匹配键"|"填入值", "colA": ..., "colB": ...}, ...]

    返回:
        (result, b_exc, a_exc, stats)
        result: 表格B全量 + 匹配状态列（已填充成功行）
        b_exc : 表格B异常记录（含异常原因）
        a_exc : 表格A异常记录（含异常原因）
        stats : {"success": 成功数, "b_exc": B异常数, "a_exc": A异常数}
    """
    dfA = dfA.reset_index(drop=True)
    dfB = dfB.reset_index(drop=True)

    match_groups = [g for g in groups if g["use"] == "匹配键"]
    fill_groups = [g for g in groups if g["use"] == "填入值"]

    if not match_groups:
        raise ValueError("至少需要一组「匹配键」规则。")

    # 校验列存在
    for g in match_groups + fill_groups:
        if g["colA"] not in dfA.columns:
            raise ValueError(f"表格A中不存在列：{g['colA']}")
        if g["colB"] not in dfB.columns:
            raise ValueError(f"表格B中不存在列：{g['colB']}")

    # 建立 A 的键 -> 行号列表 索引
    A_key_map = defaultdict(list)
    for i, (_, row) in enumerate(dfA.iterrows()):
        key = tuple(normalize(row[g["colA"]]) for g in match_groups)
        A_key_map[key].append(i)

    # B 的键序列
    B_keys = []
    for _, row in dfB.iterrows():
        B_keys.append(tuple(normalize(row[g["colB"]]) for g in match_groups))
    B_key_set = set(B_keys)

    result = dfB.copy()
    # 填入值目标列统一转 object：待填充表的空列会被 pandas 读成 float64，
    # 直接写入字符串/日期会触发 dtype 冲突，这里先放宽为 object 以容纳任意类型。
    for g in fill_groups:
        result[g["colB"]] = result[g["colB"]].astype(object)
    status_col = _unique_col(result, "匹配状态")
    result[status_col] = ""

    b_status = [None] * len(dfB)   # "success" | "no_match" | "ambiguous"
    b_reason = [""] * len(dfB)
    used_A = set()

    for idx, key in enumerate(B_keys):
        if _key_is_empty(key):
            b_status[idx] = "no_match"
            b_reason[idx] = "无匹配（匹配键为空）"
            result.at[idx, status_col] = "未匹配"
            continue

        matches = A_key_map.get(key, [])
        if not matches:
            b_status[idx] = "no_match"
            b_reason[idx] = "无匹配"
            result.at[idx, status_col] = "未匹配"
            continue

        # 无填入值规则时：命中即成功
        if not fill_groups:
            for ai in matches:
                used_A.add(ai)
            b_status[idx] = "success"
            b_reason[idx] = ""
            result.at[idx, status_col] = "匹配成功"
            continue

        # 一致性判断：多行命中时，各填入值列取值是否完全一致
        consistent = True
        fill_values = {}
        for g in fill_groups:
            vals = [normalize(dfA.iat[ai, dfA.columns.get_loc(g["colA"])]) for ai in matches]
            if len(set(vals)) > 1:
                consistent = False
                break
            fill_values[g["colB"]] = dfA.iat[matches[0], dfA.columns.get_loc(g["colA"])]

        if consistent:
            for ai in matches:
                used_A.add(ai)
            for colB, val in fill_values.items():
                result.at[idx, colB] = val
            b_status[idx] = "success"
            b_reason[idx] = ""
            result.at[idx, status_col] = "匹配成功"
        else:
            b_status[idx] = "ambiguous"
            b_reason[idx] = "多个不同值"
            result.at[idx, status_col] = "多个不同值"

    # ---- 表格B 异常记录 ----
    exc_indices = [i for i, s in enumerate(b_status) if s != "success"]
    exc_col = _unique_col(dfB, "异常原因")
    b_exc = dfB.iloc[exc_indices].copy().reset_index(drop=True)
    b_exc[exc_col] = [b_reason[i] for i in exc_indices]

    # ---- 表格A 异常记录（从未被成功使用的行）----
    a_rows = []
    a_reasons = []
    for i, (_, row) in enumerate(dfA.iterrows()):
        if i in used_A:
            continue
        key = tuple(normalize(row[g["colA"]]) for g in match_groups)
        if _key_is_empty(key):
            reason = "键值为空"
        elif key in B_key_set:
            reason = "有歧义未被使用"
        else:
            reason = "键值在B表不存在"
        a_rows.append(i)
        a_reasons.append(reason)

    a_exc_col = _unique_col(dfA, "异常原因")
    a_exc = dfA.iloc[a_rows].copy().reset_index(drop=True)
    a_exc[a_exc_col] = a_reasons

    stats = {
        "success": sum(1 for s in b_status if s == "success"),
        "b_exc": len(b_exc),
        "a_exc": len(a_exc),
    }
    return result, b_exc, a_exc, stats


def write_output(out_path, result, b_exc, a_exc):
    """写出同一工作簿多 sheet：匹配结果 / 表格B异常记录 / 表格A异常记录。"""
    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        result.to_excel(writer, sheet_name="匹配结果", index=False)
        b_exc.to_excel(writer, sheet_name="表格B异常记录", index=False)
        a_exc.to_excel(writer, sheet_name="表格A异常记录", index=False)
    return out_path
