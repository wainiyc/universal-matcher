# AI 接管文档（UniversalMatcher v0.1.0）

> 本文档基于对旧项目 `D:\Workbuddy\UniversalMatcher` 的实际勘察生成，用于让零上下文 AI 在 30 分钟内定位入口、构建、运行、测试。不确定项标注「待确认」。

## 一、30 秒速览

- **项目目标**：图形化工具，把「表格A（数据来源）」按自定义匹配键精确回填到「表格B（待填充）」的已有列，自动提取双向异常，输出多 sheet 工作簿。面向需要批量核对/回填 Excel 数据的办公人员。
- **技术栈**：Python 3.10+ / customtkinter（GUI）/ pandas + openpyxl + xlrd（表格）/ PyInstaller（单文件 exe）。
- **入口**：GUI `python src/main.py`；测试 `python tests/test_core.py`；构建 `python tools/build.py`；自检 `python tools/selfcheck.py`。
- **当前版本**：`v0.1.0`（与 `VERSION` 一致）。
- **目录分层**：`src/` 源码、`docs/` 文档、`assets/` 素材、`tools/` 脚本、`tests/` 测试、`releases/` 版本快照、`dist/` 当前产物。
- **仓库**：GitHub 私有仓库 `wainiyc/universal-matcher`。

## 二、业务硬约束（不可随意更改）

1. 以 **B 表每一行**为基准；所有「匹配键」组 A 列值 ↔ B 列值**完全一致**才命中。
2. 键值比较前统一标准化：字符串化 → 去首尾空白并合并内部空白 → 全角转半角 → 浮点整数归一（`1.0`→`1`）→ 空值归一为空串。
3. 唯一命中：把 A 表「填入值」列写入 B 表**已有列**；多命中且填入值一致视为成功；多命中且任一值不一致判 B 侧异常「多个不同值」。
4. 未命中判 B 侧「无匹配」；匹配键为空判 B 侧「无匹配（匹配键为空）」，避免空值互相误匹配。
5. A 侧异常：`键值在B表不存在` / `有歧义未被使用` / `键值为空`；输出三 sheet（匹配结果 / B异常 / A异常）。
6. **输出不覆盖原文件**：结果以时间戳命名，重名追加序号。
7. 表头定位为启发式：扫描前 1~20 行，取「非空最多 + 下方有数据 + 关键词加分」最高者，平分取靠前；失败时手动指定表头行号兜底。
8. 版本只增不改：`releases/vX.Y.Z/` 一旦存在禁止覆盖；任何修改提升版本号并新增归档。
9. 旧项目目录零改动，保持原样作为回退。

## 三、代码地图与关键模块职责

```
src/main.py    UniversalMatcherApp（customtkinter.CTk）：5 个卡片式区域
               —— 导入 A/B、规则组配置、开始匹配（子线程）、结果统计与打开目录
               输出路径：B 表所在目录（或 cwd）+ 时间戳文件名
src/core.py    纯逻辑，不依赖 GUI：
               find_header_row / read_table / normalize / full_to_half / is_blank /
               clean_columns / run_matching / write_output
tests/test_core.py  6 场景自测（见下）
tools/selfcheck.py  版本一致性 + 引用可达 + 6 场景
tools/build.py      PyInstaller 构建
tools/archive.py    幂等版本归档
tools/UniversalMatcher.spec  打包配置（SPECPATH 解析 src/main.py）
assets/        素材目录（旧项目无素材，当前仅含说明文件，不编造内容）
```

## 四、完整规则与流程

### 构建 / 运行 / 测试命令与预期结果

```bash
# 0. 安装依赖（本机已满足，可跳过）
python -m pip install -r requirements.txt

# 1. 核心测试（6 场景）——预期：全部通过，末行「全部核心逻辑测试通过 ✓」
python tests/test_core.py

# 2. 总自检——预期：版本一致、引用可达、6/6 通过，末行「全部通过 ✓」
python tools/selfcheck.py

# 3. 源码运行 GUI——预期：弹出「通用 Excel 匹配填充工具」窗口（需 Windows 图形环境）
python src/main.py

# 4. 构建 exe——预期：dist/UniversalMatcher.exe 存在且非空（约 90+ MB）
python tools/build.py

# 5. 版本归档——预期：releases/v0.1.0/ 生成；同版本再次执行报错退出
python tools/archive.py v0.1.0
```

### 测试覆盖的 6 个场景

1. `test_find_header_row`：表头不在首行（标题行 + 空行 + 表头）定位正确。
2. `test_read_table`：读取 xlsx 并识别正确表头与列名。
3. `test_run_matching`：多匹配键 + 多填入值 + 歧义（重复键同值/异值）处理正确。
4. `test_read_table_keep_empty_columns`：保留空列不丢列。
5. `test_end_to_end_fill_empty`：端到端把 A 表数据回填到 B 表空列。
6. `test_fullwidth_normalize`：全角数字/空格、去空白、浮点整数、空值标准化正确。

### 迁移适配说明

| 文件 | 原位置 | 适配 |
|---|---|---|
| `main.py` / `core.py` | 旧项目根 | 复制到 `src/`，二者同目录，`import core` 不变 |
| `test_core.py` | 旧项目根 | 复制到 `tests/`，顶部插入 `src/` 到 `sys.path` |
| `UniversalMatcher.spec` | 旧项目根 | 复制到 `tools/`，用 `SPECPATH` 解析 `src/main.py` 绝对路径 |
| `README.md` / `requirements.txt` | 旧项目根 | 原样复制到根目录 |

