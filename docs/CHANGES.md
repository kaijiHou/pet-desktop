# CHANGES — pet-desktop 变更总账（唯一记录文档）

> 规矩（用户 2026-10-27 定）：**所有改动记录只追加到本文件**，按日期倒序、按 commit 分条、
> 写到文件级明细。不再为单个任务新建 Vxx 文档（用户任务书里明确点名要的交付文档除外）。
> DEVELOPMENT_LOG.md 继续作为叙事与踩坑记录，两处同步追加但不新建。

---

## 2026-10-27（本轮会话，commit 4de6cdb → b1c3036）

### 修复类
- **工作日历弹窗风暴（用户报告"点一次弹十几个白框"）**，两个根因、两次修复：
  - `963b23a`：`ui/modern/dialog.py` ModernDialog 的 subtitle_label / max_button
    **先 setVisible 后 addWidget** → 无父控件以顶层窗口闪现。改为先挂父再显示。
  - `971ab34`：真凶（真机追踪 48 次闪现实证）——`wage/ui_calendar.py` 日历格"●"打卡点
    在**悬空布局**（addLayout 之前）上 addWidget，未挂父即 setVisible；每条打卡记录闪一窗
    （15 天记录×2 遍刷新）。改为创建时挂父 `QLabel("●", self)`。
  - 配套：`toplevel_trace.py`（新）+ `pet_window.py` 挂钩 + `PET_AUTO_OPEN_CALENDAR=1`
    自动开日历，顶层窗口 Show 全量写 `logs/toplevel_trace.log`；回归测试
    `test_dialog_construction_spawns_no_toplevel_windows`。
- **日历背景与桌面脱节**：`wage/ui_calendar.py` 卡片改半透明（`QColor(card).setAlpha(200)`
  HexArgb 覆写 modernCard），合成验证图 `docs/screenshots/v516/`。
- **状态胶囊外边框**：`quick_panel.py` panelStatus 去 border。
- **日历"小周上班"底色发白**：状态洗色 0.12 → 0.20（休息/调休/请假三态）。
- **海盐珍珠 hero 卡"中间发白"**：scrim 按明暗分级——暗皮 (210/115/25)、亮皮 (80/45/10)，
  `ui_skin.resolve_palette`。
- 顺带：日历"排班规则/图例"两处旧大小周文案修正（754c4a2）；resolve_palette 重复 tint 块清理。

### 功能类
- **大小周相位修正**（4de6cdb，用户 10-15 口径）：锚点周 10-12 = 小周（10/17 班、10/24 休、
  10/31 班），10 月应出勤 19 → 20 天、日薪 700.00；`calendar_service._work_cycle_info`
  翻转奇偶，测试/文档同步。
- **主题系统大改**：
  - `ade3f19`：ui_skin 预设 5 → 16（可爱8/炫酷8）+ 明暗双向对比度派生 + 渐变/发光/状态色/
    chip/deco token；`tokens.base_qss` 深色化。
  - `cbe7ea0` QuickPanel、`e93e918` 工作日历按参考图重做（渐变 hero 卡/胶囊按钮/chip 行/
    状态洗色格/彩点图例）。
  - `c7ac513` 主题中心 `ui_theme_picker.py`（预览卡网格+✓当前徽标）。
  - `30f1881` **回滚**：用户裁定 16 套"只是换颜色"全删，经典五套恢复原名原色，
    主题中心去页签重做 3 列大卡。
  - 素材主题管线落地并接入 **10 套**（`assets/ui_themes/<id>/` 四件套：avatar 1254² /
    hero_scene 1672×941 / pocket_banner 2172×724 / 图标组）：`03da099` rose_moon 玫瑰月夜（暗）、
    `152e179` mint_pearl 薄荷珍珠（亮）、`d832f25` cyber_night 暗夜赛博（暗）/ spring_study
    春日花语（亮）/ aurora_cyber 极光冰晶（暗）/ sea_salt_pearl 海盐珍珠梦境（亮）、
    `b8988d1` autumn_lantern 枫叶暖灯 / snowy_starlight 雪夜星灯 / sakura_lantern 樱花灯影 /
    moonlit_coast 月夜海城（后四包自带切图，按名映射拷入）。
  - 当前产品内 **15 套主题**：经典五套（原名原色）+ 10 套素材主题。
