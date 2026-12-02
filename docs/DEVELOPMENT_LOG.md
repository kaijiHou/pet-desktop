# DEVELOPMENT_LOG.md — pet-desktop 二开开发日志

> 边做边写。每个阶段完成后立即追加。格式见任务书 §2。
> **逐日文件级变更明细统一记录在 docs/CHANGES.md（唯一变更总账，只追加不新建）。**

## 最新阶段：V5.4 大小周日历与 QuickPanel 视觉收口（2026-09-24）

- 公司大小周从 2026-10-12 周起计算：10-17 大周上班、10-24 小周休息、10-31 大周上班；官方国庆调休与手工覆盖优先，2026 年 10 月应出勤 20 天。
- WorkCalendar 增加月份导航、循环规则说明、hover/pressed/focus 状态和记录成功短提示；标签背景透明化以去掉灰色条带。
- QuickPanel 最终名称按用户最新指示改为“小迪助手”；主操作使用柔和绿、管理入口描边，三条收藏分两行并由滚动区容纳。
- 隔离 Qt 预览在 `docs/screenshots/v54/`；最终面板图 `v54-quick-panel-redesign-final.png` 是合成数据渲染，不是用户桌面实拍。
- 全量回归 **414 passed / 245.17s**；助手 UI 定向 **33 passed / 3.15s**；鼠标、DPI、Explorer 实机验收仍为 **NOT TESTED**。未提交、推送或构建 Release，详见 `docs/V54_CHANGE_SUMMARY.md`。

---

## 2026-08-12 (一) - Phase 0：项目与环境审计

### 目标

找到/获取项目、检测已有环境、通读全部代码、输出架构分析，不做业务代码修改。

### 开始状态

- Git commit：本地无仓库，需从上游克隆。
- 工作区状态：D:\pet-desktop 不存在（曾出现一次克隆超时残留的幽灵目录，已确认清空）。
- 当前测试状态：无。

### 实际操作

执行过的重要命令：

```text
git --version                                    → git version 2.41.0.windows.1
python --version / where.exe python              → PATH 中仅 Microsoft Store 空壳
uv --version                                     → uv 0.11.28
uv python list                                   → 可用 cpython-3.11.15 (D:\hermes-agent\python\)、3.10/3.9.7(anaconda)
df -h /d ; df -h /c                              → D 盘剩 107G；C 盘仅 1.2G（99% 占用）
git clone https://github.com/claramiadevira/pet-desktop  → 失败（443 超时）
git clone https://ghfast.top/https://github.com/claramiadevira/pet-desktop  → 成功
cd /d/pet-desktop && git status / git rev-parse HEAD / git log
```

修改文件：

* 无（Phase 0 禁止改业务代码）

新增文件：

* docs/ARCHITECTURE.md（架构审计，15 节）
* docs/DEVELOPMENT_LOG.md（本文件）
* docs/TEST_REPORT.md（初始状态：原项目无测试）
* docs/KNOWN_ISSUES.md（9 条已知问题）

删除文件：

* 无

### 修改原因

- 选 `D:\pet-desktop` 作为项目根（任务书建议位置之一，路径最短清晰）。
- 克隆走 ghfast.top 镜像：GitHub 直连在本机网络下 443 超时，镜像可用；此事实记入 KNOWN_ISSUES KI-05。
- Python 环境决策：不新装 Python（任务书 §0.6），复用 uv 已有的 cpython 3.11.15；虚拟环境 Phase 1 建到 D:\pet-desktop\.venv。

### 遇到的问题

1. GitHub 直连克隆超时（21s 后 Failed to connect）。
2. 首次镜像克隆超时重试期间出现"D:\pet-desktop already exists"但 bash/Python 均查不到该目录的幽灵状态。
3. PATH 无真实 Python / pip。

### 根因

1. 本机网络无法直连 github.com:443（国内常见）。
2. 第一次克隆进程在超时窗口内创建了目录又被清理竞争干扰；最终确认目录已不存在，重新克隆到 D:\pet-src 成功后同盘 mv 归位，规避路径锁。
3. 系统只装了 Microsoft Store python 存根；真实解释器由 uv/anaconda 管理，不在 PATH。

### 解决方案

1. 使用 `https://ghfast.top/<原地址>` 镜像克隆成功。
2. 先克隆到 D:\pet-src\pet-desktop，再 `mv` 到 D:\pet-desktop（同盘瞬时移动），随后验证 git 状态干净。
3. Phase 1 用 `uv venv --python 3.11.15` 在项目内建虚拟环境。

### 验证

```text
git status        → working tree clean, branch master up to date with origin/master
git rev-parse HEAD → 5f0afa57f4a7f19b8460f5e97f4c575375dea38b
git log --oneline  → 仅 1 个 commit（Initial commit: Clippy Desktop Pet）
```

代码通读结果：全部 9 个 .py（2334 行）+ README + 3 个启动脚本 + .gitignore + clippy.html 均已完整阅读，要点写入 ARCHITECTURE.md。

### 回归

无（Phase 0 未改代码）。

### 当前状态

- 仓库：D:\pet-desktop，master @ 5f0afa5，工作区干净（除本次新增 docs/）。
- 关键发现：
  1. 素材全缺（sheet/animations.json 被 .gitignore 排除）→ 基线运行必须先解决（KI-01）。
  2. 渲染双轨：WebEngine（主）+ 原生 PyQt5/PIL（legacy），43 组 Clippy 动画数据内嵌在 clippy.html，与 README 的 animations.json 格式同构，可导出复用。
  3. WebEngine 唯一用途是角色渲染（全库已搜索确认），原生轨接管后可删 → 低资源核心收益。
  4. 待删：ai_engine.py、calendar_service.py、ChatDialog、openai/google 依赖、C:\Users\clara 硬编码脚本。
  5. 可复用：窗口骨架/拖动/缩放/托盘/气泡/逐帧链式定时器/winsound 音效/Config 机制。
  6. 原项目无自动化测试。

### 下一步

Phase 1：建立基线。
1. `uv venv .venv --python 3.11.15`（D 盘），`pip install PyQt5 Pillow pytest`（PIP_CACHE_DIR 指 D 盘）。
2. 解决 sprite sheet 缺失（自备或程序化生成占位角色 sheet，坐标与 animations.json 对齐）。
3. 启动原项目（WebEngine 版）目视验证：显示/拖动/缩放/动画/右键/睡眠/提醒。
4. 记录 BASELINE_COMMIT、依赖版本、原版 Idle CPU/RAM。
5. 提交 baseline commit：`chore: establish project baseline`。

---

## 2026-08-12 (二) - Phase 1：建立可重复、可测量的原项目 Baseline

### 目标

在不修改原业务代码的前提下，建立可启动、可人工验收、可测 CPU/RAM、可重复复现的原项目基线。不提前实现后续功能。

### 开始状态

- Git：HEAD=7170124（Phase 0 docs commit），上游基线 5f0afa5，工作区干净。
- UPSTREAM_BASELINE_COMMIT=5f0afa5，PHASE0_DOC_COMMIT=7170124（已记入 docs/baseline/baseline_environment.txt）。
- 依赖：未安装；venv：不存在；素材：缺失（KI-01）。

### 实际操作

执行过的重要命令：

```text
# 会话级环境变量（每个新终端都先执行，未写系统永久变量）
export UV_CACHE_DIR=D:/pet-desktop/.cache/uv PIP_CACHE_DIR=D:/pet-desktop/.cache/pip
export TEMP=D:/pet-desktop/.tmp TMP=D:/pet-desktop/.tmp
uv venv .venv --python 3.11.15                    → D:\pet-desktop\.venv（已验证解释器路径在 D 盘）
uv pip install --python .venv/Scripts/python.exe PyQt5 PyQtWebEngine Pillow \
    openai google-api-python-client google-auth-oauthlib pytz pytest psutil
uv pip list --python .venv/Scripts/python.exe     → 真实版本记入 docs/baseline/baseline_environment.txt
.venv/Scripts/python.exe scripts/gen_synthetic_assets.py   → sheet 3348x3162 + animations.json（43组/1227帧，校验通过）
.venv/Scripts/python.exe scripts/smoke_baseline.py         → 19 PASS / 1 FAIL
.venv/Scripts/python.exe scripts/measure_baseline.py       → 四场景进程树采样 358 样本，约 6 分钟
```

修改文件：

* `.gitignore` — 追加 `.venv/ .cache/ .tmp/ logs/`（环境卫生，任务书 §25 允许；原文件已有 assets 素材排除，synthetic PNG 天然不进库）

新增文件：

* `scripts/gen_synthetic_assets.py` — synthetic sheet 生成 + clippy.html ANIMS 机械导出（不改坐标/duration/命名，导出后逐组校验帧数与抽验坐标）
* `scripts/smoke_baseline.py` — 原程序功能性 smoke（真实构建 PetWindow，走原事件处理器）
* `scripts/measure_baseline.py` — 进程树资源采样器（含 Chromium 子进程）
* `requirements-baseline.txt` — 实测可用版本清单（KI-06 处置）
* `docs/baseline/baseline_environment.txt` / `baseline_smoke_test.md` / `baseline_process_metrics.txt` / `baseline_process_metrics.json` / `smoke_output.txt`

删除文件：无。业务代码改动：无（git diff 确认 9 个 .py 原样）。

### 修改原因

- 依赖按"全部 import + README + 启动需要"确定最小集：主轨需要 PyQt5+PyQtWebEngine；openai/google/pytz 是 ai_engine/calendar_service 的模块级 import，main.py 启动路径必然经过（Phase 1 不得绕过，任务书 §4）；pytest/psutil 为测量与后续测试框架。
- synthetic 素材部署到 `~/desktop-pet/assets/`（C 盘，460KB）：原代码 ASSETS_DIR 固定指向用户目录（KI-02），Phase 1 禁止改业务代码改路径，只能按原预期路径放置；占用极小且已记录。
- 提醒验证用 `reminder.tick(31*60)` 直接喂累计秒数越过 30min 阈值：不改默认代码逻辑、不需等 30 分钟、验证后立即结束进程（任务书 §10 最小测试配置）。

### 遇到的问题

1. 首次 smoke 中"角色可见 FAIL"——检查时机早于 sheet 异步加载完成。
2. 滚轮缩放在真实 wheelEvent 下抛 TypeError。
3. `du`/`find` 遍历 C 盘 AppData 大目录超时。
4. 上游无 requirements 且模块级 import openai/google——缺任何一个 main.py 直接 ImportError。

### 根因

1. 测试脚本缺陷：sheet 加载是异步的，固定 pump 4s 不够；改为轮询 `sheet !== null`（最长 20s）。
2. **上游真实 bug（KI-11）**：`wheelEvent` 把 float 传给 `setGeometry`，scale 非整数时必现；异常在 `setScale()` JS 下发之前抛出，导致窗口/webview 尺寸错位。Phase 1 按约束不修。
3. 工具选择问题：改用目录一层 `ls -lt` 时间戳判断写入归属，不做全树遍历。
4. 上游代码结构如此；已装 openai==3.0.0、google-api-python-client==2.198.0 等保证原版可启动。

### 解决方案

1. smoke 脚本改轮询等待，复跑全绿（该项转 PASS）。
2. KI-11 登记为 🔴，留待 Phase 2 渲染轨接管时消除。
3. C 盘污染判定改证据法：`LOCALAPPDATA/uv/cache` 顶层时间戳全部为 7/30、8/11 历史遗留 → 今日 0 写入。
4. 完整安装原版启动所需全部依赖。

### 验证

```text
git status                  → 仅 .gitignore 修改 + scripts/ docs/ requirements-baseline.txt 新增，业务 .py 零改动
smoke_baseline.py           → 19 PASS / 1 FAIL（KI-11）
measure_baseline.py         → 四场景完成，358 样本，进程数恒为 3（主进程+2 Chromium 子进程）
```

Baseline 资源实测（进程树求和，含 Chromium 子进程；详见 TEST_REPORT.md）：

| 场景 | Avg CPU | Peak CPU | Avg RSS | Peak RSS |
|---|---|---|---|---|
| idle 1min | 9.77% | 38.4% | 402.6 MB | 405.9 MB |
| idle 5min 累计 | 7.74% | 38.4% | 311.6 MB | 408.6 MB |
| 动画播放 | 8.91% | 16.9% | 169.6 MB | 191.2 MB |
| 对话框+提醒 | 15.42% | 67.6% | 136.3 MB | 150.3 MB |

### C 盘污染检查

- .venv → D:\pet-desktop\.venv ✓；uv cache → D:\pet-desktop\.cache\uv ✓；pip 未使用（uv 安装）；TEMP/TMP → D:\pet-desktop\.tmp ✓
- C:\Users\13772\AppData\Local\uv\cache：全部历史遗留（7/30、8/11），今日 0 写入 ✓
- C:\Users\13772\desktop-pet：460KB（原代码固定运行时路径，非缓存）
- C 盘剩余：1.2G，与 Phase 0 相同 ✓

### 当前状态

- 原项目可在本机重复启动：`.venv/Scripts/python.exe main.py`（素材已就位）。
- KI-01 状态更新为"已用 synthetic asset 解决机制验证，真实素材永久 BLOCKED"；新增 KI-10、KI-11。
- ARCHITECTURE.md 修正一处 Phase 0 判断（wheelEvent 并非可直接复用，含 float bug）。

### 下一步

Phase 2：建立正式测试框架（tests/ + pytest 配置，处理 KI-07 的 .gitignore 放行）+ 程序日志基础。**不提前删除 AI Chat / Calendar。**

---

## 2026-08-12 (三) - Phase 2：正式测试框架 + 测试基础设施 + 程序日志基础

### 目标

在不开发产品功能的前提下，建立正式 pytest 测试框架、可复用测试基础设施、程序日志基础，为 Phase 3 起的每次业务修改提供回归保护。**不删除 AI/Calendar/WebEngine，不切 legacy 渲染，不重构 Reminder。**

### 开始状态

