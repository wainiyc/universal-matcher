# 更新日志

本项目版本号采用 `vX.Y.Z` 语义化格式，当前版本与 `VERSION`、`docs/版本总览.md` 保持一致。

## v0.1.0（2026-12-01）

首个规范化迁移版本。功能说明：

- 迁移原有 GUI 匹配填充工具至分层结构：`src/`（源码）、`docs/`（文档）、`assets/`（素材）、`tools/`（脚本）、`tests/`（测试）、`releases/`（版本快照）、`dist/`（当前产物）。
- 保留核心能力：表头自动定位、键值标准化、多匹配键精确匹配、填入值回填、双向异常提取、多 sheet 结果输出、不覆盖原文件。
- 路径适配：`tests/test_core.py` 加入 `src/` 搜索路径；`tools/UniversalMatcher.spec` 以 `SPECPATH` 解析 `src/main.py` 入口。
- 新增 `tools/selfcheck.py`（版本一致性 / 引用可达 / 6 场景自检）、`tools/build.py`（构建入口）、`tools/archive.py`（幂等版本归档）。
- 新增面向 AI 接管的 `docs/AI_HANDOFF.md` 与配套使用、开发、版本文档。
- 仓库以私有方式托管，仓库描述为中文。
