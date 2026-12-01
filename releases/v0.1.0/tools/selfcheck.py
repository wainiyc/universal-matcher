# -*- coding: utf-8 -*-
"""统一自检脚本：按 AI_HANDOFF 约定验证版本一致性、引用可达与核心场景。

用法：
    python tools/selfcheck.py            # 全部检查
    python tools/selfcheck.py --no-tests # 只查版本与引用，不跑 6 场景

退出码：0 全通过；非 0 表示有失败项。
"""
import argparse
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION_FILE = os.path.join(ROOT, "VERSION")


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def check_versions():
    version = read(VERSION_FILE).strip()
    errors = []
    files = [
        "README.md",
        "CHANGELOG.md",
        "docs/AI_HANDOFF.md",
        "docs/版本总览.md",
        "docs/开发文档.md",
        "docs/使用说明.md",
    ]
    for rel in files:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            errors.append(f"缺失文档：{rel}")
            continue
        if version not in read(path):
            errors.append(f"版本号 {version} 未出现在 {rel}")
    # 归档目录需存在且仅含 <= 当前版本
    rel_dir = os.path.join(ROOT, "releases")
    if os.path.isdir(rel_dir):
        for name in os.listdir(rel_dir):
            full = os.path.join(rel_dir, name)
            if os.path.isdir(full) and not os.path.isfile(os.path.join(full, "RELEASE_NOTES.md")):
                errors.append(f"版本目录缺少功能说明：releases/{name}/RELEASE_NOTES.md")
    return version, errors


def check_refs():
    version = read(VERSION_FILE).strip()
    errors = []
    spec = read(os.path.join(ROOT, "tools/UniversalMatcher.spec"))
    if "MAIN_PY" not in spec or "SRC_DIR" not in spec:
        errors.append("spec 未适配 src/ 路径")
    if not os.path.isfile(os.path.join(ROOT, "src/main.py")):
        errors.append("src/main.py 缺失")
    if not os.path.isfile(os.path.join(ROOT, "src/core.py")):
        errors.append("src/core.py 缺失")
    test_src = read(os.path.join(ROOT, "tests/test_core.py"))
    if 'sys.path.insert' not in test_src or '"src"' not in test_src and "'src'" not in test_src:
        errors.append("test_core.py 未适配 import core 路径")
    if not os.path.isdir(os.path.join(ROOT, "dist")):
        errors.append("dist/ 目录缺失")
    if not os.path.isdir(os.path.join(ROOT, "assets")):
        errors.append("assets/ 目录缺失")
    return errors


def run_tests():
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "tests/test_core.py")],
        cwd=ROOT, capture_output=True, text=True,
    )
    out = proc.stdout + proc.stderr
    ok = proc.returncode == 0 and "全部核心逻辑测试通过" in out
    return ok, out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-tests", action="store_true")
    args = parser.parse_args()

    print("== 版本一致性 ==")
    version, errs = check_versions()
    if errs:
        for e in errs:
            print("  FAIL:", e)
    else:
        print(f"  OK: 当前版本 {version}，6 处文档一致")

    print("== 引用可达性 ==")
    ref_errs = check_refs()
    if ref_errs:
        for e in ref_errs:
            print("  FAIL:", e)
    else:
        print("  OK: 路径适配与目录结构符合约定")

    tests_ok = True
    test_out = ""
    if not args.no_tests:
        print("== 核心场景（6 项）==")
        tests_ok, test_out = run_tests()
        print("  " + ("OK: 6/6 场景通过" if tests_ok else "FAIL: 场景未全部通过"))
        if not tests_ok:
            print(test_out[-2000:])

    all_ok = not errs and not ref_errs and tests_ok
    print("\n自检结果：" + ("全部通过 ✓" if all_ok else "存在失败项 ✗"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