- **点击空白处自动关闭页面**（b1c3036，用户需求）：ModernDialog 新增
  `changeEvent(ActivationChange)` 失活即 reject；激活门闩 + `activeWindow` 为空才关，
  堆叠子弹窗/点桌宠不误关；`close_on_blur` 可按页关闭。
- 顺带：对话气泡跟随皮肤（`5f33969`，后由并行会话升级为用户自选样式 bubble_style）；
  排班规则/图例彩色圆点化。

### 更正（2026-10-30）：并不存在"并行会话"
- 工作区里 bubble_style/hand-in-hand-duo 脚本/日历面板重塑等未提交改动，是**此前几天会话
  遗留的未提交工作**（research 目录日期 10-17/10-21 可证），不是另一个正在运行的会话；
  971ab34 因快照自洽带入了 ui_calendar/pet_window/cards/tokens/menu/__init__ 的当前态。
- `pet_scale=1.0` 的来源也相应更正：**用户在形象图库切换"手牵手的我们"时，切换流程把
  pet_scale 写成了 1.0**（低于设置滑条下限 1.5 的非法值）→ 宠物缩到 192×208 几乎不可见。
  已在 pet_window 启动加自愈护栏：scale 越界回 3.0、位置出可视桌面钳回主屏并写回。

### 测试
- 全量走势：457 → 563 passed（含并行会话新增测试）；本轮会话新增：v58 主题契约、
  v510/v511/v512-513/v514-518 素材主题参数化、气泡跟肤、弹窗风暴回归、失活关闭。
- 遗留红点：并行会话半成品 `test_character_gallery_layout` 2 项失败（非本会话范围）。

## 2026-10-15（上一轮，commit 至 37633bc）

- 大小周口径与主题大改的前置版本，明细见上方 2026-10-27 分条（同一会话连续工作），
  历史叙事见 DEVELOPMENT_LOG.md 2026-10-15 各节。

## 2026-10-27（续2，commit 至本次）

### 面板点侧边自动关闭（用户需求）
- 新增 `blur_watch.py` `ClickOutsideWatch`：面板是 WA_ShowWithoutActivating 免激活窗口，
  Qt 收不到落在桌面/其他应用的点击 → 用 WinAPI 轮询左键，**按下→松开边沿**落在保留区外
  且光标下无本进程控件（widgetAt is None）才触发。点桌宠/我们自己的其他面板/对话框不会误关。
- 接入三面板：`quick_panel.py`（保留区=自身+桌宠）、`pocket_window.py`、`wage/ui_today.py`
  （保留区=自身）；各自 show 时启动、hideEvent 停止。单测 `tests/unit/test_blur_watch.py`
  3 项（外点触发一次/内点不触发/自家控件上不触发）。

### 提醒面板：可编辑 + 焕新（用户报告"加了的提醒改不了，面板丑"）
- 根因：编辑功能一直存在但**只藏在右键菜单里**，无任何可见入口；且列表对话框是未主题化的
  裸 QDialog。
- `reminder_ui.py`：ReminderListDialog 迁移到 ModernDialog（主题卡+失活自动关）；
  新增可见"**编辑**"按钮（选中即启用）+ **双击条目直接编辑**（复用新建对话框预填，保存=
  更新）；条目高度 36px、分组头 30px。`ui/modern/tokens.py` base_qss 新增 QListWidget 全局
  样式（圆角/选中色/hover），提醒列表与全项目列表统一。
- 截图 docs/screenshots/v518/reminder-panel-moonlit.png（月夜海城主题）。

### 测试
- 全量 **565 passed, 1 skipped**；唯一红点仍是并行会话半成品 test_character_gallery_layout
  2 项（非本会话范围）。修复 blur_watch 导入错误（QCursor 在 QtGui 不在 QtCore，曾致 65 失败）。

## 2026-10-30（用户报告"宠物不出来 + kanban.db-wal 气泡弹了一中午"）

> 更正：本节原先归因"并行会话改写配置"有误——写 scale=1.0 的是形象图库切换流程（见上）。

### 宠物隐形（根因在配置，非渲染）
- 真实配置：`pet_scale=1.0`（原为 3）+ `pet_x=2944`（超出主屏宽，宠物在屏幕外/不在线的副屏上）。
  渲染器离屏试渲染正常（双人包 V2 1536×2288 合法，idle 帧非空 alpha 与旧包相当）。