- Git：HEAD=1d89c85（Phase 1 baseline + smoke 刷新），工作区干净。上游基线 5f0afa5。
- 测试：无正式测试套件（仅 Phase 1 ad-hoc smoke 脚本）。
- 日志：无（程序无任何 logging 接入）。

### 实际操作

执行过的重要命令：

```text
# Git Fresh Check（每阶段开始必做）
git status / git rev-parse HEAD / git log --oneline -3 / git diff --stat
  → HEAD=1d89c85, working tree clean

# 定位 .gitignore 对 tests/ 的影响（KI-07 根因）
git check-ignore tests                      → exit=1（tests/ 本身未被忽略）
git check-ignore tests/test_example.py      → exit=0（被忽略！）
git check-ignore -v tests/test_example.py   → .gitignore:24:test_*.py（全局规则，无目录锚定）

# 逐文件读源码做 characterization（config.py / reminder_service.py / main.py / pet_window_web.py / clippy.html）
# 数据事实核查（animations.json：43 组 / 1227 帧 / 恰 1 个 duration=0 帧 / 全帧对齐 124x93 网格）
# GUI 构造可行性探测（见"遇到的问题"，probe_offscreen*.py 共 9 个探针，均在 .tmp/ 未入库）

# 正式测试（venv 内 pytest 9.1.1）
.venv/Scripts/python.exe -m pytest tests/unit -q          → 77 passed, 6.04s
.venv/Scripts/python.exe -m pytest tests/integration -q   → 3 passed, 0.65s
.venv/Scripts/python.exe -m pytest tests/smoke -q         → 9 passed, 1 xfailed, 5.43s
.venv/Scripts/python.exe -m pytest tests -v               → 89 passed, 1 xfailed, 6.25s

# 原 Baseline Smoke 回归
.venv/Scripts/python.exe scripts/smoke_baseline.py        → 19 PASS / 1 FAIL（与基线一字不差）

# 日志接入实测
.venv/Scripts/python.exe main.py（后台启动 8s）→ logs/app.log 写入 startup 行 ✓

# 业务代码零改动确认
git diff 5f0afa5 --stat -- config.py pet_window_web.py ... sounds.py → 空（8 个业务文件全零改动）
```

修改文件：

* `.gitignore` — 全局 `test_*.py` 改为目录锚定 `/test_*.py`（放行 tests/，KI-07 根因修复）
* `main.py` — 入口 wrapper 接入 applog（behavior-preserving：异常记录后原样 re-raise，退出码不变）

新增文件：

* `pytest.ini` — testpaths=tests；markers：unit/integration/gui/baseline/smoke；`--strict-markers`
* `tests/conftest.py` — D 盘 temp 隔离（TEMP/TMP→.tmp/tests，`isolated_config` monkeypatch CONFIG_DIR，`qapp` 单例）
* `tests/smoke/conftest.py` — `pet_window` fixture（真实平台、构造不 show、隐藏 tray）
* `tests/unit/test_config.py` — Config characterization（默认值/持久化/损坏回退，10 tests）
* `tests/unit/test_animation_metadata.py` — 动画元数据（43 组/帧结构/网格对齐/duration，基于真实 HTML 源）
* `tests/unit/test_animation_selection.py` — ANIM_* 分组与 _random_anim 选择逻辑（不构造 GUI）
* `tests/unit/test_reminder_service.py` — Reminder 当前行为（tick 驱动/触发/禁用/日历，16 tests）
* `tests/unit/test_applog.py` — 日志基础（文件创建/rotation 配置/幂等/不可写降级）
* `tests/unit/test_paths.py` — 路径模块（无 C 盘硬编码）
* `tests/unit/test_test_environment.py` — 测试环境自检（temp 在 D 盘/产物被 git 忽略）
* `tests/integration/test_subsystem_wiring.py` — Reminder+Config 持久化联动 / animations.json 与 HTML 源一致性
* `tests/smoke/test_gui_smoke.py` — GUI 构造 smoke（真实平台，9 tests）
* `tests/smoke/test_ki11_wheel_zoom.py` — KI-11 自动化（strict xfail，稳定 XFAIL）
* `applog.py` — 日志基础（stdlib logging + RotatingFileHandler，D:\pet-desktop\logs\app.log）
* `paths.py` — 统一路径常量（project root/log dir/temp dir，无 C 盘硬编码）

删除文件：无。业务代码改动：仅 main.py 入口 wrapper（+26/-1，纯日志接入）。

### 修改原因

- `.gitignore` 全局 `test_*.py` 规则（Phase 0 预判的 KI-07）经 `git check-ignore -v` 证实会忽略 `tests/test_example.py`，导致正式测试文件无法入库。改为 `/test_*.py`（目录锚定）仅拦截根目录散落测试，放行 tests/。
- `main.py` 接入日志是唯一的最小侵入点：入口 wrapper 记录启动/退出/未捕获异常，异常原样 re-raise 保证退出码与上游一致；业务代码（pet_window_web.py 等 8 个文件）零改动，`git diff 5f0afa5` 验证为空。
- GUI 测试用真实平台而非 offscreen（见"根因"第 1 条）；`QMenu.exec_` 用 monkeypatch 拦截（同 Phase 1 ad-hoc smoke 技术）避免阻塞。

### 遇到的问题

1. GUI smoke 首次探测 segfault（exit 139）。
2. 需确认 ChatDialog/Calendar 构造是否触发真实网络请求。
3. animations.json 存在 duration=0 帧，不能盲目断言 `duration>0`。

### 根因

1. **offscreen 平台下 `QWebEngineView.page()` 必 segfault**——Chromium 内核需要真实 OpenGL context，offscreen 默认不提供（`AA_ShareOpenGLContexts`+软件 GL 标志均无效）。经 probe_offscreen1~10 逐步二分定位：崩溃点精确在 `web.page()` 访问，与 `setBackgroundColor` 无关；真实 windows 平台全生命周期（构造→page()→正常退出）exit 0。故 GUI 测试改用真实平台、构造但不 show。
2. ChatDialog 构造仅接线控件，`.chat()` 从未被调用 → 无 OpenAI 请求；`~/desktop-pet/credentials/` 不存在 → `calendar.authenticate()` 安全返回 False，无 OAuth。两者均经代码阅读+实测确认。
3. 上游真实数据：`IdleSideToSide[25]` 帧 duration=0（43 组中恰 1 帧）。characterization test 按真实情况刻画，不为绿而改断言。

### 解决方案

1. GUI 测试全部在真实平台运行，`pet_window` fixture 构造后不 show、teardown 隐藏 tray 再 close，避免扰民。
2. 网络边界在 characterization 层明确标注 NOT TESTED（同 Phase 1 原则）。
3. duration 断言改为"非负 + 网格对齐"，并单独记录唯一 0-duration 帧的存在。

### 验证

```text
pytest tests -v                              → 89 passed, 1 xfailed, 6.25s（KI-11 strict XFAIL 稳定复现）
scripts/smoke_baseline.py                    → 19 PASS / 1 FAIL（与 Phase 1 基线一字不差，唯一 FAIL 仍为 KI-11）
main.py 后台启动 8s                          → logs/app.log 写入 "startup: pet-desktop launching (python 3.11.15)"
git diff 5f0afa5 --stat -- <8 业务 .py>      → 空（业务代码相对上游零改动）
git check-ignore tests/unit/__pycache__/...  → 命中 __pycache__/ 规则，缓存不入库
安全扫描（grep api_key/secret/token/…）       → 仅空字符串断言 + 已忽略 .pyc，无真实密钥
```

### C 盘污染检查