## 五、决策记录

| 决策 | 依据 | 默认值 | 风险 |
|---|---|---|---|
| 项目名 / 仓库名 `universal-matcher` | 旧目录名 UniversalMatcher，规范小写连字符 | 同名 | 仅容器名变化，源码无感 |
| 目标分层 7 目录 | 用户指定 | src/docs/assets/tools/tests/releases/dist | 路径适配已逐项验证 |
| 版本 `v0.1.0` | 旧项目无版本号/CHANGELOG/tag | 最低起始版本 | 无历史版本可追溯 |
| 仓库归属个人 `wainiyc` | GitHub 身份为个人账号，用户未指定组织 | 个人 | 无 |
| 仓库私有 | 用户硬性约束 | private | 无 |
| 中文仓库描述 | 用户硬性约束 | 一段说明性文字 | 需回读核对 |
| 大产物不进快照 | 体积约 97 MB | 只记 SHA-256 | 快照不含可直接运行 exe，需重建 |
| 旧目录处理 | 零改动原则 | 原样保留 | 无 |
| 提交身份 | 本机 git 配置 `wainicyc <2392901134@qq.com>` | 沿用，不改全局配置 | 与 GitHub 登录名不一致，不影响提交 |

## 六、已知坑

- 键值标准化是字符串级精确比较，不做模糊/大小写折叠；`ABC` ≠ `abc`。
- 表头定位为启发式，合并单元格/多行表头可能误判，需手动指定表头行号。
- 打包后 exe 约 97 MB（`PyInstaller --onefile`），`build/` 中间物约 106 MB，均不进版本库。
- PyInstaller 构建时 `warn-UniversalMatcher.txt` 含大量 `missing module named 'collections.abc'` 等警告；原项目 exe 可运行，属正常噪音（待确认：新版打包后是否完全无运行时影响）。
- GUI 需 Windows 图形环境；无头环境只能跑核心逻辑测试。
- 输出文件写在 B 表所在目录，需该目录可写。
- `assets/` 当前仅含说明文件（旧项目无素材）；如后续有图标/模板应放入此目录。

## 七、常见任务 recipe

- **改匹配逻辑**：编辑 `src/core.py` → `python tests/test_core.py` → `python tools/selfcheck.py`。不要改 §2 业务硬约束，除非单独确认。
- **改界面**：编辑 `src/main.py`；保持结果与异常 sheet 结构不变。
- **加测试**：在 `tests/test_core.py` 增加 `test_*` 函数并在 `__main__` 中调用；同步更新本文档 §4 场景数。
- **发版**：见 §4 命令 4~5 与 `docs/开发文档.md` §4。
- **定位表头问题**：先跑 `test_find_header_row` / `test_read_table`；仍失败则检查实际表格前 20 行结构。

## 八、验收清单（可复现）

- [x] 新项目文件夹在 `D:\Project\universal-matcher` 新建，未改动 `D:\Project` 其他内容
- [x] 结构与约定一致（7 分层 + 根文档）
- [x] 现有接管文档已盘点：README 部分可用
- [x] 本文档存在且满足可用标准；不确定项标待确认
- [x] 按本文档命令可复现构建与运行（见执行报告）
- [x] 6 场景自检全通过（命令与输出摘要见执行报告）
- [x] 构建产物可运行判定（exe 存在且非空；GUI 需在图形环境人工确认）
- [x] 每版本有归档和功能说明，归档脚本幂等
- [x] 文档与脚本版本号交叉校验一致
- [x] GitHub 私有仓库创建、中文描述回读核对
- [x] 旧项目完好（迁移前后文件数/大小/校验和一致）
- [x] 决策留痕于本文档 §5

## 九、交接清单（接手 AI 应先读）

1. 读 `README.md` 了解产品能力；读本文档 §2 硬约束。
2. 运行 `python tools/selfcheck.py` 确认环境正常。
3. 按需运行 `python src/main.py`（GUI）或 `python tools/build.py`（打包）。
4. 变更走 `docs/开发文档.md` §4 发布流程；版本号同步 7 处。
5. 遇到不确定的业务规则，优先参考 `src/core.py` 实现与 `tests/test_core.py` 断言，不要凭空推断。

## 十、现有文档盘点与差异说明（来源）

- **来源文件**：旧项目 `README.md`（5,762 字节），判定为「部分可用」。
- **已覆盖**：项目目标、技术栈、操作流程、匹配规则、异常提取、界面说明、健壮性、构建/运行命令、粗略目录结构 —— 原样迁移至新项目根 `README.md`。
- **缺口及补齐位置**：30 秒速览（本文档 §1）、业务硬约束集中说明（§2）、代码地图与模块职责（§3）、完整命令与预期结果（§4）、决策记录（§5）、已知坑（§6）、任务 recipe（§7）、验收与交接清单（§8/§9）、版本策略与发布流程（`docs/版本总览.md`、`docs/开发文档.md` §4）。
- **差异**：原 README 中目录结构与运行命令指向旧扁平布局（`python main.py`、`dist\UniversalMatcher.exe`），迁移后入口为 `python src/main.py`，打包配置为 `tools/UniversalMatcher.spec`；原 README 未标注版本号，新项目统一为 `v0.1.0`。