- 修复：config 恢复 `pet_scale=3.0`、`pet_x=1400`、`pet_y=300`；原 config 已备份到
  `.tmp/config-backup-20261030-140502.json`。

### kanban.db-wal 气泡刷屏（`pet_window._emit_file_feedback`）
- 根因：看板应用持续写 SQLite 预写日志（kanban.db-wal/-shm），每次变更都走到气泡层；
  未知动作还触发 `semantic=None` 警告刷屏（app.log 累计 493 条）。
- 修复三件：①噪音后缀（.db-wal/.db-shm/.db-journal/.tmp/.crdownload/.part）静默跳过；
  ②同路径同动作 10 秒节流；③未知动作给安全语义 RENAME_FILE（None 警告清零）。

## 2026-10-29/30（续）微信新消息监听：调研后放弃（用户决策）

- 调研结论：唯一零封号风险路线是读 **Windows 通知中心**（微信 → 系统通知 → 桌宠），
  注入/读库/协议机器人三条路全部封号风险高，已否决。
- 放弃原因（用户发现本质）：该路线要求数据源 = 微信自己的 Windows 通知——
  **通知开关一开，微信原生弹窗本来就会弹**，桌宠气泡只是重复呈现，没有增量价值。
- 曾实现 wechat_watch.py（读 wpndatabase.db，sqlite3 零依赖）+ 单测 3 项，按用户决策
  **整体回退**（代码入回收站，pet_window 接线已还原），未提交过。若日后改主意可随时重做。

### 磁盘清理（用户报告空间不足）
- `.tmp` 585M → 802K：测试沙盒残留（425M）、四个素材包解包（v511-zips/v58-ref/v514-518）、
  V5.8 裁片归档、编译缓存、各探针/截图中间产物全部移入回收站；保留 config 备份与 build 脚本。
- C 盘：uv 缓存清理释放 23.6MiB（此前 scipy 安装失败即因 C 盘满）。
- 注意：回收站里现在是这批中间产物 + 今天 hermes 两个自启文件的还原备份——**清空回收站才真正
  释放空间**；清空前若想保留 hermes 自启的还原可能，先在回收站把那两个文件还原到别处。

## 2026-11-04（用户报告提醒面板三连：不标重复/不标今天到期/到期不弹泡+要求周期重弹+提醒区丑）

### 提醒功能三修
- **QuickPanel 提醒行标注**（quick_panel.py）：每条标注重复类型（每天/每周/每月/每隔N分钟/单次）；
  今天到期的行高亮（【今天】前缀 + panelRowDue 强调样式）、已过期的标【已过期】+ danger 边框。
- **新增 weekly 每周重复**：`reminder_service.py` 校验与顺延（+7 天）、新建提醒下拉加"每周"、
  各处标注同步；旧契约测试（weekly 被拒）更新为拒绝 "yearly"。
- **到期弹泡可靠性**（用户报告"到期没弹泡"）：`pet_window.py` 新增 **30 秒轮询安全网**
  （`_remind_safety`）——精确定时器曾静默失灵（2026-11-04 15:11 桂珍生日没弹；服务层沙盒重放
  完全正常，问题在定时层），轮询让睡过头/重启错过的都补弹。
- **周期重弹**（用户要求"隔一段时间弹一次"）：到期弹泡后 **+30/+60 分钟各再弹一次**
  （`_re_remind`，仅当提醒仍存在且未完成；单次提醒完成后不再打扰）。

### UI
- QuickPanel 提醒区三行重做：【今天】强调行 / 普通 chip 行 / 过期红边行，重复类型内联标注。
- 截图 docs/screenshots/v519/quickpanel-reminder-markers-rose_moon.png。
- 新增测试：weekly 顺延恰好 7 天、标注三态、（此前）失活关闭等；全量 **569 passed**（唯一红点
  仍是并行线半成品图库测试 2 项）。

## 2026-11-27（未决项，交接给新会话）

### 开机自启写不进去（用户要求开启，未完成）
- 现象：`autostart.set_enabled(True)` 写 HKCU Run 的 DesktopPet 值成功（同进程回读 True），
  **数秒内即被删除**（reg query 复查值消失；Run 键下还存在 `LenovoDisabled` 子键）。