- 测试 temp 全部经 conftest 指到 `D:\pet-desktop\.tmp\tests\`；TEMP/TMP 在 conftest import 时重设。
- 探针脚本 probe_offscreen*.py 均在 `.tmp/`（已 gitignore），未入库、未写 C 盘。
- `~/desktop-pet/`（C 盘）仅 Phase 1 的 460KB synthetic sheet，本阶段 0 新增。
- C 盘剩余仍 1.2G，无变化。

### 当前状态

- 正式测试框架就位：89 passed + 1 xfailed，unit/integration/smoke 三层，markers 已注册。
- 程序日志基础就位：applog.py + paths.py，main.py 已接入，实测写盘。
- KI-11 已自动化（strict xfail），修复后将强制 XPASS 失败提醒移除标记。
- KI-07（.gitignore 忽略测试）已根因修复。
- 业务代码相对上游基线 5f0afa5 零改动。

### 下一步

Phase 3：按任务书推进（删除 AI Chat / Calendar / WebEngine，切换渲染轨等）。**本阶段不执行。**

---

## 2026-08-12 (三) - Phase 3：删除 AI Chat / OpenAI

### 目标与边界

只删除 AI Chat/OpenAI。保留 Google Calendar、Reminder、WebEngine 主渲染轨、拖动/缩放/睡眠/气泡/托盘等行为；不提前做 Phase 4 或渲染器迁移。

### Red → Green

先新增 `tests/unit/test_ai_removal.py` 并调整 GUI/config 测试，首跑得到 **7 failed, 16 passed**：失败准确覆盖 `ai_engine.py`、OpenAI 配置、AI client、Settings 控件与菜单入口。实现完成后同一组变为 **23 passed**。

### 实际修改

- 删除 `ai_engine.py`；两个窗口实现同步删除 `AIEngine`、`ChatDialog`、AI client、聊天入口与聊天音效。
- Settings 删除 API Key/Model；欢迎语删除 API key 引导。
- 双击角色保留为纯本地挥手问候；托盘双击改为显示角色并挥手，不再打开聊天。
- `config.py` 删除 OpenAI/personality 默认键和访问属性，将角色名键从 `ai_name` 迁移为 `pet_name`；加载旧配置时保留角色名、剔除 AI 遗留键并重写，防止旧 API key 继续留在磁盘。
- 新建当前 `requirements.txt`，不含 OpenAI；`requirements-baseline.txt` 保留历史环境事实。
- 从项目 `.venv` 实际卸载 `openai==3.0.0`，`importlib.util.find_spec('openai')` 返回 `None`；官方 OpenAI 文档检索未改变本地验收边界。
- smoke/性能脚本移除 ChatDialog 调用；baseline 历史结果不再被后续 smoke 覆盖。
- README 与架构、测试、已知问题文档同步。

### 验证

```text
pytest AI-removal/config/GUI target → 23 passed
pytest tests/unit -q               → 81 passed
pytest tests/integration -q        → 3 passed
pytest tests/smoke -q              → 9 passed, 1 xfailed
pytest tests -q                    → 93 passed, 1 xfailed
scripts/smoke_baseline.py          → 19 PASS / 1 FAIL（仅 KI-11）
```

首次 smoke 因终端 GBK 无法输出提醒 emoji 中断；设置 `PYTHONUTF8=1` 后完整执行。另发现 smoke 受上次持久化的 half-step scale 影响会偶尔绕过 KI-11，已在 harness 中固定整数起点，确保该已知问题稳定复现；未修改生产缩放逻辑。

### 下一步

Phase 4：删除 Google Calendar/OAuth 及其依赖。尚未执行。

---

## 2026-08-12 (三) - Phase 4：删除 Google Calendar / OAuth

### 范围

只删除 Google Calendar/OAuth 及 Reminder 的会议分支；不提前实现 Phase 5 的通用本地提醒，不切换 WebEngine 渲染轨。

### Red → Green

先新增 Calendar 删除边界测试并调整 GUI/config 期望，首跑 **8 failed, 17 passed**。实现后 Calendar/config/Reminder/GUI 针对性集合为 **36 passed**。

### 修改

- 删除 `calendar_service.py`。
- 两套窗口删除 CalendarService、授权初始化、Settings Calendar 组、托盘/右键日程入口和会议回调。
- `reminder_service.py` 删除 Calendar 参数、15 分钟检查分支、会议去重集合与会议 callback；水提醒逻辑保持。
- `config.py` 删除 OAuth 路径常量和 Calendar 默认键；旧 `calendar_*` 加载后自动剔除并重写。
- 当前 `requirements.txt` 和项目 venv 删除 `google-api-python-client`、`google-auth-oauthlib`、`pytz`；三项模块探测均为 `None`。
- 不自动删除用户真实 OAuth 文件，避免越权破坏用户数据。
- README、测试脚本及四份文档同步。

### 验证

```text
targeted Calendar/config/Reminder/GUI → 36 passed
pytest tests/unit -q                  → 81 passed
pytest tests/integration -q           → 3 passed
pytest tests/smoke -q                 → 9 passed, 1 xfailed
pytest tests -q                       → 93 passed, 1 xfailed
scripts/smoke_baseline.py             → 20 PASS / 1 FAIL（仅 KI-11）
```

### 下一步

Phase 5：将旧喝水 Reminder 重构为本地日期+时间提醒。尚未执行。

---

## 2026-08-12 (三) - Phase 5：本地日期+时间提醒

### 范围

将固定间隔喝水提醒替换为完全本地的单次提醒：用户填写内容、日期和时间，可查看与删除；不接云服务、不提前做 Pocket。

### Red → Green

先把 Reminder 测试改写为新契约，首跑得到 **2 failed, 10 passed, 14 errors**，失败覆盖新构造参数、CRUD、持久化、一次性到期语义与配置遗留。实现后全套为 **100 passed, 1 xfailed**。

### 修改

- `reminder_service.py` 新增 Reminder 数据模型、本地 JSON 持久化、排序 CRUD、损坏数据容错、next-due、一次性触发、重启防重与 snooze。
- 新增 `reminder_ui.py`：Add Reminder 采集内容/日期/时间；My Reminders 展示待办并删除。
- WebEngine 主窗口与原生备用窗口同步接入：托盘/右键新增 Add Reminder、My Reminders；到期时 ALERT 动画、提示音和内容气泡。
- 删除 5 秒轮询，改为最近到期项的 `QTimer(singleShot=True)`；应用恢复 Active 时补查睡眠期间到期项。
- 删除喝水设置、回调、音效命名和配置默认值；旧 `water_*` 键启动后自动从磁盘清理。
- smoke 测试的运行数据改到 `.tmp/smoke/`，提醒测试不触碰用户真实文件；原 Phase 4 证据保持不变。

### 验证

```text
pytest tests/unit tests/integration -q → 89 passed
pytest tests/smoke -q                 → 11 passed, 1 xfailed
pytest tests -q                       → 100 passed, 1 xfailed
scripts/smoke_baseline.py             → 20 PASS / 1 FAIL（仅 KI-11）
```

### 下一步

Phase 6：实现 Pocket 引用型数据层。尚未执行。

---

## 2026-08-12 (三) - Phase 6：Pocket 引用型数据层

### 范围

只实现 Pocket 的领域模型与本地持久化；不接窗口、不实现拖入/拖出，也不进行真实文件复制、移动或删除。

### Red → Green

先新增 `test_pocket_service.py`，首跑在收集阶段按预期因模块不存在失败。实现后 12 项 Pocket 契约全绿，全套增至 **112 passed, 1 xfailed**。

### 修改

- 新增 `PocketItem`：`id/path/name/item_type/added_at`，并提供动态 `exists` 状态。
- 新增 `PocketService`：加入文件/目录、路径去重、列出、移除引用、清理失效引用、重启持久化。
- 路径规范为绝对路径，Windows 大小写差异不会产生重复条目。
- `pocket.json` 使用临时文件 + replace 写入；损坏根数据回退为空，坏条目跳过。
- 测试明确验证源文件内容不变且没有任何副本产生。

### 验证

```text
pytest tests/unit/test_pocket_service.py -q → 12 passed
pytest tests -q                             → 112 passed, 1 xfailed
scripts/smoke_baseline.py                   → 20 PASS / 1 FAIL（仅 KI-11）
```

### 下一步

Phase 7：让 PetWindow 接收文件/目录拖入并写入 Pocket，引出 RECEIVE 动画。尚未执行。

---

## 2026-08-12 (三) - Phase 7：拖入角色加入 Pocket

### 范围

在两个 PetWindow 实现本地文件/目录拖入，调用 Phase 6 Pocket 引用服务并展示接收反馈；不实现 Pocket 列表窗口和拖出。

### Red → Green

先扩充 GUI smoke，得到 **3 failed, 10 passed**：窗口未持有 Pocket、未启用 drop、事件落到 Qt 默认实现。实现后新增 GUI/边界测试全部通过，全套 **115 passed, 1 xfailed**。

### 修改与验证

- `setAcceptDrops(True)`；dragEnter 只接受存在的本地 file URL。
- drop 支持文件和目录批量加入、重复识别和部分失败；源文件不复制、不移动。
- WebEngine 轨播放 `Save` 接收动画并显示 Pocket 结果气泡；原生轨使用 alert fallback。
- smoke fixture 隔离 `POCKET_FILE`；脚本真实驱动 drop handler，验证 2 个引用且源文件内容不变。

```text
pytest tests -q                   → 115 passed, 1 xfailed
scripts/smoke_baseline.py         → 21 PASS / 1 FAIL（仅 KI-11）
```

### 下一步

Phase 8：实现 Pocket 列表窗口与右键操作。尚未执行。

---

## 2026-08-12 (三) - Phase 8：Pocket 列表窗口

### 范围与修改

- 新增 `PocketDialog`，展示文件/目录引用及 missing 状态。
- 提供打开、资源管理器定位、复制路径、移除引用、清理失效引用；双击打开，右键菜单提供常用项。
- 主/备用 PetWindow 的托盘与右键菜单均新增 Pocket 入口。
- `PocketService.get()` 为 UI 通过稳定 ID 取条目，不让 UI 持有列表索引。
- 删除/清理操作只改 JSON；测试确认原文件仍在。剪贴板在测试中用 fake 隔离，Open/Explorer 不实际触发。

### 验证

```text
pytest Pocket service + GUI targeted → 27 passed
pytest tests -q                      → 117 passed, 1 xfailed
scripts/smoke_baseline.py            → 21 PASS / 1 FAIL（仅 KI-11；菜单含 Pocket）
```

### 下一步

Phase 9：从 Pocket 用标准 `QMimeData` file URL 拖出到 Explorer。尚未执行。

---

## 2026-08-12 (三) - Phase 9：从 Pocket 拖出

### 修改

- 新增 `PocketListWidget` 并启用 drag。
- 有效引用转换为标准本地 file URL，`QDrag.exec_(Qt.CopyAction)` 交由 Explorer/Desktop 处理。
- missing 引用不生成 mime data，空选择不启动 QDrag。
- 无 shutil、无源文件写入、无 Pocket 数据变化。

### 验证

```text
pytest tests -q → 120 passed, 1 xfailed
```

自动化验证 URL 的本地路径往返、CopyAction 源码边界、源文件仍存在与 missing 拒绝。真实鼠标拖到 Explorer 的端到端人工体验留 Phase 17。

### 下一步

Phase 10：实现显式“复制到 / 移动到”文件操作服务与冲突/异常报告。尚未执行。

---

## 2026-08-12 (三) - Phase 10：复制到 / 移动到

### 修改

- 新增 `file_ops.py` 与结构化 OperationReport。
- 文件/目录复制和移动；默认同名自动编号，可显式 skip，永不覆盖。
- 缺失源、非法目标、OS 错误逐项报告；批量部分失败继续执行。
- 拒绝目录复制/移动进自身后代。
- Pocket UI 增加 Copy To / Move To；移动成功同步引用到真实新路径。

### 验证

```text
pytest tests/unit/test_file_ops.py -q → 10 passed
pytest tests -q                       → 132 passed, 1 xfailed
```

所有真实文件操作仅在 `D:\pet-desktop\tests\.tmp\` 隔离目录内执行；覆盖文件、目录、冲突、移动、缺失源、坏目标、部分失败、自包含保护与 Pocket 引用同步。

### 下一步

Phase 11：常用目的地（favorites）。尚未执行。

---

## 2026-08-12 (三) - Phase 11：常用目的地

新增 `destinations.py` favorites 持久化；支持已有目录加入、去重、重启、移除引用、missing 状态和损坏文件回退。Pocket UI 增加收藏目录选择与快捷 Copy/Move；删除收藏不删除目录。

```text
pytest tests/unit/test_destinations.py -q → 7 passed
pytest tests -q                          → 140 passed, 1 xfailed
```

下一步 Phase 12：记录最近目的地（去重置顶、上限 10、清空）。尚未执行。

---

## 2026-08-12 (三) - Phase 12：最近目的地

成功 Copy/Move 后记录目标目录，重复路径移到首位且不重复，历史上限 10；UI 可直接 Copy/Move to Recent 或清空历史。失败/取消不记录，missing 不执行，清空不影响 favorites 与磁盘目录。

```text
pytest destinations + GUI targeted → 31 passed
pytest tests -q                    → 145 passed, 1 xfailed
```

下一步 Phase 13：获取当前前台 Explorer 目录并作为快捷目标。尚未执行。

---

## 2026-08-12 (三) - Phase 13：当前 Explorer 目录

实现 foreground HWND → Shell.Application window 精确匹配，只返回真实存在目录；无 Explorer/虚拟位置/COM 失败返回 None，不伪造 fallback。Pocket 新增 Copy/Move to Explorer，成功后进入 recents。未新增 pywin32/comtypes 依赖。

```text
pytest explorer + GUI targeted → 25 passed
pytest tests -q                → 150 passed, 1 xfailed
```

下一步 Phase 14：Windows 文件事件监听。尚未执行。

---

## 2026-08-12 (三) - Phase 14：Windows 文件事件

新增 ReadDirectoryChangesW 事件监听与 FILE_NOTIFY_INFORMATION 解析；仅对用户拖入 Pocket 的目录非递归监听，无轮询/全盘扫描。重复 watch 去重，退出 CancelIoEx + join。事件只报告 Windows 的 added/removed/modified/rename 事实，不推断来源。

```text
pytest tests/unit/test_file_watch.py -q → 3 passed
pytest tests -q                         → 153 passed, 1 xfailed
```

下一步 Phase 15：统一 EventDispatcher / AnimationController，将 Reminder/Pocket/FileOperation/WindowsEvent 映射到动画及 fallback。尚未执行。

---

## 2026-08-12 (三) - Phase 15：事件到动画

新增 typed AppEvent、Qt EventDispatcher 与 AnimationController fallback。Reminder、Pocket Receive、File Copy/Move、Windows change 全部接入；监听线程通过 signal 回 UI。WebEngine 轨使用具体素材动画，原生备用轨保留 coarse fallback。

```text
pytest tests/unit/test_events.py -q → 3 passed
pytest tests -q                    → 157 passed, 1 xfailed
```

下一步 Phase 16：完整原生动画轨接管、移除 WebEngine/Chromium、修复 KI-11 并做资源优化。尚未执行。

---

## 2026-08-12 (三) - Phase 16：原生渲染接管与资源优化

### 修改

- main 切到 pet_window；删除 pet_window_web.py、clippy.html、WebEngine 依赖并从 venv 卸载。
- animations.json 正式跟踪为 43 组唯一源；原生 Pillow 裁帧 + Qt 绘制。
- 事件动画播一轮回 RestPose，idle 15–30s 单次小动作；LRU 帧缓存上限 96。
- magic pink 去色向量化；无自备 sheet 时动态生成中性原创占位。
- 原生缩放按整数窗口尺寸，KI-11 修复并摘除 strict xfail。
- GUI 测试恢复 offscreen，不再需要真实平台 Chromium context。

### 验证

```text
pytest tests -q                   → 159 passed（0 xfail）
scripts/smoke_native.py           → 15 PASS / 0 FAIL
scripts/measure_native.py (30s)   → avg CPU 1.25%, peak 3.0%, avg RSS 78.7MB, peak 79.5MB, 1 process
PyQt5.QtWebEngineWidgets spec     → None
```

下一步 Phase 17：完整回归与人工验收。尚未执行。

---

## 2026-08-12 (四) - Phase 17：完整回归与真实平台验收

### 验收与修正

- 新增 `scripts/acceptance_phase17.py`，全部读写隔离在 `.tmp/tests`；真实 Windows 平台 9 PASS / 0 FAIL。
- 真实 `ReadDirectoryChangesW` 捕获 added/modified/renamed_from/renamed_to/removed；真实复制、移动、Reminder、Pocket 引用全部通过。
- 用实际前台 Explorer 窗口核验 Shell COM，返回精确存在目录；中文路径可用。
- 目视检查原生 neutral placeholder 截图，透明窗口、角色与名称均正常。
- 60 秒稳定性：1 进程，avg CPU 1.35%、peak 3.0%，avg RSS 82.0MB、peak 87.0MB。
- 验收发现并修正路径债务：配置与运行数据迁至项目/可执行文件旁 `data/`；删除三个硬编码原作者路径的旧启动脚本。
- 真实跨窗口 Pocket 鼠标拖放因桌面自动化未提供 Qt 窗口几何而记为 BLOCKED；标准 file URL、CopyAction 与源文件不移动继续由自动化覆盖，不伪报人工 PASS。

### Fresh verification

```text
pytest tests/unit -q          → 136 passed
pytest tests/integration -q   → 2 passed
pytest tests/smoke -q         → 24 passed
pytest tests -q               → 162 passed
acceptance_phase17.py         → 9 PASS / 0 FAIL
```

下一步 Phase 18：PyInstaller clean build、独立 EXE 启动验证与 release 交付。

---

## 2026-08-12 (五) - Phase 18：Windows 打包与发布

### 实现

- `pet-desktop.spec`：PyInstaller 6.15 Windows x64 one-folder，显式打包动画元数据并排除 WebEngine。
- 冻结态区分 bundle 只读资源与 EXE 旁用户目录，自定义 `assets/clippy_sheet.png` 可直接替换。
- `build_release.ps1`：路径边界校验、全量测试、clean build、release 整理、ZIP、SHA-256 manifest；所有 build/dist/release/cache/temp 在 D 盘。
- `verify_release.ps1`：从 ZIP 解压的新副本启动黑盒验收。
- 新增 packaging contract 测试与 `requirements-dev.txt`。

### 最终发行结果

```text
pytest tests -q                  → 166 passed
clean build                      → PASS
unpacked one-folder             → 148 files / 109.5 MB
DesktopPet-windows-x64.zip       → 45,788,195 bytes
SHA-256                          → d9a00cd6f1095c25c618e19e724615a07dd8d52e5465bde89b8429b7ee119c06
extracted ZIP black-box          → PASS（1 process, responsive, logs/assets/catalog OK, WebEngine files 0）
```

Phase 0–18 全部完成。Pocket 跨窗口鼠标拖放仍保留 Phase 17 已记录的人工 BLOCKED 项，不把底层自动化覆盖冒充人工体验结论。

### 2026-08-13 后续验收夹具

重新用 Windows Computer Use 尝试独立顶层 Pocket + 唯一 Explorer 目标。控件树可读，但 Qt 窗口仍不提供输入几何，且 drag API 只能在同一个目标窗口内定义起止坐标，不能安全伪造跨应用落点。新增 `scripts/manual_drag_acceptance.py`：自动准备隔离源/目标并在用户一次真实拖放后检查 copy 存在、source 保留，输出机器可读 PASS/FAIL。

用户随后完成真实鼠标拖放；`.tmp/tests/phase17_drag_result.json` 返回 `PASS`，目标副本存在且源文件仍存在。Phase 17 最后一个人工验收项正式关闭，Phase 0–18 发布验收全部完成。

---

## 2026-08-27 - V2 重构：UX 全量重构（ux-redesign-v2 分支）

### 目标

把"功能都有但像工程 Demo、用户不知道怎么用"的版本，重构成普通用户双击 EXE 后不看 README 也会用的轻量 Windows 文件助手。**不重写底层服务，不堆新功能。**

### 关键决策

- Single Image Mode 成为首选角色方式（§5-8）：一张透明 PNG 即成桌宠；无图显示程序绘制的原创默认伙伴（无版权）。Sprite Sheet Mode 保留兼容。
- 统一 theme.py 作为唯一视觉来源（§29-30）：Win11 浅色、微软雅黑、蓝 accent、圆角 8px。
- 全局语言统一简体中文（§9）：Pocket→文件口袋，Reminder→提醒，Keluar→退出，全部去掉。
- 点击/拖动阈值（§11）：`startDragDistance()` 区分单击与拖动；单击开快捷面板，拖动移动角色。
- 快捷面板（§12）：点击角色弹出轻量浮层，显示口袋项+提醒+快捷入口。
- Pocket 非模态（§23）：`PocketWindow` show/hide 替代 `PocketDialog` exec_；多选（§18）；"复制到当前文件夹/移动到当前文件夹"为主按钮（§15）；目的地选择器（§16）。
- Explorer 主操作修复（§15，审计 D1 致命项）：打开 Pocket 时快照 Explorer 目录，避免"前台窗口是对话框自身→匹配不到"。
- 文件拖入高亮+badge+toast（§19，20，22）：拖入蓝色光圈，drop 后 toast，口袋角标。
- 提醒重做（§24，25）：快捷时间（10分钟后/1小时后/今天晚上/明天），按日期分组列表，编辑/稍后提醒/删除。
- 设置真实化（§26）：角色/行为/提醒/数据四组，每个设置真实生效。
- Shell 文件操作反馈（§36-38）：简化的 ShellWatcher + explorer 前台过滤 + debounce。
- 图标（§33）：assets/app.ico 程序绘制的伙伴图标，替换旧橙色猫脸。
- 低资源（§40）：单图模式静止时不重绘（idle 无高频 timer），动画事件结束停 timer。

### 验证

- `pytest tests -q` → **191 passed, 0 failed**
- `scripts/perf_measure.py` → 60s idle：avg CPU 0.0%，avg RSS 102.5MB，单进程，WebEngine=0
- Before/After 截图：docs/ui-before/ 与 docs/ui-after/（pet/settings/reminder-list/pocket-empty/pocket-with-files/add-reminder）
- 审计文档：docs/UX_AUDIT.md（24 项问题，含致命 D1）

### 状态

V2 重构完成，可 fresh build。下一阶段如继续做产品化增强，见 ARCHITECTURE.md §16 原则。

---

## 2026-08-27 - V2.2 紧急交互修复

### 基线与复现

本轮基线为 `8648f96ce5bc506969fc850d49b9d0430b818bcc`。用户在真实 Windows 上报告四个交互故障：普通滚轮不能可靠改变角色大小；Explorer 拖入显示禁止；普通 Explorer 删除文件后桌宠无反馈；浮动面板关闭困难且桌宠移动后停在旧位置。

初始复现还发现 ShellWatcher 的隐藏窗口在 ctypes 默认 32 位返回类型下会发生 Windows access violation。原有 fake drop 与 Qt 单元测试不能证明 OLE/UIPI 真机行为，因此本轮把自动化和真实验收分开记录。

### KI-15：真实 Explorer drag-in 被拒

- 用户现象/步骤：从 Explorer 拖文件到桌宠，鼠标显示禁止；
- 根因：入口只在 `dragEnterEvent` 接受，未在 `dragMoveEvent` 持续固定 CopyAction；日志也没有记录 MIME/action，无法区分未收到、拒绝和权限层问题；
- 修改文件：`pet_window.py`、`pocket_window.py`；
- failing test：新增 `test_drag_enter_forces_copy_action`、`test_drag_move_keeps_valid_local_file_accepted`；
- 修复：只接受存在的本地 URL，drag enter/move/drop 全程 `Qt.CopyAction + accept()`，加入 formats/URLs/proposed/possible/accepted/action/Pocket result 日志，引用口袋不移动源文件；
- fix 后 test：`pytest tests/smoke/test_v22_interactions.py -q` 通过；
- 真机结果：`docs/V22_REAL_ACCEPTANCE.md` 当前为 `NOT TESTED`，不把 fake event 记为 PASS。

### KI-16：ShellWatcher Win32 registration/lock 参数错误

- 用户现象/步骤：普通 Explorer 删除文件，桌宠没有 DELETE_FILE 动画或气泡；
- 根因：`fSources` 曾使用 `SHCNF_IDLIST=0`，却按 NewDelivery 解包；wParam/lParam 与 Lock 参数错位；64 位窗口 API 签名缺失导致隐藏窗口创建访问冲突；
- 修改文件：`shell_watcher.py`、`tests/unit/test_shell_watcher.py`；
- failing test：真实 `SHChangeNotify` 广播最初无法解码；全套运行出现 access violation；
- 修复：使用 Desktop PIDL + recursive entry，`SHCNRF_ShellLevel | SHCNRF_InterruptLevel | SHCNRF_RecursiveInterrupt | SHCNRF_NewDelivery`，Lock 正确接收 `hChange/dwProcessID/&pidls/&event_id`，显式声明 64 位 Win32 签名、非零注册检查、线程内注销和事件日志；
- fix 后 test：ShellWatcher 定向测试 `6 passed`；全套 `222 passed`；真实广播已通过 Qt signal 收到 `created`；
- 真机结果：普通 Explorer Delete 尚待 release EXE 验收，当前 `NOT TESTED`。

### KI-17：attached panel 不跟随 PetWindow

- 用户现象/步骤：打开快捷/口袋面板，拖动桌宠，面板留在旧坐标；
- 根因：PetWindow 移动只更新自身 geometry，面板仅在打开瞬间定位；
- 修改文件：`pet_window.py`、`quick_panel.py`、`pocket_window.py`；
- failing test：新增 `test_visible_quick_panel_repositions_when_pet_moves`、`test_visible_pocket_repositions_when_pet_moves`；
- 修复：统一 `moveEvent → _reposition_attached_panels → move_near(..., live=True)`，live 更新不 show/不抢焦点；左右翻转、上下边界和当前屏幕 availableGeometry 均 clamp；Pocket 增加 Esc，保留 X/复用实例；
- fix 后 test：V2.2 interaction smoke 通过；
- 真机结果：真实拖动尚待 release EXE 验收，当前 `NOT TESTED`。

### KI-18：size interaction / preview rollback

- 用户现象/步骤：大小设置缺乏明显可用入口，预览取消后视觉尺寸可能不回滚；
- 根因：wheel 默认关闭且仅改配置时不能保证 render geometry 同步；设置对话框需要 working-copy 与视觉预览分离；
- 修改文件：`pet_window.py`、`tests/smoke/test_v22_interactions.py`；
- failing test：新增 `test_scale_slider_live_updates_pet_geometry`、`test_scale_cancel_restores_original_size`、`test_scale_ok_persists`、`test_mouse_wheel_changes_size`、`test_scale_clamped_min`、`test_scale_clamped_max`；
- 修复：默认 wheel 开启、Ctrl+wheel 强制缩放，slider 50%~300% 即时更新 Character/geometry/hitbox/badge/bubble anchor，Cancel 恢复原始 scale/geometry，OK 持久化；
- fix 后 test：V2.2 interaction smoke 通过，完整套件 `222 passed`；
- 真机结果：源码版与 EXE 的肉眼缩放尚待验收，当前 `NOT TESTED`。

### 自动化结果

```text
pytest tests/smoke/test_v22_interactions.py -q  → 15 passed
pytest tests/unit/test_shell_watcher.py -q       → 6 passed
pytest tests -q --tb=short                       → 222 passed
```

自动化通过只代表代码路径与 Qt 集成边界通过；四项真实 Windows 门槛仍以 `docs/V22_REAL_ACCEPTANCE.md` 为准。

---

## 2026-08-27 - V3 工资、日历与可见像素锚点（进行中）

### 基线与研究

- V3 开始前执行 pull/status/rev-parse，实际 `BASELINE_HEAD` 为 `e1e8ade5993a702b77d56762197da1d56051d3cb`，工作区干净，目标仍是 `kaijiHou/pet-desktop` 的 `v2.2-interaction-fix`。
- 研究 [kouwenhao/salary-timer](https://github.com/kouwenhao/salary-timer)、[anneheartrecord/salary-timer](https://github.com/anneheartrecord/salary-timer)、[Silent-Blue/cn-holiday-calendar](https://github.com/Silent-Blue/cn-holiday-calendar) 及 MIT 的 [holiday-cn](https://github.com/NateScarlet/holiday-cn) / [china-mainland-calendar](https://github.com/Lancetwang/china-mainland-calendar)，结论见 `WAGE_REFERENCE_RESEARCH.md`。

### KI-19：气泡按透明矩形顶部定位

- 现象：单图透明边缘随缩放增大，气泡与角色可见轮廓之间出现大空白，靠屏幕边缘也无法翻转。
- 根因：旧实现把气泡画在 PetWindow 透明矩形顶部，未读取 RGBA alpha bounds。
- 修改文件：`character.py`、`bubble_window.py`、`pet_window.py`。
- 修复：CharacterController 缓存 `visible_alpha_bbox`；PetWindow 提供 `visible_pet_rect`/全局 rect；生产 Windows 使用不抢焦点的独立 BubbleWindow，按上/下/左右候选位置和 availableGeometry 放置，移动/缩放实时重定位。offscreen 测试后端不创建重复顶层合成以避免 Qt 平台崩溃。
- 回归测试：新增 alpha bbox 单测；原 V2.2 面板/缩放回归继续通过。真实桌面视觉验收见 `V3_REAL_ACCEPTANCE.md`，当前 `NOT TESTED`。

### Wage/Calendar 核心

- 修改文件：`wage/model.py`、`wage/storage.py`、`wage/calendar_service.py`、`wage/calculator.py`、`wage/service.py`。
- 设计：本地 JSON + temp/replace 原子写；Decimal 金额；固定 now provider；手工日期 override > 节假日数据 > 星期默认；17:30 加班、跨 25h 阈值拆分、20:00 确认餐补；日志不写工资金额。
- 测试：`tests/unit/test_wage_calculator.py` 覆盖日薪、午休、17:30 封顶、加班两档、餐补、日历优先级、损坏存储回退。

### 今日助手入口

- 修改文件：`quick_panel.py`、`wage/ui_settings.py`、`wage/ui_today.py`、`wage/ui_calendar.py`、`pet_window.py`、`character.py`。
- 核心改动：QuickPanel 显示今日状态/收入（隐私模式隐藏金额）、口袋最近 3 项、下个提醒、下班打卡/工时日历；托盘和右键菜单增加今日收入/工时日历；新增轻量 WAGE_PROGRESS/OVERTIME_START/CLOCK_OUT/MEAL_ALLOWANCE 语义动作。
- 已知限制：历史漏打卡提示、修改下班时间的完整交互和月度详情仍在补齐；真实 Explorer/鼠标验收未执行。

### V3 后续补齐：打卡修改与月历明细

- 修改文件：`wage/service.py`、`wage/ui_calendar.py`、`wage/calculator.py`、`wage/calendar_service.py`、`quick_panel.py`。
- 目标：让下班打卡不是一次性黑盒动作，日历可查看日期明细并修改下班时间，服务层暴露稳定的兼容别名供 UI/测试调用。
- 核心改动：`edit_clock_out/update_clock_out` 重新计算加班和餐补；月历展示状态、下班、加班、餐补和备注；休息日不产生加班；今日助手在已打卡后显示下班时间及加班费。
- 测试：全套 `230 passed`，UI 模块离屏构造通过；真实桌面验收仍 `NOT TESTED`。

### Fresh release 黑盒

- 修改前状态：代码回归通过但尚未验证全新 EXE 是否包含动态工资 UI。
- 操作：运行 `scripts/build_release.ps1` 清理并重建，再运行 `scripts/verify_release.ps1` 从新 ZIP 解压副本启动。
- 结果：构建 PASS；单进程、responsive、动画 catalog、user assets、日志生成、WebEngine/Chromium 文件数 0 均 PASS。ZIP SHA256 `498697aca1c14fc4d0b54012b8e7da8592b0e354b97ed75ed08bb4d74c78adf8`，48,298,928 bytes。
- 真机限制：验证脚本只做启动/文件黑盒检查，不替代 Explorer 鼠标和视觉验收；`V3_REAL_ACCEPTANCE.md` 仍为 `NOT TESTED`。

### Final fresh release after anchor follow-up

- `scripts/build_release.ps1` clean build：**PASS**，230 tests passed。
- `scripts/verify_release.ps1` 新解压副本：**PASS**（running/responding、单进程、动画 catalog、user assets、日志、WebEngine 0）。
- 最终 ZIP：48,300,152 bytes；SHA256 `78a052e07ec9c0fef7ee66c227bec16bd582de1596628a05cc7c2ebfd8b9fd1c`，`release/manifest.json` 一致。

### 浮窗跟随补丁

- 现象：今日收入窗口是新加入的顶层浮窗，若桌宠拖动或缩放，存在停留在旧位置的风险。
- 修复：`TodayWageWindow` 增加 `move_near(..., live=True)`，纳入 PetWindow 的统一 move/resize reposition 路径；live 更新只改 geometry，不抢焦点。
- 回归：V2.2 interaction、GUI smoke、工资 targeted 合计 **38 passed**；真实鼠标移动仍待用户手动验收。

---

## 2026-08-31 - V3.1 缩放回归修复 + 工资/日历收尾

### 基线

- `git fetch` 后 `BASELINE_HEAD = 0b68abb196b9d79fa6c324922d90f783367deb74`（v2.2-interaction-fix，与 origin 同步），工作区干净。

### P0 KI-22：缩放回归（先复现，后修复）

- **方法**：`PET_SCALE_DEBUG=1` 埋点（wheel/scale 路径输出 scale source、angleDelta、modifiers、新旧 config/character scale/base_size/窗口尺寸/visible_rect）+ `.tmp/v31-probe/realapp_soak.py` 真机探针（完整 PetWindow 栈、真实 windows 平台、A/B/C 三路径前后指标）。
- **实测结论（探针输出）**：
  - A1 存量配置 `wheel_zoom_enabled=false`：普通滚轮完全无效（cfg/char/base/win/vrect 全部不变）→ 用户可见回归的根因；
  - A2 启用后：3.0→3.1→3.2，base 576→614，win 616→654，visible 387→413 —— 全链路同步；
  - B Ctrl+滚轮：+0.1 生效；C slider 300%：char 6.0/base 1152 即时预览，Cancel 恢复。
- **修复**：①config 一次性迁移 `v31_wheel_migration_done`（存量 false→true，之后尊重设置项）；②普通滚轮步长 0.1→0.2（每格肉眼明显）；③BubbleWindow 重写（见下）兼修"气泡吃滚轮"（Case 1）。
- **回归测试**：`test_v31_scale_and_panel.py` 11 项。

### P0 伴随发现：气泡首帧绘制致整进程 fail-fast（并入 KI-22/KI-26）

- 现象：任何气泡触发即整进程消失；offscreen pytest 全绿（KI-13 型盲区）。
- 定性过程：二分 flags/QPainter 操作均被"批次级翻转"欺骗（同脚本分批全崩/全活）；minidump 解析 `%LOCALAPPDATA%/CrashDumps/python.exe.18192.dmp` → RIP 在 Qt5Core.dll+0x204e8，栈含 qwindows→msctf/textinputframework/SogouPY.ime → sip→python311 重入。批内对照证明与代码路径无关、与"Python paintEvent 存在"强相关。
- 修复：BubbleWindow 改为纯 QLabel + QImage 预渲染位图（无 Python paintEvent），WindowTransparentForInput + 禁 IME。真机验收：完整应用栈 46s 弹 37 气泡存活、20s 再验 16 个存活。

### P1 QuickPanel 点击空白关闭（用户直接反馈）

- 旧 `focusOutEvent` 用 PetWindow 透明外框做相交测试，面板与外框重叠导致永远不关。
- 修复：QApplication 级 eventFilter（点击面板外且非桌宠可见区→隐藏；桌宠自身单击仍由 PetWindow 切换）+ focusOut 改为纯"失焦即关"。测试 2 项。

### P1 历史补录阶梯 + P1 漏打卡（KI-23/24，详见 KNOWN_ISSUES）

- `prior_overtime_minutes_before`（严格早于当日）、`recalculate_month_records`（按日期序重算当月加班/餐补，编辑早期日期后自动重档）、`current_breakdown` 同语义；
- 漏打卡：去掉 17:30 门、次日晨即提示、`resolved_no_overtime` 永久解决、稍后会话级、三按钮对话框 `wage/ui_missing.py`；
- 测试 `test_wage_v31_fixes.py` 9 项（跨档编辑实测 37.50→22.50 重档）。

### P2 统一锚点 anchor.py

- `place_panel`（QuickPanel/Pocket/TodayWage 共用）与 `place_bubble`（气泡 4 候选）收敛单实现；既有 v22/v31 锚点测试全程锁定，284 passed 不变。

### P2 工时日历真月历 + 法定节假日 + 月度统计（KI-25）

- 捆绑 holiday-cn（MIT，国务院文件）2025/2026 于 `assets/holiday_cn/` 并随 EXE 打包；合并顺序 manual override > 用户 holidays.json > 捆绑 > 周一~五；`isOffDay=false` 映射调休上班；
- ui_calendar 重写为 QCalendarWidget 真月历（翻页/今天/状态配色/悬浮提示/日明细/改下班/改状态/恢复自动/备注/手工工作日数）；
- `month_summary` 补全 12 项统计（应出勤/已记录工作日/累计加班/前25h/超25h/餐补次数金额/合同基础工资/截至今日工作价值/已确认加班费/已确认餐补/预计总收入），隐私模式脱敏。

### P2 TodayWage 补全 + 后台调度

- 打卡后标题=实际下班时间，明细含今日/本月累计加班、加班费、餐补、已赚合计；加班中显示当前档位（15/25元/h）与跨档预告（≤6h 给出具体时刻，否则给出累计差值）；20:00 未打卡显示"餐补预计 +¥30"；
- 60s 常驻轮询改为 single-shot 关键时刻调度（work_start/lunch/17:30/20:00/下一个收入提示槽，上限 1h），设置变更后重排；TodayWage 1s 刷新仅在窗口可见期间运行（hideEvent 停表，已有）。

### 自动化结果

```text
pytest tests -q → 299 passed（V3.1 新增 35 项：scale/panel 11 + wage fixes 9 + statutory calendar 9 + wage UI 7 - 去重）
真机探针：realapp_soak.py A/B/C 指标全链路同步、46s/37 气泡 SOAK SURVIVED
```

### 已知限制

- IME 坏状态可致任何半透明顶层进程崩溃（KI-26），应用侧无法根除，已用最安全架构 + 真机 soak 缓解；
- 源码级真机验收见 `V31_REAL_ACCEPTANCE.md`；fresh EXE 逐项验收在同文件持续更新。

---

## 2026-09-03 - V4.7 工资/日历与现代 UI 重构

- 基线：`V47_BASELINE_HEAD=24b7bd939237bdb59aed3a087db668c302fe5b5c`，目标仓库 `kaijiHou/pet-desktop`，分支 `master`。
- `WorkCalendarService` 成为唯一正常工作日来源；旧全局手工天数迁移为审计字段，新增按月覆盖、节假日名称/状态/来源/官方年份和纸面链接。
- 工作日历改为 42 格自绘月历和 StatCard 统计；工资设置移除全局 SpinBox，改为只读自动天数卡片；设置/工资/日历/角色管理统一无标题栏现代组件。
- 动态角色预览与桌面渲染统一 CharacterRegistry→Manifest→Atlas；默认小幽灵使用 4× supersampling，renderer 停止时同时关闭 state-machine idle timer。
- 自动化新增 V4.7 日历契约、动态 UI、默认图集测试；完整套件 `pytest tests -q` 为 **352 passed**；真实 Windows 视觉与 Explorer 验收仍为 `NOT TESTED`，详见 `V47_REAL_ACCEPTANCE.md`。
- Fresh release：`scripts/build_release.ps1` 和 `scripts/verify_release.ps1` 均 PASS；ZIP 48,547,454 bytes，SHA-256 `1478b043d1d69543b43a6edbe839604b1267eac0980f655aa61971e68b6a94f6`，解压副本单进程、日志生成、WebEngine 0。

## 2026-09-04 - V4.8 现代 UI 与角色预览收尾

- 基线：`V48_BASELINE_HEAD=e0692349bf2937f6328fe00745dad492c7fa4bc5`，仓库 `kaijiHou/pet-desktop`，分支 `master`，开始前已与 origin 同步。
- `ModernDialog` 增加可选 resize、7px 边缘/角落 hit-test、最小尺寸/屏幕可用区域约束、最大化/还原和标题栏双击；工作日历与角色管理启用。
- Settings 四个区域改为 Card/SectionTitle/ToggleRow，角色操作收敛为“管理角色 / 导入单图 / 恢复默认”；Wage 输入隐藏原生箭头，自动/手动工作日徽标与日历同步。
- CharacterPreview 使用公开 renderer API 和 KeepAspectRatio；切换/关闭时停止并清理 renderer。Gallery 删除使用现代危险确认，Codex 角色需导入后使用；单图只写 `data/character_images/`，配置保存相对路径。
- 工作日历增加右上角规则入口、月度覆盖/恢复自动、星期与记录摘要；未知年份 fallback 文案固定为“当前仅按周一至周五估算”。
- 真实 Windows 截图、DPI、鼠标 resize、Explorer RMDIR：`NOT TESTED`，详见 `V48_REAL_ACCEPTANCE.md`；不以离屏测试冒充真机验收。
- 完整套件：`pytest tests -q` → **358 passed**。Fresh release 与黑盒校验均 PASS；ZIP 48,564,251 bytes，SHA-256 `e890abeb90dd0c4b87eb0e24ce04931bbb4adad4543cde0e94385da474ba9bee`，manifest 一致。

---

## 2026-09-08 - V4.9 真机验收准备轮（无电脑控制边界）

### 基线与环境

- `V49_BASELINE_HEAD = 0e9394509d26339967c70641525c9421309170b7`（v4.8 finish modern ui and preview consistency），fetch 后与 origin/master 同步，工作区干净。
- Full pytest：**358 passed**（3:21）。
- Fresh build（clean build/dist/release）：manifest built_at `2026-09-08T17:24:43+08:00`，ZIP SHA256 `851a843cff09025af5ff21425a0d0c92de1ccd6eabd98177546c48d767be4d7c`。
- `verify_release.ps1`：running/responding、单进程、动画 catalog、日志、WebEngine=0 全 PASS。
- 验收 EXE 为 verify 脚本全新解压副本（非开发目录 build），config 为副本旁 `data\config.json`。

### 本轮边界（用户明确禁止 Computer Use）

- 8 张真机截图、DPI 125%、日历 resize 手感、Explorer 真实 RMDIR：如实 NOT TESTED，已在 `V49_REAL_ACCEPTANCE.md` 给出用户手动清单与回填流程；不以离屏/代码截图冒充。

### 审计与修复

1. **item 55 角色 fallback 缺口**：`selected_character_id` 指向不存在的 pack 时旧代码只回落 single 模式且不记日志。修复：回退内置 `default_dynamic_ghost`，warning 记录 requested/effective，并持久化 effective id 避免每次启动重复报错。测试 `test_stale_character_id_falls_back_to_builtin_ghost`。
2. **item 36 命名残留**：QuickPanel 按钮仍是"工时日历"，与 V4.7 起统一的"工作日历"冲突。改名 + 全仓 grep 归零。测试 `test_quick_panel_uses_work_calendar_naming`。
3. **item 17/58 timer 泄漏契约**：新增 20 次动态渲染器重载后动画 timer 数不增长的回归（`test_gallery_switch_20x_no_timer_leak`）。

### 契约复核（全部 PASS）

- 日历/工资：9 月 22 天、10 月 18 天、9/20 与 10/10 补班（adjusted_workday）、9/25-27 中秋与 10/1-7 国庆（rest）、日薪 509.09/622.22 与 UI 口径一致。
- fallback 年份文案、数据源文案（无 raw URL）、英文按钮零残留、隐私遮罩 `••••••`、单图相对路径解析、内联下班/备注编辑器（无 QInputDialog/QMessageBox）。

### 回归与性能

- Reminder/Pocket/Shell/integration 定向 39 passed；工资套件 55 passed；修复后 full suite **361 passed**。
- Fresh EXE 10 分钟观察：RSS 79.9→68.2→36.2MB（无增长），CPU 累计 7.3s，单进程，无 crash。

### 已知限制

- 视觉/DPI/resize/Explorer RMDIR 待用户截图回填；若截图暴露问题，按 KNOWN_ISSUES→修复→contract test→rebuild 流程处理。

### 最终 candidate（审计修复后复建）

- `scripts/build_release.ps1` clean rebuild → **ZIP SHA256 `692f6facda8801abe0e9a9903ca7121830997811ca434a1d7da64e71a42c6b75`**。
- `scripts/verify_release.ps1`：running/responding、单进程、动画 catalog、日志、WebEngine=0 全 PASS。

---

## 永久项目规则（2026-09-08，V5.0 起生效）

**每个大版本必须有独立 Change Summary**：以后 V51、V52、V60……每轮开始即复制
`docs/CHANGE_SUMMARY_TEMPLATE.md` 为 `docs/Vxx_CHANGE_SUMMARY.md`，随开发实时更新，
与代码同一轮 commit/push。没有该文件的版本视为交付不完整，不允许写 DONE。
Git commit SHA 与 Artifact ZIP SHA256 必须分开标注，禁止"candidate SHA"这类模糊叫法。

---

## 2026-09-08 - V5.0 真实视觉闭环 + Change Summary 规范 + Release Candidate

### 规范（commit 65a4eb9）

- 新增 docs/CHANGE_SUMMARY_TEMPLATE.md 与 docs/V50_CHANGE_SUMMARY.md；DEVELOPMENT_LOG 写入永久规则：每个大版本必须有独立 Vxx_CHANGE_SUMMARY.md 并与代码同轮 commit/push。

### Build identity（65a4eb9 + 7f93749）

- 构建期生成 build_info.json（version/git_sha/build_time）随 spec 打包；app_version.py 运行时只读；启动日志与 Settings 数据区（版本 V5.0 · <short sha>）双暴露；manifest 增加 version/git_sha/zip_sha256/build_time，git_sha 与 zip_sha256 明确分离。
- **真实 Bug（V50-08）**：PS5 UTF8 BOM 使 EXE 内 build_info.json 被 json.load 拒读（解压副本实测 git_sha=dev）→ 读取端 utf-8-sig + 写入端 noBOM 双修；构建/verify 全部迁移 pwsh 7（用户全局规则）。

### 真实渲染截图链（65a4eb9，V50_UI_REVIEW）

- scripts/capture_v50_ui.py：真实 windows 平台（非 offscreen）、隔离数据目录（测试月薪 11200，永不读用户数据）、--date 固定时钟；Settings/Wage/Calendar 9月/10月/Gallery/一致性 6 张 widget.grab PNG。
- scripts/validate_v50_screenshots.py：存在/尺寸/非全透明/非单色/大小下限；r1 因校验器颜色语义反了误报，修正后 6/6。
- 逐张人工审查（V50_UI_REVIEW）发现并修复：**月格叠影**（deleteLater 的 DeferredDelete 时序，takeAt 后立即 hide()）、详情裸 gov.cn URL（改"国务院办公厅放假安排"）、标题栏 □/× 不可见（titleButton QSS）、待机"取消"按钮噪音（编辑时才出现）。r2 复拍 6/6 全部 PASS。

### fallback/resize/timer 契约（f6062b4）

- fallback 三级链（custom→builtin→emergency）：restart×2 警告恰一次、有效自定义不覆盖、双层失败不白屏（保留现有渲染）；detect_resize_edge 纯函数 8 方向单测；WorkCalendar 1200×800/最小尺寸 layout 契约；Settings×20/Gallery×20 timer 泄漏契约。

### Release Candidate（§49 A/B/Z 模型）

- Release built from Git HEAD: **7f9374904a24631ba5cdf1acf6b61260205035c8**（A'，代码+测试冻结，full suite 370 passed）
- Artifact ZIP SHA256: **d8c6573882b4c7b36ad68f41d631f9f82d3285c500541448acccf338448e2b4e**（pwsh 构建）
- verify_release（pwsh）：单进程/响应/动画 catalog/日志/WebEngine=0 全 PASS；解压副本启动日志 `app_version=V5.0 git_sha=7f9374…` 实证。
- EXE soak ≥15 分钟：见 docs/V50_SOAK_REPORT.md（idle 场景，无 GUI 自动化，如实记录）。

### 文档 HEAD 关系说明

- 本 commit（B）只改文档；EXE 属 A'。两者关系以 V50_CHANGE_SUMMARY §11 为准。

---

## 2026-09-24 - V5.2 常用文件夹正式产品化

- 复用既有 `DestinationService` / `data/destinations.json`；version 2 增加 favorite `order`，兼容无 version 的 v1 原顺序；支持改名、改路径、上/下排序；新增上限 20，不截断已存在记录。
- 损坏数据加载写 warning 并尝试用唯一时间戳 `.corrupt-*.bak` 原文备份；保留原子 temp→replace 写入。移除 favorite 只移除引用，不删除目录。
- 新增 Modern `FavoriteFoldersDialog`，接入 QuickPanel 常用文件夹（前 6 项）与 Pocket 常用/最近/当前 Explorer 三类目标；PetWindow 持有并注入单个 DestinationService，管理变更同步刷新两处 UI。
- 文件口袋仍通过 `FileOperationService` 做 Copy/Move；成功才记 Recent，move 成功更新 Pocket 引用；复制/移动到源文件所在目录返回 skipped，不创建冲突副本。
- 修正 `tests/conftest.py` 将 pytest 数据放在仓库根 `.tmp/tests/`；增加目录用途说明，测试不读写真实用户文件。
- **真实验收边界**：本轮未执行真实桌面控制；目录打开的 `QDesktopServices.openUrl` 调用合同与 Qt UI 行为由测试覆盖，真实 Explorer、屏幕视觉、鼠标和 DPI 均如实标 `NOT TESTED`，见 `V52_REAL_ACCEPTANCE.md`。
- 完整回归 **390 passed / 270.36s**；定向服务/UI 合同 **49 passed / 1.52s**；release 文档审计 **Missing=0**。
- Fresh Release 启动黑盒验收 PASS（running/responding、animation catalog、user assets、build identity log；WebEngine 文件 0）。Release 源 commit 与 Artifact ZIP SHA256 分开记录于 `V52_CHANGE_SUMMARY.md` §11；真实 Explorer/视觉/鼠标/DPI 仍 NOT TESTED。

## 2026-09-24 - V5.3 常用文件夹体验收口

- 继续复用 `DestinationService`：QuickPanel 失效路径点击进入定位修复，名称按控件宽度 elide；当前 Explorer 固定入口只调用 `ExplorerService.current_directory()` 并二次确认，未启用 `ActiveExplorerWatcher`。
- Pet 右键与托盘菜单共享 `self.destination_service`，最多列出 8 项；失效项禁用打开并标出状态，超出部分进入管理页。
- Favorite 管理列表精简为“打开/更多”，排序移入更多菜单；QuickPanel 与管理页每次 refresh 对每个 favorite 最多探测一次 `exists`。
- 同一份损坏 `destinations.json` 以原始字节 SHA-256 命名备份，重复启动不重复写同内容备份；旧 V1 超过 20 项原样保留。
- 增加 Pocket 多选 Copy/Move、混合成功/失败引用、右键/托盘入口、当前 Explorer 状态、实时同步、根盘和审计 A/M/D/R 合同。
- 新增 `docs/screenshots/v53/` 四张隔离演示数据渲染图及 `V53_UI_REVIEW.md`；图片用 Qt Windows 平台控件 render 生成，不是用户桌面截图。真实 Explorer、人工屏幕/DPI 验收仍如实记录为 `NOT TESTED`。
- `audit_release_docs.py` 对照 Git `diff --name-status -z -M` 并核验路径与状态；正式 release 在构建前审计，包生成后回填实际 Release Git HEAD/ZIP SHA256 并再做全量审计。
- V5.2 文档误记的 `ARCHITECTURE.md` `A` 状态保留纠错说明；V5.2 验收文案去除无依据的用户归因。版本历史维持 V5.0 → V5.2，V5.1 未形成 release。
- 正式 clean build 全量回归 **412 passed / 263.96s**，fresh release verify PASS；ZIP SHA256 `d12e28ebcf705b6f4dfccb94bda941c997b4f5ac1767c09ffe8cc1d3740ad0a0`，Release Git SHA `9adb6c05b56f424ed3aedc8a614dfc56e67b1026`。真实 Explorer、鼠标、DPI 和网络盘物理断连仍为 `NOT TESTED`。

---

## 2026-09-30 - V5.4 发布收尾与踩坑记录

### 发布

- Release built from Git HEAD: `90e6e8b4649203bff628ca2053a5efca6a6fc19b`（A'，代码+测试+文档表冻结）
- Artifact ZIP SHA256: `9acf59731d354ef7bb45ebdc3d601d8cca7e93fc6b5c2c12b063a0fbd214bf39`
- Final repository HEAD: 本节所在 docs commit（B）。
- verify_release：单进程/响应/动画 catalog/日志/WebEngine=0。
- LICENSE（MIT，含 holiday-cn 归属）入库；版本号 V5.4（app_version + $releaseVersion）。
- 桌面启动器：`D:\Desktop\脚本\桌面助手-启动.bat`（防重复启动）与 `桌面助手-停止.bat`。

### 踩坑记录（防复发）

1. **cmd 批处理 + UTF-8 中文 = 行解析错乱**：heredoc 写出的 .bat 含中文注释（UTF-8），cmd 按 GBK 逐字节解析，`title` 被截成 `'top"`。教训：**bat 内容一律纯 ASCII**（文件名可以中文），行尾 CRLF；延时用 `ping -n 3 127.0.0.1`（避免 timeout 被 Git Bash/PATH 抢走）。
2. **Python 字符串替换静默空转**：`replace("V5.0", "V5.4")` 在目标已被上一会话改成 V5.3/`$releaseVersion` 变量后不报错、不打日志，假装成功。教训：改完必须 grep 回读确认（本次靠 `git diff --name-status` 与预期文件集不符才暴露）。
3. **build_release.ps1 的审计钉点**：`$auditArgs` 把 --baseline/--summary/--acceptance/--extra-required 钉在具体版本路径；升版本必须同步改，且 `$summaryPath`（post-build 回填目标）是独立的一处，容易漏。
4. **PowerShell 数组禁止尾逗号**：`@(..., "x",\n)` 抛 ParserError——删行式替换要检查收尾元素。
5. **summary 回填锚点是顶格 `pending`**：`^Artifact ZIP SHA256: pending\s*$`（MULTILINE）——写成"- Artifact ZIP SHA256: pending"列表项则匹配数=0，构建在最后一步 throw。
6. **git diff 引号差异**：非 -z 模式把非 ASCII 路径输出为 `"\343..."` 八进制转义；自写校验脚本必须用与审计器相同的 `-z` 语义，否则中文路径文件永远"对不上"。
7. **审计契约**：Vxx_CHANGE_SUMMARY 的 §5 必须与 `git diff --name-status baseline..HEAD` 逐行一致（摘要自身豁免）；Release 两字段 prebuild 阶段必须是字面 pending，构建后由脚本回填真实值再跑终审。

