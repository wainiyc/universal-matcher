# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置（迁移适配版）。

适配点：spec 位于 tools/，源码位于 ../src/。用 SPECPATH 解析绝对路径，
保证从项目根执行 `pyinstaller tools/UniversalMatcher.spec --distpath dist`
时入口与依赖均可定位；其余打包参数与原 spec 完全一致。
"""
import os

from PyInstaller.utils.hooks import collect_all

# 迁移适配：定位项目根目录与源码入口
SPEC_DIR = SPECPATH if os.path.isdir(SPECPATH) else os.path.dirname(SPECPATH)
ROOT = os.path.dirname(os.path.abspath(SPEC_DIR))
SRC_DIR = os.path.join(ROOT, "src")
MAIN_PY = os.path.join(SRC_DIR, "main.py")

datas = []
binaries = []
hiddenimports = []
tmp_ret = collect_all('customtkinter')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    [MAIN_PY],
    pathex=[SRC_DIR],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='UniversalMatcher',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