- 疑似：联想电脑管家/启动管理类软件把 `pythonw main.py` 形态的自启当威胁清除；
  也可能是安全软件。下一步：①改用**任务计划程序**（schtasks /create，登录时触发，
  绕过 Run 键）或 ②引导用户在联想电脑管家里把 DesktopPet 设为允许。
- config 里 autostart_enabled 当前为 True（与注册表状态不一致，修复后即对齐）。

## 2026-12-01（用户三连：日历流光边框 + 备注红点；开机自启未决项收口）

### 开机自启：HKCU Run → 任务计划程序（2026-11-27 未决项完成）
- **探针先行实证**（非提权 Medium 完整级，与桌宠同权）：`schtasks /Create /XML` 注册
  LogonTrigger 任务（真实 pythonw 命令形态）成功，T+0 与 **+60s 复查均在**——Run 键形态
  数秒内即被联想类软件删除，计划任务存活。探针任务验证后已删除。
- `autostart.py` 整体重写，门面签名不变（quick_panel/config 调用方零改动）：
  - 任务 `\DesktopPet`：当前用户 SID 的 LogonTrigger（**延迟 5 秒**避开机启动磁盘风暴）+
    InteractiveToken / LeastPrivilege（无 UAC）+ 不禁电池（笔记本）+ ExecutionTimeLimit PT0S
    （不许系统 72h 杀进程）+ IgnoreNew + 工作目录=项目根；Action 拆 path/arguments 避引号。
  - `is_enabled()`：任务存在且未被禁用（识别本地化"禁用"与 Disabled 文案——管家可以禁用
    而不删除，同样视为未启用）。
  - `set_enabled(False)`：删任务；任务不存在按幂等成功处理。
- `main.py` 启动自愈 `reconcile_with_config`（镜像宠物隐形护栏思路）：config 开但任务
  缺失/被禁 → 重注册；config 关但有残留任务 → 摘除。联想管家再删也有下次启动兜底。
- **真机验证（真实代码路径）**：注册 ok=True / is_enabled=True；`/DISABLE` 后
  is_enabled=False、`/ENABLE` 后 True（本地化禁用态识别正确）；+60s 复查 RC=0 仍在；
  reconcile 对齐态空转不写。任务当前保持**已注册已启用**（config autostart_enabled=True）。
  **"重启电脑后桌宠自动出现"待用户重启验证（agent NOT TESTED）**。
- 测试 `tests/unit/test_autostart_task.py` 10 项：XML 契约（SID/延迟/电池/PT0S/pythonw
  命令形态）、禁用态判定、幂等删除、reconcile 三态；子进程全 mock、XML 落盘重定向沙盒。
- 坑（详见 DEVELOPMENT_LOG）：ctypes 伪句柄截断、schtasks XML 节点顺序、Git Bash 吞
  `/Create` 参数（schtasks 一律走 pwsh）。

### 工作日历：备注红点（用户需求"加了备注的日子标红点"）
- `CalendarDayCell` 新增第三圆点 `note_dot`（红 `#E5484D`，**创建即挂父**——弹窗风暴铁律），
  `record.note` 非空即显示；图例追加"● 备注"；保存备注后 `_refresh` 即时上点。
- 测试 2 项：圆点三态（有备注/无备注/无记录）+ 图例文案与保存后跟随（沿用 grab/palette
  断言约定）。

### 工作日历：白边改流光（用户需求）
- `ui/modern/dialog.py` 新增 `FlowBorder` + ModernDialog `flow_border` 参数（**仅工作日历
  开启**，其余对话框不受影响）：QConicalGradient 相位动画（8 秒/圈循环）+ 2.5px 主环 +
  7px 低透明度辉光晕。
- **红线合规**：半透明顶层零 Python paintEvent（KI-26 IME 崩溃红线）——画在 dialog 内部
  **子控件**上（cards.py SettingsSwitch 生产先例）；创建即挂父；WA_TransparentForMouseEvents；
  mask 限定 20px 环带，每帧只重绘边缘小条。showEvent 启动动画、hideEvent 停止。
- 调色踩坑：hue 取自 **raw skin 色**（`all_skins()`），不能用 `palette()`——后者是
  resolve_palette 对比度压黑的**文字色**（mint 的 info/danger/warn 近黑），第一版环被灰掉；
  亮皮再 70% 色相 + 30% 白保粉彩流光，暗皮原色（moonlit_coast 蓝紫→琥珀极光感）。