---

## 2026-10-05 - 月度循环提醒 + 用户工资初始化

### 新增
- `Reminder.recurrence` 字段（"" 一次性 / "monthly" 月度）：月度提醒触发后自动顺延到下月同日（29/30/31 日在短月自动钳制，1月31→2月28），不标记完成；旧数据无该字段按一次性兼容加载。测试 3 项（顺延/钳制/非法值拒绝），全量提醒套件 17 passed。
- 用户工资初始化：enabled、税前月薪 14000、09:00 上班、12:00-13:00 午休、每小时收入播报（privacy off）；2026-10 应出勤 20 天、日薪 700.00（14000/20）。"10月8号入职"无需特殊配置——10/1~7 法定国庆假期覆盖入职前日期，首个计薪日恰为 10/8。
- 用户待办：每月 29 号 09:00"续费 Codex 会员"月度循环提醒（首个 2026-10-29）。

### 边界说明
- 工作时间/午休为初始默认值，用户可在 设置 → 工资与工作时间 调整。
- 10/10（国庆调休补班）与 10/17、10/31（大周周六）按公司日历计为工作日；如与实际不符可在工作日历手工改单日状态。

---

## 2026-10-12 - 事故记录：探针覆盖用户常用文件夹（已恢复）

### 事故
- 用户反馈常用文件夹再次清空。根因：**本轮 UI 渲染探针脚本漏掉 `destinations.DESTINATIONS_FILE` 沙盒重定向**（config/reminders/pocket 都重定向了），`DestinationService()` 默认绑定真实 `data/destinations.json`，探针写入测试收藏覆盖用户数据（14:19，92 字节假路径 huanda→D:\tmp、环达→D:\tmp2）。
- 恢复：从日志（Windows Recent lnk + `D:\Desktop\环达资料` 线索）定位真实文件夹 `D:\huanda` 与 `D:\环达`，经 DestinationService 重新加入并验证。

