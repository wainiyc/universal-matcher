# -*- coding: utf-8 -*-
"""
通用 Excel 匹配填充工具 —— 图形界面（customtkinter）
====================================================
入口：python main.py
"""
import os
import sys
import subprocess
import datetime
import threading
import traceback

import customtkinter as ctk
from tkinter import filedialog, messagebox

import core

# ---------------------------------------------------------------------------
# 颜色 / 字体常量（统一管理）
# ---------------------------------------------------------------------------
COLOR_PRIMARY = "#2563EB"
COLOR_PRIMARY_HOVER = "#1D4ED8"
COLOR_PRIMARY_SOFT = "#DBEAFE"
COLOR_BG = "#F1F5F9"
COLOR_CARD = "#FFFFFF"
COLOR_BORDER = "#E2E8F0"
COLOR_TEXT = "#1E293B"
COLOR_TEXT_MUTED = "#64748B"
COLOR_SUCCESS = "#16A34A"
COLOR_SUCCESS_BG = "#ECFDF5"
COLOR_DANGER = "#EA580C"
COLOR_DANGER_BG = "#FFF7ED"

FONT_FAMILY = "Microsoft YaHei"
PLACEHOLDER = "请选择列…"


def F(size, weight="normal"):
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


class UniversalMatcherApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title("通用 Excel 匹配填充工具")
        self.configure(fg_color=COLOR_BG)

        # 数据状态
        self.dfA = None
        self.dfB = None
        self.pathA = ""
        self.pathB = ""
        self.headerA = 0
        self.headerB = 0
        self.colsA = []
        self.colsB = []
        self.rule_rows = []      # 规则行控件引用
        self.output_path = ""    # 最近一次输出文件
        self._running = False

        self._center_window()
        self._build_header()
        self._build_scroll_content()

    # ------------------------------------------------------------------ 布局
    def _center_window(self):
        w, h = 1000, 800
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        x, y = (sw - w) // 2, (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(980, 760)

    def _build_header(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color=COLOR_PRIMARY, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="通用 Excel 匹配填充工具",
            font=F(22, "bold"), text_color="#FFFFFF",
        ).grid(row=0, column=0, padx=26, pady=(18, 2), sticky="w")

        ctk.CTkLabel(
            header,
            text="导入表格A（数据来源）与表格B（待填充），按匹配键精确定位并自动回填数据",
            font=F(12), text_color="#DBEAFE",
        ).grid(row=1, column=0, padx=26, pady=(0, 16), sticky="w")

    def _build_scroll_content(self):
        self.scroll = ctk.CTkScrollableFrame(self, fg_color=COLOR_BG)
        self.scroll.grid(row=1, column=0, sticky="nsew", padx=16, pady=(16, 16))
        self.scroll.grid_columnconfigure(0, weight=1)

        self._build_import_card("A", "① 导入表格A（数据来源）")
        self._build_import_card("B", "② 导入表格B（待填充）")
        self._build_rule_card()
        self._build_action_card()
        self._build_result_card()

    # ------------------------------------------------------------- 导入卡片
    def _build_import_card(self, key, title):
        card = ctk.CTkFrame(self.scroll, fg_color=COLOR_CARD, corner_radius=14)
        card.pack(fill="x", padx=2, pady=8)
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(card, text=title, font=F(15, "bold"),
                     text_color=COLOR_TEXT, anchor="w").grid(
            row=0, column=0, columnspan=5, sticky="w", padx=18, pady=(14, 8))

        # 路径行
        ctk.CTkLabel(card, text="文件路径", font=F(12), text_color=COLOR_TEXT_MUTED).grid(
            row=1, column=0, padx=(18, 8), pady=6, sticky="w")
        ent_path = ctk.CTkEntry(card, placeholder_text="未选择文件", font=F(12),
                                height=34, fg_color=COLOR_BG, border_color=COLOR_BORDER)
        ent_path.grid(row=1, column=1, padx=4, pady=6, sticky="ew")
        ent_path.configure(state="disabled")
        btn_browse = ctk.CTkButton(
            card, text="浏览…", width=80, height=34, font=F(12),
            fg_color=COLOR_PRIMARY, hover_color=COLOR_PRIMARY_HOVER, corner_radius=8,
            command=lambda: self._browse(key))
        btn_browse.grid(row=1, column=2, padx=(4, 18), pady=6)

        # 表头行
        ctk.CTkLabel(card, text="表头行号", font=F(12), text_color=COLOR_TEXT_MUTED).grid(
            row=2, column=0, padx=(18, 8), pady=6, sticky="w")
        spin = ctk.CTkEntry(card, width=70, height=32, font=F(12),
                            fg_color=COLOR_BG, border_color=COLOR_BORDER, justify="center")
        spin.grid(row=2, column=1, padx=4, pady=6, sticky="w")
        btn_apply = ctk.CTkButton(
            card, text="应用表头", width=88, height=32, font=F(12),
            fg_color="#64748B", hover_color="#475569", corner_radius=8,
            command=lambda: self._apply_header(key))
        btn_apply.grid(row=2, column=2, padx=(4, 18), pady=6, sticky="w")
        lbl_hint = ctk.CTkLabel(card, text="导入后自动定位；定位不准可手动修改行号（从 1 计数）",
                                font=F(11), text_color=COLOR_TEXT_MUTED, anchor="w")
        lbl_hint.grid(row=2, column=3, columnspan=2, padx=(4, 18), pady=6, sticky="w")

        # 列名预览
        txt_cols = ctk.CTkTextbox(card, height=54, font=F(11), fg_color=COLOR_BG,
                                  corner_radius=8, wrap="word", border_width=0)
        txt_cols.grid(row=3, column=0, columnspan=5, padx=18, pady=(2, 16), sticky="ew")
        txt_cols.insert("1.0", "尚未导入，导入后此处显示识别到的列名")
        txt_cols.configure(state="disabled")

        setattr(self, f"ent_{key}_path", ent_path)
        setattr(self, f"spin_{key}_header", spin)
        setattr(self, f"txt_{key}_cols", txt_cols)
        setattr(self, f"lbl_{key}_hint", lbl_hint)

    # ------------------------------------------------------------- 规则卡片
    def _build_rule_card(self):
        card = ctk.CTkFrame(self.scroll, fg_color=COLOR_CARD, corner_radius=14)
        card.pack(fill="x", padx=2, pady=8)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(card, text="③ 规则配置区（匹配键 / 填入值）", font=F(15, "bold"),
                     text_color=COLOR_TEXT, anchor="w").grid(
            row=0, column=0, sticky="w", padx=18, pady=(14, 8))

        # 组数选择 + 生成
        bar = ctk.CTkFrame(card, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 4))
        ctk.CTkLabel(bar, text="规则组数量", font=F(12), text_color=COLOR_TEXT_MUTED).pack(side="left", padx=(0, 8))
        self.group_count = ctk.CTkOptionMenu(
            bar, values=[str(i) for i in range(1, 21)], width=70, height=32,
            font=F(12), dropdown_font=F(12), fg_color=COLOR_BG,
            button_color=COLOR_PRIMARY, button_hover_color=COLOR_PRIMARY_HOVER,
            text_color=COLOR_TEXT)
        self.group_count.set("4")
        self.group_count.pack(side="left", padx=(0, 8))
        ctk.CTkButton(bar, text="按组生成配置行", width=130, height=32, font=F(12),
                      fg_color=COLOR_PRIMARY, hover_color=COLOR_PRIMARY_HOVER, corner_radius=8,
                      command=self._generate_rows).pack(side="left", padx=(0, 8))
        ctk.CTkButton(bar, text="＋ 增加一组", width=100, height=32, font=F(12),
                      fg_color="#10B981", hover_color="#059669", corner_radius=8,
                      command=lambda: self._add_row()).pack(side="left")

        ctk.CTkLabel(card, text="说明：匹配键 = A列值与B列值完全一致才匹配；填入值 = 匹配成功后把A该列写入B该列。",
                     font=F(11), text_color=COLOR_TEXT_MUTED, anchor="w").grid(
            row=2, column=0, sticky="w", padx=18, pady=(0, 6))

        self.rule_container = ctk.CTkFrame(card, fg_color="transparent")
        self.rule_container.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 14))

    def _add_row(self):
        row = ctk.CTkFrame(self.rule_container, fg_color=COLOR_BG, corner_radius=8)
        row.pack(fill="x", pady=3)
        row.grid_columnconfigure(2, weight=1)
        row.grid_columnconfigure(4, weight=1)

        ctk.CTkLabel(row, text="用途", font=F(12), text_color=COLOR_TEXT_MUTED).grid(
            row=0, column=0, padx=(12, 6), pady=8)
        use_var = ctk.StringVar(value="匹配键")
        use_menu = ctk.CTkOptionMenu(
            row, values=["匹配键", "填入值"], variable=use_var, width=110, height=30,
            font=F(12), dropdown_font=F(12), fg_color=COLOR_CARD,
            button_color=COLOR_PRIMARY_SOFT, button_hover_color=COLOR_PRIMARY_SOFT,
            text_color=COLOR_TEXT)
        use_menu.grid(row=0, column=1, padx=4, pady=8)

        ctk.CTkLabel(row, text="表格A列", font=F(12), text_color=COLOR_TEXT_MUTED).grid(
            row=0, column=2, padx=(14, 6), pady=8, sticky="w")
        colA_var = ctk.StringVar(value=PLACEHOLDER)
        colA_menu = ctk.CTkOptionMenu(
            row, values=[PLACEHOLDER], variable=colA_var, height=30,
            font=F(12), dropdown_font=F(12), fg_color=COLOR_CARD,
            button_color=COLOR_BG, button_hover_color=COLOR_BG, text_color=COLOR_TEXT)
        colA_menu.grid(row=0, column=3, padx=4, pady=8, sticky="ew")

        ctk.CTkLabel(row, text="表格B列", font=F(12), text_color=COLOR_TEXT_MUTED).grid(
            row=0, column=4, padx=(14, 6), pady=8, sticky="w")
        colB_var = ctk.StringVar(value=PLACEHOLDER)
        colB_menu = ctk.CTkOptionMenu(
            row, values=[PLACEHOLDER], variable=colB_var, height=30,
            font=F(12), dropdown_font=F(12), fg_color=COLOR_CARD,
            button_color=COLOR_BG, button_hover_color=COLOR_BG, text_color=COLOR_TEXT)
        colB_menu.grid(row=0, column=5, padx=4, pady=8, sticky="ew")

        del_btn = ctk.CTkButton(row, text="✕", width=30, height=30, font=F(12),
                                fg_color="#FEE2E2", hover_color="#FECACA",
                                text_color=COLOR_DANGER, corner_radius=8)
        del_btn.grid(row=0, column=6, padx=(4, 12), pady=8)

        rec = {"frame": row, "use": use_var, "colA": colA_var, "colB": colB_var,
               "colA_menu": colA_menu, "colB_menu": colB_menu}
        del_btn.configure(command=lambda r=rec: self._remove_row(r))
        self.rule_rows.append(rec)
        self._sync_row_options(rec)

    def _remove_row(self, rec):
        rec["frame"].destroy()
        if rec in self.rule_rows:
            self.rule_rows.remove(rec)

    def _generate_rows(self):
        try:
            n = int(self.group_count.get())
        except ValueError:
            n = 4
        for r in self.rule_rows:
            r["frame"].destroy()
        self.rule_rows.clear()
        for _ in range(n):
            self._add_row()

    def _sync_row_options(self, rec=None):
        """表格A/B列名变化后，刷新规则行下拉选项（保留已选中的有效值）。"""
        rows = [rec] if rec else self.rule_rows
        for r in rows:
            cur_a, cur_b = r["colA"].get(), r["colB"].get()
            vals_a = self.colsA if self.colsA else [PLACEHOLDER]
            vals_b = self.colsB if self.colsB else [PLACEHOLDER]
            r["colA_menu"].configure(values=vals_a)
            r["colB_menu"].configure(values=vals_b)
            if cur_a in vals_a:
                r["colA"].set(cur_a)
            else:
                r["colA"].set(PLACEHOLDER)
            if cur_b in vals_b:
                r["colB"].set(cur_b)
            else:
                r["colB"].set(PLACEHOLDER)

    # ------------------------------------------------------------- 操作卡片
    def _build_action_card(self):
        card = ctk.CTkFrame(self.scroll, fg_color=COLOR_CARD, corner_radius=14)
        card.pack(fill="x", padx=2, pady=8)
        card.grid_columnconfigure(0, weight=1)

        self.btn_start = ctk.CTkButton(
            card, text="开始匹配", height=50, font=F(16, "bold"),
            fg_color=COLOR_PRIMARY, hover_color=COLOR_PRIMARY_HOVER, corner_radius=12,
            command=self._start_match)
        self.btn_start.grid(row=0, column=0, padx=18, pady=(16, 6), sticky="ew")

        self.progress = ctk.CTkProgressBar(card, height=8, corner_radius=4,
                                           fg_color=COLOR_BORDER, progress_color=COLOR_PRIMARY)
        self.progress.grid(row=1, column=0, padx=18, pady=(4, 0), sticky="ew")
        self.progress.set(0)

        self.lbl_status = ctk.CTkLabel(card, text="就绪", font=F(12),
                                       text_color=COLOR_TEXT_MUTED, anchor="w")
        self.lbl_status.grid(row=2, column=0, padx=18, pady=(4, 14), sticky="w")

    # ------------------------------------------------------------- 结果卡片
    def _build_result_card(self):
        card = ctk.CTkFrame(self.scroll, fg_color=COLOR_CARD, corner_radius=14)
        card.pack(fill="x", padx=2, pady=8)

        ctk.CTkLabel(card, text="④ 匹配结果", font=F(15, "bold"),
                     text_color=COLOR_TEXT, anchor="w").grid(
            row=0, column=0, columnspan=3, sticky="w", padx=18, pady=(14, 8))

        stats = ctk.CTkFrame(card, fg_color="transparent")
        stats.grid(row=1, column=0, columnspan=3, sticky="ew", padx=12)
        for c in range(3):
            stats.grid_columnconfigure(c, weight=1, uniform="stat")

        self.lbl_success = self._stat_block(stats, 0, "匹配成功", COLOR_SUCCESS, COLOR_SUCCESS_BG)
        self.lbl_b_exc = self._stat_block(stats, 1, "表格B异常", COLOR_DANGER, COLOR_DANGER_BG)
        self.lbl_a_exc = self._stat_block(stats, 2, "表格A异常", COLOR_DANGER, COLOR_DANGER_BG)

        # 输出路径 + 打开目录
        out_bar = ctk.CTkFrame(card, fg_color="transparent")
        out_bar.grid(row=2, column=0, columnspan=3, sticky="ew", padx=18, pady=(6, 4))
        out_bar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(out_bar, text="输出路径：", font=F(12), text_color=COLOR_TEXT_MUTED).grid(
            row=0, column=0, sticky="w")
        self.lbl_outpath = ctk.CTkLabel(out_bar, text="（尚未生成）", font=F(12),
                                        text_color=COLOR_TEXT, anchor="w")
        self.lbl_outpath.grid(row=0, column=1, sticky="w", padx=(4, 10))
        self.btn_open = ctk.CTkButton(
            out_bar, text="打开输出目录", width=120, height=32, font=F(12),
            fg_color="#64748B", hover_color="#475569", corner_radius=8,
            command=self._open_output_dir, state="disabled")
        self.btn_open.grid(row=0, column=2, sticky="e", padx=(0, 0))
        ctk.CTkLabel(card, text="").grid(row=3, column=0, pady=(0, 14))

    def _stat_block(self, parent, col, caption, color, bg):
        box = ctk.CTkFrame(parent, fg_color=bg, corner_radius=10)
        box.grid(row=0, column=col, padx=5, pady=4, sticky="nsew")
        num = ctk.CTkLabel(box, text="0", font=F(30, "bold"), text_color=color)
        num.pack(pady=(14, 2))
        ctk.CTkLabel(box, text=caption, font=F(12), text_color=COLOR_TEXT_MUTED).pack(pady=(0, 12))
        return num

    # ------------------------------------------------------------- 交互逻辑
    def _browse(self, key):
        path = filedialog.askopenfilename(
            title=f"选择表格{'A（数据来源）' if key == 'A' else 'B（待填充）'}",
            filetypes=[("Excel / CSV 文件", "*.xlsx *.xls *.xlsm *.csv"),
                       ("所有文件", "*.*")])
        if not path:
            return
        self._load_table(key, path)

    def _load_table(self, key, path, header_row=None):
        try:
            df, hr = core.read_table(path, header_row)
        except Exception as e:
            messagebox.showerror("导入失败", f"无法读取表格：\n{e}")
            return

        if key == "A":
            self.pathA, self.dfA, self.headerA, self.colsA = path, df, hr, list(df.columns)
        else:
            self.pathB, self.dfB, self.headerB, self.colsB = path, df, hr, list(df.columns)

        # 更新界面
        getattr(self, f"ent_{key}_path").configure(state="normal")
        getattr(self, f"ent_{key}_path").delete(0, "end")
        getattr(self, f"ent_{key}_path").insert(0, path)
        getattr(self, f"ent_{key}_path").configure(state="disabled")

        spin = getattr(self, f"spin_{key}_header")
        spin.delete(0, "end")
        spin.insert(0, str(hr + 1))

        txt = getattr(self, f"txt_{key}_cols")
        txt.configure(state="normal")
        txt.delete("1.0", "end")
        txt.insert("1.0", f"识别到 {len(self.colsA if key == 'A' else self.colsB)} 列："
                          + "，".join(self.colsA if key == 'A' else self.colsB))
        txt.configure(state="disabled")

        hint = getattr(self, f"lbl_{key}_hint")
        hint.configure(text=f"已自动定位表头：第 {hr + 1} 行（可手动修改后点「应用表头」）")

        self._sync_row_options()
        self._set_status(f"已导入表格{key}：{os.path.basename(path)}", "ok")

    def _apply_header(self, key):
        path = self.pathA if key == "A" else self.pathB
        if not path:
            messagebox.showwarning("提示", "请先导入该表格。")
            return
        spin = getattr(self, f"spin_{key}_header")
        try:
            hr = int(spin.get()) - 1
            if hr < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("行号无效", "表头行号请输入 ≥ 1 的整数。")
            return
        self._load_table(key, path, header_row=hr)

    def _start_match(self):
        if self._running:
            return
        if self.dfA is None or self.dfB is None:
            messagebox.showwarning("缺少表格", "请先导入表格A和表格B。")
            return
        if not self.rule_rows:
            messagebox.showwarning("缺少规则", "请先选择规则组数量并「按组生成配置行」。")
            return

        groups = []
        for r in self.rule_rows:
            colA, colB = r["colA"].get(), r["colB"].get()
            if colA == PLACEHOLDER or colB == PLACEHOLDER:
                messagebox.showwarning("规则不完整", "存在未选择列名的规则组，请完善后再匹配。")
                return
            groups.append({"use": r["use"].get(), "colA": colA, "colB": colB})

        if not any(g["use"] == "匹配键" for g in groups):
            messagebox.showwarning("缺少匹配键", "至少需要一组「匹配键」规则。")
            return

        self._running = True
        self.btn_start.configure(state="disabled", text="匹配中…")
        self.progress.start()
        self._set_status("正在执行匹配…", "busy")

        threading.Thread(
            target=self._worker, args=(self.dfA.copy(), self.dfB.copy(), groups),
            daemon=True).start()

    def _worker(self, dfA, dfB, groups):
        try:
            result, b_exc, a_exc, stats = core.run_matching(dfA, dfB, groups)

            base_dir = os.path.dirname(self.pathB) or os.getcwd()
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            out_path = os.path.join(base_dir, f"匹配结果_{ts}.xlsx")
            i = 2
            while os.path.exists(out_path):
                out_path = os.path.join(base_dir, f"匹配结果_{ts}_{i}.xlsx")
                i += 1

            core.write_output(out_path, result, b_exc, a_exc)
            self.after(0, lambda: self._on_done(out_path, stats))
        except Exception as e:
            err = traceback.format_exc()
            self.after(0, lambda: self._on_error(err))

    def _on_done(self, out_path, stats):
        self._running = False
        self.progress.stop()
        self.progress.set(1)
        self.btn_start.configure(state="normal", text="开始匹配")
        self._set_status("匹配完成", "ok")

        self.lbl_success.configure(text=str(stats["success"]))
        self.lbl_b_exc.configure(text=str(stats["b_exc"]))
        self.lbl_a_exc.configure(text=str(stats["a_exc"]))

        self.output_path = out_path
        self.lbl_outpath.configure(text=out_path)
        self.btn_open.configure(state="normal")

        messagebox.showinfo(
            "匹配完成",
            f"匹配成功：{stats['success']} 行\n"
            f"表格B异常：{stats['b_exc']} 行\n"
            f"表格A异常：{stats['a_exc']} 行\n\n"
            f"输出文件：\n{out_path}")

    def _on_error(self, err):
        self._running = False
        self.progress.stop()
        self.btn_start.configure(state="normal", text="开始匹配")
        self._set_status("发生错误", "error")
        messagebox.showerror("发生错误", f"匹配过程中出错：\n{err}")

    def _set_status(self, text, kind="normal"):
        color = {"ok": COLOR_SUCCESS, "busy": COLOR_PRIMARY,
                 "error": COLOR_DANGER}.get(kind, COLOR_TEXT_MUTED)
        self.lbl_status.configure(text=text, text_color=color)

    def _open_output_dir(self):
        if not self.output_path or not os.path.exists(self.output_path):
            messagebox.showwarning("提示", "输出文件不存在。")
            return
        try:
            subprocess.Popen(["explorer", "/select,", os.path.normpath(self.output_path)])
        except Exception:
            os.startfile(os.path.dirname(self.output_path))


def main():
    app = UniversalMatcherApp()
    app.mainloop()


if __name__ == "__main__":
    main()