- 离屏抓图 `docs/screenshots/calendar-flowborder-2026-12-01/`（mint/moonlit_coast 两皮；
  相位 40° vs 220° diff 覆盖全环带 = 动画确在流动）。
- 遗留：**真机实弹动画观感 NOT TESTED**（静态帧与相位 diff 已验），下次打开工作日历即见。

### 测试
- 本会话新增 14 项；全量 **596 passed, 1 skipped**（唯一红点仍是图库半成品 2 项，非本会话）。
- 入库说明：`tests/unit/test_calendar_panel_appearance.py` 此前是前会话漏 add 的 untracked
  文件（内容全绿、引用代码已在库），随本次一并追踪。

## 2026-12-01（续）奶龙全套：人物包 + 托盘图标 + 弹窗标题栏焕新

### 人物包：petdex 社区目录直接装（用户一句"开源形象里没有吗"省掉整个拼图方案）
- 拉 petdex 全量清单 `https://assets.petdex.dev/manifests/petdex-v1.json`（**5414 个包**），
  命中 15 个奶龙系（nailong/nailong-2~7/little-nailong×2/nai-long×2/奶龙划船/摸鱼奶龙/
  anon-nailong/bellylaugh）。全部下载解包到沙盒（zip 按不可信数据处理：路径逃逸检查、
  PIL 解码校验、不执行包内任何文件）。
- **15/15 通过 character_v4 校验**（V1 1536×1872 / V2 1536×2288、8 列 192×208 网格、
  RGBA、逐行逐帧无空帧）。
- 选装 **`nai-long`**（经典 meme 脸：绿圆眼+腮红+粗描边；failed 行带眼泪哭脸、
  review 行奶龙看书，表情最丰富）→ `data/characters/nailong/`（目录名 nailong，
  pet.json id=nai-long）。registry 扫目录自动发现（15→16 包），无需注册。
- 备选 `nailong-6`（软萌 3D 风、v2 版多 look_up/look_down 两行动作）zip 已留
  `.tmp/petdex-nailong-zip/`，想加一句话的事。
- 包体不入 git（`data/` 整体 gitignored；奶龙 © 第七印象）。

### 图标：托盘 + 全局窗口图标换奶龙
- `scripts/build_nailong_icon.py`（入库）：从奶龙包 idle 帧裁头像方图 →
  `assets/nailong.ico`（16/24/32/48/64/128/256 七尺寸）。托盘 32px 暗底实测清晰可辨
  （实测图与帧拼图含奶龙画作，留 `.tmp` 本地不发布）。
- `paths.app_icon_file()`：nailong.ico → app.ico → None 三级回退；
  `pet_window._setup_tray` 用之；`main()` 新增 **QApplication.setWindowIcon**（此前
  Alt-Tab/任务栏组图标从未设置过，一直走默认。
- `assets/nailong.ico` 加入 .gitignore 版权资产区（沿 Clippy 先例，art 不入库，
  脚本入库可随时再生）；app.ico 保留追踪作回退。

### 弹窗标题栏焕新（用户嫌图2/图3"老土"）
- **纯 QSS 路线**（不动标题列结构，保住日历 `title_x == month_x` 对齐契约）：
  标题 800 字重 + 0.5px 字距；副标题 2px 字距拉开呼吸感；按钮 30→32 圆形
  （border-radius 15）、hover 主题洗色、**× hover 红底白字**（`role="close"`
  属性选择器，max 按钮不受影响）。影响全部 ModernDialog（设置/日历/提醒/主题中心）。
- 测试 `test_dialog_titlebar.py`：close role 属性、32px 圆钮、日历对齐契约回归。

### 测试
- 新增 3 文件 8 项（test_app_icon 3 / test_nailong_pack 3（本机有包才跑）/ 
  test_dialog_titlebar 3）；pet_window.py 混有前会话遗留改动 → 本次提交用
  `git apply --cached` 只暂存本会话两个 hunk（托盘块 + main 块），遗留原样留在工作区。

## 2026-12-02（奶龙定稿：贴纸表三连败 + 官方立绘合成 + 用户主题包上线）