### 探针纪律（永久）
以后任何渲染/功能探针**必须**同时重定向全部五个用户数据面：
`config.CONFIG_DIR/CONFIG_FILE`、`reminder_service.REMINDERS_FILE`、`pocket_service.POCKET_FILE`、`destinations.DESTINATIONS_FILE`、（如触 wage）`wage.data_dir`。缺一个 = 可能毁用户数据。

### 顺带修正
- 双 pythonw 进程之谜：uv venv 的 pythonw.exe 是跳板，父子两进程只有子进程执行 main.py，不构成双开；但单实例互斥锁的 `GetLastError` 已改为 `ctypes.get_last_error()`（use_last_error=True）标准写法，453 passed。

---

## 2026-10-15 - 大小周相位修正：国庆调休顺延小周 + V5.8 主题还原开工

### 大小周修正（用户 2026-10-15 口径）
- 用户澄清：**10-12 所在周是小周**（10/17 上班），下周大周（10/24 休息），再下周小周（10/31 上班）——国庆调休把小周顺延了一周。此前 10-08 翻转"大周=休"时意外把班次周六从 {10/17, 10/31} 挪到了 {10/24}，相位错一周。
- 修复：`calendar_service._work_cycle_info` 的 `is_big_week` 改为 `week_index % 2 == 1`（锚点周=小周）；`WORK_CYCLE_START` 注释改为中文说明顺延原因。
- 影响：10 月应出勤 19 → **20 天，日薪 736.84 → 700.00**（日历自动算，无需手工 override）。
- 测试：test_v47_calendar_contract 同步改断言，全量 **457 passed**。

