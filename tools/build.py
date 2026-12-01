# -*- coding: utf-8 -*-
"""构建脚本：在项目根调用 PyInstaller spec，产物输出到 dist/。

用法（项目根目录）：
    python tools/build.py

等价于：
    pyinstaller tools/UniversalMatcher.spec --noconfirm --distpath dist
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--distpath", os.path.join(ROOT, "dist"),
        os.path.join(ROOT, "tools", "UniversalMatcher.spec"),
    ]
    print("执行：" + " ".join(cmd))
    proc = subprocess.run(cmd, cwd=ROOT)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