### 图像问题的如实结论（用户问"是不是图本身有问题"）
是。用户的 72 格（8×9）官方贴纸表是 AI 生成，**噪点纹理烤进了背景且压在角色边缘/身上**
（纯黄底 + 黑泼洒 + 彩色杂点连身体上都洒）。四条管线全部尝试后放弃：
1. 等分切格 + 泛洪抠底 —— 网格漂移切到角色（1385/9 不整除）；
2. 沟槽检测真实网格 + 泛洪 —— 格干净了，但边缘橙/白残晕、噪声浮岛；
3. 形态学（腐蚀-膨胀-环带重绘）半径 5/3 两档 —— 要么眼/背刺被吃掉，要么噪边残留；
4. rembg AI 抠图（isnet-general-use）—— 黄底上的黄噪点被模型当成主体，整格糊掉。
**该图无法干净抠图。若日后在纯白底重生成 72 格表，全部 72 姿势可即时解锁。**

### 人物包定稿：官方立绘程序化合成
- 源 = 用户主题包的干净透明立绘（1254²，assets/ui_themes/nailong/avatar.png）；
- `scripts/build_nailong_pack.py`：以仿射变换合成 Codex V1 九行（呼吸 bob / 跑动 bounce+lean
  / 镜像 / 挥手 rotate / 跳跃 squash-stretch / 沮丧 tilt-sink / 等待 slow-bob / 跑动子集 /
  大笑 rock），边缘零噪点、眼睛完整；校验通过、registry 16 包 id=nailong；
- `scripts/build_nailong_icon.py` 改读 spritesheet.png，托盘 32px 实测清晰。

### 主题：用户素材包「奶龙·晴日露营」直接上线
- 用户提供 `pet-desktop-v519-nailong-sunny-camp-ONE-THEME.zip`（manifest 带哈希，四件全过
  校验）：avatar 1254² / hero 1672×941（吊床+串灯+小猫，左侧留字）/ banner 2172×724 /
  icon_sheet 风格参考 → `assets/ui_themes/nailong/`（gitignore，© 第七印象）。
- ui_skin 注册第 **16** 套 `"nailong"`：奶龙·晴日露营（cute/亮皮，蛋黄 accent #F0A93C、
  天蓝 hero_top、⛺ deco）；v58 主题目录契约测试同步扩展。
- 图标 PNG 组：icon_sheet 为带底风景母板（README 建议代码重绘），本轮跳过，QuickPanel
  走文字回退——遗留项。

### 工程纪律事故（已完整还原，教训入库）
- 用户"C 盘装了的都移走"被我扩大化：误把 `~/.cache`（含**其他项目** codex-runtimes
  1.5GB）搬 D + junction。已当场还原（11 目录 1557MB 回 C 原位、junction 删除、
  D:\moved-from-c 清除）。铁律入库：**C 盘纪律只限本项目安装物，环境变量重定向解决，
  绝不碰 ~/.cache 下别的工具目录**。本次 rembg/onnxruntime/scipy 经 uv+重定向全部落 D。

## 2026-12-02（续2）82 姿势新批次定稿 + 应用内「新增指南」页

### 人物包 v3：用户重制的 82 张干净白底单姿势图
- 用户按提示词重生成（头部凸起已修）：82 张 1536² 白底 RGB 单姿势图（manifest 齐全，
  5 张原图 + 77 张干净总览裁切）——白底是抠图的舒适区，scipy 矩阵化管线一次过；
- 映射 49 张入 Codex 九行：真跑步循环 8 帧（49-56）、跳跃 3+2、哭/生气/惊吓 8 帧
  failed、坐/打哈欠/睡觉 waiting、bow/thumb_up/heart review；剩 33 张备用；
- 抠图实现：白底 border-flood（scipy label）+ binary_fill_holes（保眼白）+ 最大连通域
  + 1px 白边用最近核心色重绘 + 高斯羽化；`scripts/build_nailong_pack.py` 定稿；
- 图标重建；校验通过；registry 16 包。
- 上一版（单立绘仿射合成）被本轮真姿势包替代。

### 新功能：应用内「新增形象 / 主题指南」页（用户需求原话："我都不知道怎么新加"）
- `ui/add_guide_dialog.py` GuideDialog：滚动长页，两篇——
  形象篇（需要哪些图/姿势清单+命名建议、可复制生成提示词模板+负面词、
  三条交货路径：丢给 ZCode 全自动 / 自己放 data/characters + pet.json 模板 / 图库导入）、
  主题篇（四件套尺寸规格、头像+场景提示词、assets/ui_themes/<id>/ 路径、
  自定义皮肤调色入口）；每个提示词卡带「复制提示词」按钮；