### V5.8 开工
- 用户提供主题参考包（26 张图：cute_quickpanel×8、cute_calendar×1、cool_quickpanel×8、cool_calendar×8）+ 完整还原需求 txt；目标：16 套主题（可爱 8 + 炫酷 8）按图还原 QuickPanel 与工作日历，复用现有 ui_skin 架构。详见 docs/V58_REFERENCE_MAPPING.md（本轮新增）。

---

## 2026-10-15 - V5.8 主题还原落地（16 套主题 + 主题中心）

### 大小周收尾
- ui_calendar 两处旧口径文案（排班规则说明/图例）修正并单独 commit（754c4a2）。

### 主题系统（ui_skin 复用扩展，未造第二套架构）
- `PRESETS` 5 → 16：可爱 8（sakura/garden/taro/sky/cream/forest/mint/berry_night，末位暗色）+ 炫酷 8（cyber_night/deep_pulse/ember_tech/aurora_pulse/titanium/obsidian_gold/storm_volt/midnight_neon，全暗色）。原 4 套预设原色保留改名归类；"奶油黄"→"蜜桃奶茶"（焦糖）。产品内只用可爱/炫酷字样。
- `palette()` 明暗双向派生：`_fit_text` 按背景亮度加深/提亮；`tint_base` 亮=白暗=卡；`action_bg/action_text` 双向门禁（亮强调色配深字）；对比度验收参数化 19 例全过。
- 风味键：hero 渐变/primary 渐变/glow/状态四色/chip/deco emoji，均带派生兜底；自定义皮肤 build_custom_colors 支持 dark。
- `ui/modern/tokens.base_qss` 去亮色硬编码 → bridge 推送 SURFACE/HOVER_BG/INPUT_BG/FOCUS_RING/ACTION_TEXT 等，深色下对话框/输入/下拉一致。

### QuickPanel / 工作日历按图重做
- 面板：渐变 hero 工资卡+状态胶囊+19pt 金额+主题装饰 emoji；胶囊按钮体系；去分隔线改留白+chip 行；文件夹 chip 网格。红线未动（无 paintEvent、无 QScrollArea、5 分钟刷新保留）。
- 日历：月历格全调色板化（休息/调休/请假洗色、今天 accent 环、已记录 ok 点、状态词随色）；下班打卡/应用日期状态改主色钮（文案不动，测试钉纯文本）；摘要卡 emoji 图标；图例彩点化。

### 主题中心（新 ui_theme_picker.py + pet_window 菜单）
- 可爱/炫酷（+自定义）页签 + 132×128 预览卡网格（真实调色板迷你 mockup）+ 当前 ✓ 徽标/描边；点卡即切并持久化；右键 🎨 主题 → 主题中心…。

### 测试与截图
- 全量 **476 passed, 1 skipped**（V5.8 新增 8 项；v49 gallery 计时器测试首轮负载抖动、单跑即过、复跑全绿）。
- 截图 40 张进 `docs/screenshots/v58/`（16 主题×两页、before/after、主题中心两页签、DPI 125%/150% 实像素）；采集脚本六重定向沙盒。C 盘解包临时目录已按用户要求移入回收站。
- 文档：V58_REFERENCE_MAPPING / V58_CHANGE_SUMMARY / V58_REFERENCE_COMPARISON / TEST_REPORT / KNOWN_ISSUES 同步更新。

---

## 2026-10-15（续）- V5.10 玫瑰月夜可爱风首批素材接入 + 气泡跟肤修复