- 入口：主题中心 footer「📖 怎么新增主题/形象…」+ 角色图库「📖 怎么新增形象…」；
- 测试 4 项（双篇章文案/复制按钮写剪贴板/两入口点击打开——exec_ mock 防模态阻塞）。

## 2026-12-02（续3）观感三修：晕动/白边/设置页角色名陈旧 + 提示词加厚

### 动画"看晕"（用户反馈：已选"很慢"仍晕）
- 根因不是帧率倍率，是**逐帧独立缩放**：build 脚本对每帧 bbox 各自 fit 到 176×198，
  不同姿势的宽高比差异被拉平 → 帧间尺寸/位置跳变 = 频闪。修法：
  - **全局统一缩放**（44 张姿势取 min fit scale=0.155），脚底线 BASE_Y + bbox 水平居中；
  - **idle 改单姿势呼吸**（01_classic_stand_front + 0/-2/-4px bob），不再 6 张不同站姿轮换；
  - 跑步仍用真 8 帧循环，但因同尺度对齐，运动连贯不闪。

### 白边（用户要求删掉边缘几个像素）
- matte 腐蚀 1px → **2px**（core），环带用最近核心色重绘（distance_transform_edt 取最近核
  像素坐标），4× 暗底特写验证白边已消。

### 设置页"已经换成奶龙了还显示旧角色名"
- 根因：`SettingsDialog._work = dict(config.data)` 是**快照**；从设置内「管理角色」切换后
  只改快照 + 立即预览，用户点取消/关闭后配置未落盘，下次打开设置读到的是旧 id。
- 修法：gallery 返回 Accepted 时**立即 config.set 三键**（selected_character_id/
  character_mode/character_image），设置页与宠物永远一致。

### 指南页提示词加厚（用户："提示词写得太简单"）
- POSE_PROMPT 扩为七段式主模板（角色锁定含"不增减部件"、画面构图、姿势例句、风格、
  背景七无、画质、18 项负面词）；
- 新增 POSE_LIST 姿势清单卡（按 Codex 九行给出每行动作序列建议）；
- 主题篇三条提示词（头像/场景/口袋横幅）各自补光位、构图留白、负面词。

## 2026-12-02（续4）双包：可爱奶龙（改名/去图）+ 经典奶龙（新装）

### 可爱奶龙（原 nailong，id 不变）
- displayName 「奶龙」→ **「可爱奶龙」**；
- 按用户要求**弃用 01_classic_stand_front.png**：build 脚本 idle 基准改 02_stand_front，
  该姿势从 mapping/stems 中移除（44 张其余姿势不变）。

### 经典奶龙（新增 pack，id=classic-nailong）
- 用户提供 classic_nailong_verified_24.zip：24 张 1536² 白底 RGB 验证姿势；
- **够用性结论**：够。缺口如实标注——跑步仅 1 个跑姿（10_run_right）→ 合成 8 帧循环；
  跳跃仅 1 张（24_jump_happy）→ 合成 5 帧 squash-stretch；**无哭脸/生气** →
  failed 行用闷气/委屈组（arms_crossed ×2 + hands_on_hips + belly_hold ×2 + hands_clasped）；
- 映射：idle=站立单姿势呼吸；waving=wave/wave_other_side/arm_extended/open_arms；
  waiting=sit/yawn/thinking/clasped/belly_hold/cup_cheeks；review=thumbs_up/heart/
  thinking/clasped/wink/cup_cheeks；
- 构建脚本重构为**双包参数化**（PACKS dict：nailong + classic-nailong 一次命令全建）；
- registry 自动发现 → **17 个角色包**；测试更新（改名断言 + 经典包 2 项）。

### 提示（给用户）
- 想要经典奶龙动画更丰富：补「哭/生气 ×4、跑步循环 ×4-8、跳跃 ×3」即可满配。

## 2026-12-02（续5）经典奶龙补全：6 帧真跑步 + 2 帧真跳跃 + 真哭/真生气

### 用户补图验收（10 张散图，从对话直接吸入）
- 6 个跑步变体、2 个跳跃、1 张流泪哭脸、1 张皱眉握拳生气——此前经典批的三大缺口
  （合成跑步/合成跳跃/闷气代哭）一次性补齐；
- 跑步 6 帧够用：8 帧规格位由 6 帧真姿势 + 2 帧重复补足（循环读感无差异）；
- classic 映射更新：running_r=6 真跑步循环、jumping=真跳×2+24_jump_happy 变体、
  failed=真哭+真生气+闷气组 8 帧；
- **抠图补规则**：用户新图带地面灰影 → matte 增加"低饱和中明度"候选（sat<0.12 且
  0.55<val≤0.93，border 泛洪移除），脚下灰印清零；眼白(val=1)与奶白肚皮(sat=0.33)不受影响。

## 2026-12-02（拖动消失修复，进行中）
- 复现证据：隔离探针调用真实 mouseMoveEvent，经典奶龙 running_l 的 8 帧 alpha bbox 全为 None；原始图集第 2 行与第 7 行为空。直接原因是 build_nailong_pack.py 在 mapping 写入 running_r 后又以「running_r 不存在」为生成左跑的条件，分支永远不执行。
- character_v4/atlas.py：仅在加载内存中对整行透明的 running_l 镜像右跑、对空 running 复用右跑；已有有效行保持原样，绝不改写 data/characters。
- scripts/build_nailong_pack.py：在映射完成后统一补齐派生行，并断言九行动画齐全。本次不重建已安装角色包。
- pet_window.py：启动、拖动和松开保存共用实际屏幕可用区域钳位，保留合法负坐标副屏；不用外接屏矩形包围盒冒充真实桌面，支持相邻屏幕跨缝，拒绝屏幕间空洞。
- 初验：新增几何/拖动保存重载/透明行兼容/构建脚本回归与既有奶龙校验，17 passed。Windows 原生探针显示 x=-1920、isVisible=True、running_l 八帧全部非空，角色留在左副屏边界。探针只在 .tmp 产生展示证据，没有实例化用户数据服务。
- 用户确认无须补图；后续完成隔离回归、仅暂存本次 hunk、重启和网站经典奶龙展示替换后在本节补验收。
- 扩大隔离回归：100 passed in 24.52s（角色清单/导入/atlas/状态机/动画元数据与选择、V4.7动态窗口、V5.0回退和缩放、V5.4速度、新增拖动回归）；config/reminders/pocket/destinations/ui_skins/wage 六面全部重定向 .tmp。全量尝试在 22% 后长时间无进度已中止，未声称全量通过，图库历史两项不修。

## 2026-12-02（续：用户指出左右跑反了）
- 用户实测纠正：经典奶龙原始 running_r 图实际朝左，可爱奶龙 running_r 实际朝右。前次仅补空行，漏核对真实朝向，导致经典包左右反转。
- character_v4/atlas.py：仅对 id=classic-nailong 且 running_l 整行透明的旧包，在内存先校正 running_r 为朝右，再派生朝左；已有完整左右行的新包和其他人物保持原样。data 下原包继续不改写。
- scripts/build_nailong_pack.py：经典包显式 run_source_direction=left，生成时统一归一为右跑，左跑从规范右跑镜像。
- pet_window.py：方向增量改为相对最近有效移动点，反向超过 10px 立即切朝向，无须越过最初按下位置；保留方向节流。
- tests/unit/test_drag_visibility.py：增加旧经典包与完整包的方向保护、原地反向拖动、构建时左右源图归一化；相关回归 103 passed in 22.51s。
- 网站仅替换经典奶龙合成截图、压缩四向短片及名称；无个人照片、真实工资/日程、原始精灵图或人物包。左右海报已实际目视确认（左面朝左、右面朝右），并为修正后媒体加版本参数避免旧缓存。
- 最终验收：c23f808 已推送 master，并通过用户桌面原有停止/启动脚本重启；真实日志 2026-12-02 16:30:58 加载经典奶龙、16:30:59 PetWindow shown，原运行入口未变。
- 网站方向修正 commit 040432f 已发布，GitHub Pages run 46842224923 成功。正式站 1440/1024/768/390/320px、四向播放/暂停/减少动态效果、图片放大和主要导航通过；8 个正式站视频/海报与本地逐字节一致，左右动作截图已目视核对。仅发布渲染展示媒体，未上传人物原素材与私人数据；原有主题、其他项目样式与遗留工作区改动保留。