### 背景与转向
- 用户对 V5.8 明确不满："这不就换了一套颜色吗"——参考图要求的是插画/场景/图标层级的还原，
  不是调色板换肤。用户随后给出 V5.10 任务书：**停掉扩风格**，先用 4 张原始透明素材把
  QuickPanel 一套真正做出来，再谈扩展。
- 4 张素材（玫瑰花饰头像 1254²、玫瑰月夜阳台场景 1672×941、情书礼盒横幅 2172×724、
  图标组母板 2172×724）从会话图片缓存字节级拷入 `assets/ui_themes/rose_moon/`，尺寸即标准。

### 主题接入（rose_moon，可爱分类，暗色）
- ui_skin：新预设 `rose_moon`（玫瑰月夜）+ `theme_asset()` 素材查找助手（assets/ui_themes/<id>/<name>.png，
  缺失自动回退 emoji/渐变）+ scrim 渐变派生色（文字压插画层的可读性，对比度门禁不变）。
- quick_panel：工资卡改三层堆叠（hero 场景 QLabel[Ignored+scaledContents] → scrim → 真实控件），
  头像用 avatar 图，文件口袋横幅=pocket_banner 底层+透明真实按钮铺满可点击，8 枚母板切图
  （close/plus/folder/pocket/bell/calendar/clock/rose）替换 emoji 与系统黄色文件夹图标，
  图标按方形中心裁剪（alpha bbox 会把伴饰裁成细长条——踩过）。
- ui_theme_picker：rose_moon 预览卡直接用 hero 缩略图；徽标改"✓"防重叠。
- 踩坑：QLabel[pixmap] 在布局前的 sizeHint（640×480 默认）会把面板撑到 1375px——背景层必须
  `QSizePolicy.Ignored + setScaledContents(True)`；pytest 里构造 QWidget 前没 QApplication 会
  静默 exit 127（0 字节输出）——测试签名必须带 qapp 夹具。

### 气泡跟肤修复（用户实测反馈）
- 对话气泡底色硬编码近白，深色皮肤下浅色字不可读 → 底/框/字全部取 `ui_skin.palette()`；
  QImage 离屏渲染零 paintEvent 架构未动。测试断言暗皮中心亮度<120、亮皮>200。

### 验收
- 全量 **486 passed, 1 skipped**（V5.10 新增 8 项 + 气泡 1 项）；截图
  docs/screenshots/v510/（100%+125% DPI、主题中心）；对照说明 docs/V510_ROSE_MOON_THEME_SUMMARY.md。
- 产品内主题现为 17 套；后续补素材沿用固定尺寸体系即可直接生效。

---

## 2026-10-15（续2）- 按用户决定回滚 16 主题批次 + 主题中心重做

### 回滚
- 用户裁定：V5.8 那批"只是换颜色"的主题没有价值，**全部删除**，后续以素材管线重新做。
- ui_skin.PRESETS 17 → 6：**经典五套恢复原名原色**（樱花粉/奶油黄/薄荷绿/天空蓝/香芋紫，
  cream 恢复琥珀色 #F5A623），保留 **rose_moon 玫瑰月夜**（V5.10 素材主题）。
- 明暗双向派生/scrim/素材管线（theme_asset）全部保留——它们是 rose_moon 的支撑，与批次数无关。
- 兼容性：config 里若存了已删主题 id，启动按"未知皮肤"回退 sakura（active_id 原有逻辑）。
- V5.8 的文档（V58_*.md）作为历史记录保留，不再代表产品现状。

### 主题中心重做（用户反馈"页面好丑"）
- 去掉可爱/炫酷页签（为 16 套设计，6 套下无意义），单网格 3 列大卡（168×104）。
- 卡片 = hero 条（有素材用真实插画图，无素材用调色板渐变洗色）+ 主题 emoji + 名称 +
  "✓ 当前"徽标（accent 实底），删掉了裁字的金额小字与重叠徽标。
- 截图：docs/screenshots/v510/theme-picker.png（600×376）。

### 测试
- 全量 **475 passed, 1 skipped**；v58 套件改为回滚后契约（6 套、原名断言、无页签 picker、
  状态色换肤用 rose_moon 对照）。V5.10 玫瑰月夜 8 项测试全部保持通过。

---

## 2026-10-15（续3）- 第二套素材主题"薄荷珍珠"接入（V5.11）

- 用户提供第二批 4 张原始素材（海盐薄荷/珍珠贝壳风：角色头像 1254²、海边月夜阳台场景 1672×941、
  珍珠礼盒横幅 2172×724、图标母板 2172×724），字节级拷入 assets/ui_themes/mint_pearl/。
- 图标母板是 **5×2 十枚**（×/＋/文件夹/口袋/铃铛/日历/时钟/星/齿轮/贝壳），方形中心裁切全部分
  对位正确；贝壳充当节头装饰角饰（rose 槽位），星/齿轮作为备用图标入库。
- 新预设 `mint_pearl` 薄荷珍珠（海盐薄荷亮色系，category=cute，无 dark）；对比度门禁自动调派生色。
- 修复：口袋横幅按钮文字色从 action_text（白）改为皮肤 text 色——浅色横幅上白字不可读，
  深浅两套主题均由调色板保证对比。
- 全量 **483 passed, 1 skipped**（v58 契约更新为 7 套 + v511 新增 7 项）；截图
  docs/screenshots/v511/（100%、125% DPI、主题中心 7 卡）。
- 产品内主题：经典五套 + 玫瑰月夜 + 薄荷珍珠 = **7 套**。
- 第五张样张（暖夜猫窝风，1312×1199 拼图）：风格可行，但内嵌素材最大 ~920px 宽，低于
  1672×941 标准——**需用户另发 4 张原尺寸文件**才能接入，否则模糊。

---

## 2026-10-15（续4）- 一次性接入四套素材主题（V5.12/V5.13）

- 用户提供 4 个素材包（均含 README/manifest，四件尺寸全部达标）：
  `cyber_night` 暗夜赛博（manifest 声明炫酷/暗色）、`spring_study` 春日花语（亮）、
  `aurora_cyber` 极光冰晶（暗）、`sea_salt_pearl` 海盐珍珠梦境（可爱/亮，manifest 声明独立主题，
  与薄荷珍珠是不同素材集并存）。产品内主题 7 → **11 套**。
- 图标母板三种排布（1×8 / 4+3 / 5×2）且霓虹辉光低透明度把列投影连成一片——改用
  **scipy.ndimage 连通域**切图：高阈值(alpha>60)找图标主体、噪声下限 2000px 滤星点散件、
  低阈值(alpha>8)取完整辉光 bbox、**先按 y 聚类成行再行内排序**（极光两行互相咬合，跨行合并
  是错误行为）。构建脚本跑在用户 Anaconda（scipy 1.7.1，纯开发辅助，交付链不依赖；
  .venv 未装 scipy——C 盘满导致 uv 安装失败，见 KNOWN_ISSUES）。
- 赛博包 manifest 注明：头像是场景圆形裁切而非独立人物原画（可用作头像）。
- 全量 **495 passed, 1 skipped**（新增参数化套件 16 项：4 主题 × 资产/图标/渲染 + 契约更新）。
- 截图 docs/screenshots/v512/（四主题 100% 实机 + 11 卡主题中心）。

---

## 2026-10-16（续）- 三处 UI 修复 + 四套素材主题（V5.14-518）

### 用户实测反馈修复
1. **日历"小周上班"底色发白**：状态洗色 0.12 → **0.20**（休息/调休/请假三态同步），浅色主题下肉眼可辨。
2. **海盐珍珠梦境 hero 卡"中间是白的"**：不是素材问题——scrim 渐变在亮色皮上是 235α 的近白雾盖住了插画。改为**明暗分级**：暗皮 (210/115/25)、亮皮 (80/45/10)，亮皮靠深色文字自身对比。
3. **"工作中"胶囊外边框**：panelStatus 去边框（保留底色胶囊）。
4. 顺带清理 resolve_palette 里一段重复的 tint 赋值块。

### 四套新主题（包内自带切好图标，按名映射拷入）
- `autumn_lantern` 枫叶暖灯书房（暖酒红暗）、`snowy_starlight` 雪夜星灯小屋（蓝紫雪夜暗）、
  `sakura_lantern` 樱花灯影书阁（深梅夜樱暗）、`moonlit_coast` 月夜海城（黑金海岸暗，manifest 炫酷，
  close/plus 图标齐全）。产品内主题 **11 → 15 套**。
- 雪夜包头像是 RGB 矩形底（README 声明保留原画矩形背景），按素材原样使用。
- 全量 **508 passed, 1 skipped**（新增参数化 15 项，含"亮皮 scrim 必须弱于暗皮"契约）。
- 截图 docs/screenshots/v514/（五主题 100% 实机含海盐珍珠修复验证 + 15 卡主题中心）。

---

## 2026-10-16（续2）- 日历弹窗风暴根修（ModernDialog 构造期白框）

### 根因（探针实证）
- 用户反馈"每次点开日历疯狂弹小白框十几次"。事件过滤器探针捕获：**ModernDialog.__init__ 里
  subtitle_label 和 max_button 都是"先 setVisible 后 addWidget"**——无父 widget 在挂到布局前
  以 Qt.Window 顶层窗口闪现白框；日历弹一次闪 2 个，连点即"十几个"。影响所有 ModernDialog
  （主题中心/设置/口袋同源）。
- 修复：先 `QLabel(subtitle, self)`/`QPushButton("□", self)` 挂父级，addWidget 之后再
  setVisible。探针复跑构造期顶层闪现 = 0。回归测试：
  `test_dialog_construction_spawns_no_toplevel_windows`（事件过滤器断言构造期零顶层 Show）。

### 工作日历半透明
- 用户反馈日历底色与桌面脱节：卡片改半透明（`QColor(card).setAlpha(200)` HexArgb 覆写
  #modernCard，WA_TranslucentBackground 已开）。合成图验证桌布透出且文字可读
  （docs/screenshots/v516/calendar-translucent-over-wallpaper.jpg）。
- 注：ui_calendar 当前工作区还含并行会话的日历面板重塑（状态色边框/滚动容器），
  半透明改动与之同文件，随其一起提交；本 commit 只含 dialog.py + 回归测试（以本会话为准）。

### 弹窗风暴真凶（真机追踪定罪，2026-10-27 追加）
- 给运行中的桌宠挂了顶层窗口追踪器（toplevel_trace.py + PET_AUTO_OPEN_CALENDAR=1 自动打开日历），
  日历打开前捕获 **48 个 8×17 无父 QLabel** 闪现成顶层窗口。
- 栈回溯定罪：`CalendarDayCell.__init__` 的"●"打卡点（每个有记录的日子一个，refresh 跑两遍）——
  `QLabel("●")` 无父创建 + `setVisible(bool(record))` 在 **悬空布局 addLayout 之前**调用
  （悬空 QHBoxLayout 的 addWidget 不会转挂父级），仍是无父顶层窗口。并行会话新加的加班点同款。
- 修复：圆点**创建时即挂父**（QLabel("●", self)）；全文件扫同款模式无残留。追踪复跑：一次完整
  自动打开只剩 WorkCalendarDialog 自身（0 杂散）。
- 注：本 commit 的 ui_calendar.py/pet_window.py 等同时包含并行会话已验证的日历面板重塑/设置
  滚动/气泡样式挂点（快照自洽所需），全量 563 passed。

### 点击空白处自动关闭页面（用户需求）
- ModernDialog 新增失活自动关闭：`changeEvent(ActivationChange)` 里，页面**真正激活过一次**
  （`_activation_seen` 门闩，offscreen/测试不误触发）且失活时 `QApplication.activeWindow()`
  为空（焦点回了桌面，没有我们自己的窗口接手）→ `reject()`，等同点 ×。
- 堆叠安全：主题中心里再开自定义皮肤编辑器时，父页面失活但 activeWindow 是子弹窗，不关；
  子弹窗关闭后父页面重新激活。点桌宠/我们自己面板（activeWindow 非空）也不关。
- 影响面：所有 ModernDialog 页面（日历/设置/主题中心/提醒/口袋管理）。QuickPanel 原本就有
  点外关闭，不变。参数 `close_on_blur` 可按页关闭。

### 面板点侧边关闭 + 提醒面板可编辑（2026-10-27 续2）
- blur_watch.py：免激活面板的点击外关闭（WinAPI 左键边沿轮询 + widgetAt 归属判断），
  接入 QuickPanel/PocketWindow/TodayWage；单测 3 项。
- 提醒列表迁移 ModernDialog：编辑按钮可见化（原先只在右键菜单）+ 双击编辑 + 列表全局 QSS。
- 明细见 docs/CHANGES.md 2026-10-27（续2）。

### 宠物隐形 + kanban 气泡刷屏（2026-10-30）
- 宠物隐形根因是配置（scale 1.0 + x 2944 屏幕外），渲染器/双人包 V2 均正常——离屏试渲染
  alpha 与旧包相当后定位到 config。已恢复并备份原配置。
- kanban.db-wal 气泡刷屏：噪音后缀过滤 + 10 秒同路径节流 + 未知动作安全语义（None 警告清零）。
- 明细见 docs/CHANGES.md 2026-10-30 节。

### 更正与自愈护栏（2026-10-30 续）
- 用户澄清**没有并行会话**：工作区的未提交改动是此前几天会话的遗留。pet_scale=1.0 实为
  形象图库切换流程写入的越界值。已在 PetWindow 启动加两道自愈：scale 越界（<1.5 或 >6）
  回 3.0；pet_x/pet_y 不在可视桌面内钳回主屏右下——任何流程写坏配置，重启后宠物必然可见。
- 明细见 docs/CHANGES.md。

### 提醒三修 + 每周重复（2026-11-04）
- QuickPanel 提醒行：重复类型标注 + 今天/过期高亮；service 新增 weekly；到期弹泡 30s 轮询安全网
  （精确定时器曾静默失灵：2026-11-04 15:11 桂珍生日未弹，服务层重放正常，定时层问题）；
  到期后 +30/+60 分钟重弹两次。明细见 docs/CHANGES.md 2026-11-04 节。

## 2026-12-01 - 开机自启改任务计划程序（探针先行）+ 日历流光边框与备注红点

### 自启：探针先行，代码跟上
- 教训变现：上一会话对"Run 键被谁删"只有推测（LenovoDisabled 子键），本次不直接写实现，
  先花十分钟用**与应用同权限**（Medium 完整级）的探针注册一个真实 pythonw 形态的
  LogonTrigger 任务，+60s 复查存活——机制层面确认"任务计划程序这条路管家不动手"，
  再写正式代码。探针用完即删（点名 schtasks /Delete）。
- ctypes 取当前用户 SID 踩坑：`GetCurrentProcess()` 的伪句柄（-1）经 ctypes 默认
  c_int 传参在 x64 上被截断 → OpenProcessToken 报 error 6 INVALID_HANDLE。
  必须**显式设 argtypes/restype**（HANDLE 是 c_void_p）。修完 SID 稳定返回。
- schtasks /XML 的 Settings 节点**顺序敏感**：我编的 `StopOnGoingIdle` 不是合法节点
  （报"任务 XML 包含意外节点"），正确组合是 `StopIfGoingOnBatteries` + 
  `IdleSettings/StopOnIdleEnd`，且各节点必须按 schema 顺序排列。
- 环境坑：Git Bash 会把 `/Create` `/TN` 这类斜杠参数转义成路径（`D:/Git/Create`），
  **schtasks 一律经 pwsh 调用**；验证禁用态时发现本地化输出是"禁用"，
  `_task_disabled` 同时识别"禁用"与"Disabled"。
- 真机证据链：注册 ok=True → is_enabled=True → /DISABLE 后 False → /ENABLE 后 True →
  +60s 复查仍在 → reconcile 对齐态空转。**重启验证留给用户**，如实记 NOT TESTED。

### 流光边框：红线之内找活路
- 需求是"白边改流光"。半透明顶层禁 Python paintEvent 是 KI-26 真机 crash 定罪过的红线，
  不能在 ModernDialog 上画。出路：**画在 dialog 内部子控件上**——cards.py 的
  SettingsSwitch.paintEvent 在生产里跑了很久，子控件 paint 是被验证过的先例。
- FlowBorder 三件保险：创建即挂父（弹窗风暴铁律）；WA_TransparentForMouseEvents 不挡
  点击；setMask 限定 20px 环带——每帧只重绘边缘一圈而不是整窗（半透明窗口全帧重合成
  是真实的笔记本 CPU 开销）。PyQt5 的 QRegion **不收 QPainterPath**（TypeError），
  圆角 mask 做不成，改矩形环 mask、内孔留 20px 把圆角包住，避免角落静止成"死色"。
- 调色两连踩坑：第一版用 `palette()` 的 info/danger/warn——resolve_palette 把这些键
  **对比度压黑成文字色**（mint 的 warn=#0a0600 近黑），环上出现"脏阴影"段；改取
  `all_skins()` raw 色（日历格子同源）。亮皮再往白混 30% 保粉彩；暗皮原色效果已很好
  （moonlit_coast 蓝紫→琥珀）。0.35 混白过白，0.70 才对。
- 离屏验证方法：QT_QPA_PLATFORM=offscreen **缺字体**（文字/圆点全不渲染），改
  windows 平台 + 不 show 直接 grab()（不弹窗不打扰）；两个相位抓图做像素 diff，
  bbox 覆盖全环带 = 动画确在流动。截图在 docs/screenshots/calendar-flowborder-2026-12-01/。
- 备注 red dot 顺着圆点体系走（绿=已打卡、紫=加班、红=备注），创建即挂父 + 测试三态。

### 记账
- docs/CHANGES.md 2026-12-01 节。全量 596 passed, 1 skipped（图库 2 红为前会话半成品）。
- 遗留：真机动画观感待用户下次打开日历确认；自启重启验证待用户重启电脑。

## 2026-12-01（续）- 奶龙入驻：petdex 15 包全验 + 图标管线 + 标题栏焕新

### 用户反问的价值
本来已经下载了 8 张奶龙网图准备手工拼 Codex 网格（仿射合成呼吸/跑动动画），
用户一句"现有开源形象里没有奶龙的吗"——拉出 petdex 全量清单（5414 包）一查，
**15 个奶龙系包现成躺着**。教训：先查生态再动手造，省掉整个合成管线。

### 不可信 zip 的处理纪律
petdex 包是社区上传物：全部下到 .tmp 沙盒独立目录，zipfile 解包前做路径逃逸检查
（拒绝绝对路径/..），图片只用 PIL 打开（MAX_IMAGE_PIXELS 兜底解压炸弹），
pet.json 走 manifest 校验器，**不执行包内任何文件**。15/15 结构合法。

### 挑包
渲染 15 包 idle/running 帧拼图对比：anon-nailong 是恐龙装女孩（排除）、nailong-7
其实是奶蛙（排除）、nailong-boat 划船造型（玩法包）。经典奶龙脸两个候选：
nailong-6（软萌 3D、v2 多两行动作）vs nai-long（meme 脸、哭脸带眼泪、看书彩蛋）。
按"用户要的是 recognizable 的奶龙"选 nai-long。**备选 zip 留在 .tmp，一句话可加**。

### 图标
从已装包的 idle 帧裁头像（跟宠物形象同源，视觉一致），Pillow 一次出 7 尺寸 ico。
版权边界：ico 进 .gitignore（© 第七印象），脚本入库可随时再生——沿 Clippy 资产
先例，无需 git rm。
- 三级回退 paths.app_icon_file()：nailong.ico → app.ico → None（程序化绘制兜底）。

### pet_window.py 混合改动的提交手法
该文件带前会话遗留 18 个 hunk，本会话只加 2 个（托盘块/main 块）。按 `app_icon_file`
标记抽取自己的 hunk 生成 patch，`git apply --cached` 只进暂存区——提交里只有我的
改动，工作区遗留原样保留给那条线的主人。

### 截图
docs/screenshots/nailong-2026-12-01/ 只入库 UI 截图（日历/确认对话框新标题栏）；
托盘 32px 实测与奶龙帧拼图含奶龙画作，留 .tmp 本地不发布。

## 2026-12-02（续）- 奶龙贴纸表的败仗与立绘合成的胜利

### 为什么四条抠图管线都输了
用户贴上 8×9=72 格官方贴纸表时我以为稳了——正好像 Codex V1 网格。实际是 AI 生成图把
噪点纹理（黄斑+黑泼洒+彩点）**烤在背景并洒在角色身上**：
- 等分切格先翻车（1385/9 不整除，行漂移，切到身体）——教训：贴纸表网格必须按"候选色
  沟槽"实测，不能除法硬算；
- 沟槽检测救了切格，但边缘残晕（贴纸模切白边+橙 blend）擦不净；形态学腐蚀半径是死结：
  半径大保边干净但吃眼睛/背刺，半径小保特征但噪边残留；
- rembg isnet 在黄底黄噪点上直接把噪点当主体——通用分割模型输给了同色系噪声。
四条路都有中间产物截图，最终全弃。**图像本身的病，抠图没药。**

### 立绘合成：一条降维打击的路
用户主题包里的 avatar 是干净透明立绘（抠好、官方 3D）。放弃 72 姿势的丰富度，换零噪点：
每行动作用仿射变换合成——呼吸 bob、跑动 bounce+lean（镜像出左向）、跳跃 squash-stretch、
挥手/沮丧/等待 rotate+sink。视觉=毛绒玩具感，桌面宠完全够用，而且**任何帧都不会穿帮**。

### 主题包接入的顺滑点
用户给的 zip 带 manifest+sha256（全过校验）+ README 写明接入姿势（真 QWidget 压在背景
图上）。四件拷进 assets/ui_themes/nailong/ + ui_skin 一条 preset（蛋黄 accent/天蓝 hero/
⛺）即完成 16 套。v58 的目录契约测试同步扩了 nailong 条目——契约测试就是用来跟着产品
演进的。

### C 盘纪律的边界（事故还原）
"装了 C 盘的都移走"被我扩大化到 ~/.cache——里面有别的项目的 1.5GB 运行时。当场全部
还原（Move-Item 回搬 + junction 删除，字节级等价）。正确姿势：本项目安装物用环境变量
重定向（UV_CACHE_DIR/PIP_CACHE_DIR/TMP/TEMP/U2NET_HOME 全指 D），别人的目录一根手指
都不碰。

## 2026-12-02（续2）- 82 姿势白底批 + 指南页：用户从"看不懂"到"自己能加"

### 用户重制批的验收标准变了
上一批的教训起效：用户自己发现"头上有凸起"（生成畸变）并主动换批。新批 82 张
1536² 白底 RGB、命名即姿势（run_01~08 完整跑步循环）。白底 = 我的 scipy 管线
舒适区：label 找白底 border-flood → binary_fill_holes 保眼白 → 最大连通域 →
1px 白边用最近核心色重绘（distance_transform_edt 取最近核像素）→ 高斯羽化。
一次过，49 张上装、33 张备用。

### 指南页的由来
用户原话："现在我作为用户我都不知道怎么新加主题和人物形象"。整条奶龙管线
（姿势图清单→提示词→白底→抠图→网格→pet.json→装包）跑通了三遍，但只存在于
对话里。把它蒸馏成应用内页面：GuideDialog（ModernDialog+滚动区），形象篇/主题篇
各三步（要什么图/怎么生成/放哪里），提示词卡带复制按钮，两条入口（主题中心+
图库）。测试里 exec_ 必须 mock——模态对话框会把 pytest 卡死，第二次才记住。

## 2026-12-02（续3）- 晕、白边、旧名字：三个"用户肉眼级"bug

### 晕不是帧率，是逐帧重排
用户把动画速度调到"很慢"还晕——一开始我想查倍率链路，但正确的直觉是：500ms 一帧
不可能晕。真相是**每帧各自 fit**：不同姿势的 bbox 宽高不同，逐帧独立缩放让角色每帧
胖瘦/位置都变一点 = 频闪。改成全局统一缩放 + 同底线同中线后，帧间只剩真实动作差异。
**教训：动画帧的归一化必须用同一把尺子，per-frame fit 等于给每帧换衣服。**

### 白边的最后一像素
腐蚀 1px 不够，白底 blend 有 2px 尾巴：腐蚀 2px + 最近核色重绘环带（EDT 返索引直接
向量化取值）。白边清零。

### 快照型设置页
`_work = dict(config.data)` 是浅拷贝快照，画廊切换写快照 + 立即预览，用户若没点保存，
配置还是旧的——下次打开设置显示旧角色名，和屏幕上现役角色打架。修复=画廊 Accepted
时直接 config.set 三键落盘。模式：**任何"预览即生效"的操作必须同时落盘，否则 UI 的
两个入口会互相打脸。**

### 提示词的第二次迭代
用户嫌第一版"太简单"。第二版把提示词当成工程文档写：角色锁定（含不许加的部件白名单）、
构图、姿势例句、风格、背景七无、画质、负面词，另配九行姿势清单。附带教训：shell
heredoc 里写 Python 生成含 \n 的字符串会被 JSON 转义吃掉一层反斜杠——**含转义文本的
文件要用 Write 工具直接写，不经 shell 转手**。

## 2026-12-02（续4）- 一脚本双包：改名不是换装，是换映射

用户要「01_classic_stand_front 不要了」「当前形象叫可爱奶龙」「再给经典奶龙装一份」。
动手前先把 build 脚本从"单包"重构成 PACKS dict——两个包共用 matte/place/transform，
差异全在映射表里。24 张经典批的够用性如实摊开：跑步/跳跃只有单帧→合成循环，
沮丧行没有哭脸→闷气组顶上，并在总账里写清补什么图能满配。**"够不够"要有明确答案
和缺口清单，不能只说"能用"。**

## 2026-12-02（续5）- 用户补的散图直接吸进管线
用户把补图直接贴进对话（10 张 1254²）：不用等 zip，从 image-cache 拷进源目录、按内容
命名（25_run_a…34_angry）即可——我们的管线只认"白底+文件"，进料形式无所谓。
新图带地面灰影，matte 加低饱和灰影候选后清零（关键：眼白 val=1 在阈值外、奶白肚皮
sat=0.33 在阈值外，所以不会误伤）。

## 2026-12-02（拖动消失）：先验证帧，不能只凭坐标猜
交接把无边界拖动列为首要线索，但实际本机左侧有合法负坐标副屏，x=-1000 不代表出屏。隔离探针发现 running_l 八帧全透明，才定位到构建脚本先写 running_r、随后用 if running_r not in rows 判断生成派生行的死分支。修复分两层：构建端补派生行，运行端内存兼容已装旧包，不碰用户角色数据；拖动/松开/启动再共用真实可用屏幕区域钳位。测试只用合成图片和内存配置，禁止通过重建 data 下角色包掩盖问题。
- 验证收口：100 项相关回归通过；真实 Windows 平台探针显示经典奶龙左跑八帧非空并贴左副屏边界。全量测试在 22% 长时间无输出后停止，保留 .tmp/drag-regression-results.txt 与定向回归结果，不把未完成的全量测试写成通过。

## 2026-12-02（左右跑反向纠正）
补齐透明行不等于动作语义正确：经典包的原跑姿面朝左，可爱包才面朝右。前次只测非空没做朝向肉眼验收，用户立即指出反向。增加经典旧包内存方向校正、生成端源图方向配置，并在 .tmp/公开演示海报逐个核对左右。另把拖动方向从相对最初按下点改成最近有效移动点，修复「先右拖，再往回拖但没越过起点，仍朝右」的问题。103 项相关测试通过；原始人物包完全保留。
- 最终已用既有桌面脚本重启并由真实启动日志确认经典奶龙窗口创建/显示；网站方向修正版正式发布成功，手机与电脑实测、8 个线上媒体字节一致、左右动作截图目视验收完成。测试异步 media-query 事件需等待按钮 disabled 后再断言，避免把界面更新尚未完成误判为功能问题。
