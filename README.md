<div align="center">
  <img src="icons/logo.svg" width="84" height="84" alt="VRC-MuteBox Logo" />
  <h1>VRC-MuteBox <code>v2.2.1</code></h1>
  <p><strong>简体中文</strong> · <a href="README_EN.md">English</a></p>
  <p><strong>专为 PC 桌面端 VRChat 打造的免安装置顶悬浮窗 &amp; OSC 无麦党气泡状态盒</strong></p>
  <p>
    提供独立单文件 <code>VRC-MuteBox.exe</code>（无需安装 Python） · <code>Alt+Q</code> 游戏内秒呼出打字自动回游戏 · 右上角常驻状态胶囊
  </p>
  <p>
    <a href="https://github.com/monodykiu-ops/vrc-mutebox/actions/workflows/ci.yml"><img src="https://github.com/monodykiu-ops/vrc-mutebox/actions/workflows/ci.yml/badge.svg" alt="Build Windows EXE" /></a>
    <img src="https://img.shields.io/badge/Version-v2.2.1-06b6d4?style=flat-square" alt="v2.2.1" />
    <img src="https://img.shields.io/badge/Windows-Standalone%20.EXE-2563eb?style=flat-square" alt="Standalone EXE" />
    <img src="https://img.shields.io/badge/VRChat-Official%20OSC%20%26%20EAC%20Safe-8b5cf6?style=flat-square" alt="EAC Safe" />
    <img src="https://img.shields.io/badge/License-MIT-blue?style=flat-square" alt="MIT License" />
  </p>
</div>

---

## v2.2.1 中 / 英 / 日三语界面 + Windows SMTC 听歌识别

- **中 / 英 / 日三语一键热切换**：桌面悬浮窗抽屉顶部与 Web 控制台支持 **`中文` → `English` → `日本語`** 一键免重启实时切换，并新增完整英文文档 [README_EN.md](README_EN.md)。
- **Windows SMTC 全局媒体识别**：新增零依赖的 Windows 10/11 SMTC 后台桥接，**支持识别最小化到系统托盘的网易云/QQ音乐/Spotify 以及浏览器（B站/YouTube Music）正在播放的歌名**，且自动区分“播放中 / 已暂停”，暂停不再挂在头顶（老播放器自动回退 Win32 识别）。

## v2.1.4 设置面板保存按钮置底与高 DPI 适配

- 将桌面端设置页的 **「💾 保存设置并立即生效」** 按钮固定置底，上方设置项改为可滚动容器并动态适配抽屉高度，解决高 DPI 缩放下 AFK 文案下方按钮被截断无法保存的问题。
- 在单行设置输入框（含 AFK 挂机文案）内按 `Enter` 也可立即保存生效。

## v2.1.3 稳定性、多屏与安全优化

- **稳定性与防丢包**：修复多开检测顺序，支持配置文件原子写入防损坏；连续快速发短语时自动在 VRChat 1.65s 冷却期内排队缓冲防丢包；开启 AFK 或修改状态后立即上屏。
- **桌面端交互升级**：快捷短语抽屉支持超过 10 条短语的滚轮滚动；短语编辑弹窗支持多行输入与 `0/144` 实时字数提示；全局热键被其他软件占用时给出明确冲突提示；完整支持多显示器拖拽与断屏坐标自动回正。
- **Web 端与安全性**：动态同步版本号与多端配置、断线自动提示、纯 DOM 安全日志渲染，并收敛本地服务 CORS 与 `/api/config` 参数校验。

## v2.1.2 快捷短语 DIY 编辑

在桌面端打开 **⚙ 面板 → 快捷短语**，或进入网页端的快捷短语区。点击短语右上角的 **编辑**，修改按钮名称和发送内容，再点 **保存**。点击 **取消** 或按 Esc 可放弃修改。

编辑不会发送消息，也不会改变短语的分类、位置或快捷键。例如，修改第 3 条短语后，仍用 **Alt+3** 发送新内容。

## v2.1.1 性能优化

- 关闭轮播并收起面板后，未使用的音乐和前台程序检测会暂停。打开 Web 控制台时仍会更新两项状态。
- 优先读取上次识别到的播放器窗口。窗口失效或前台切换时重新扫描，每 10 秒重新检查播放器顺序。
- 悬浮窗跳过内容未变的控件，网页保留未变化的短语、历史和日志列表。
- 连续打字时合并重复的输入提示，保留开始输入、停笔和发送后的状态切换。

升级前请退出旧版，将新版 EXE 放到原目录，保留 `mutebox_config.json` 即可沿用短语和设置。

## 为什么做 VRC-MuteBox v2.2.1（桌面置顶悬浮窗版）？

在用 **PC 键鼠模式游玩 VRChat** 时，鼠标默认被游戏锁定用于转动视角：如果每次发气泡、切歌名或改状态都要 `Alt+Tab` 切出去打开浏览器网页，操作非常割裂。

**VRC-MuteBox v2.2.1** 彻底告别网页切换，采用 **100% Python 标准库（`Tkinter` + `Win32 API`）** 打造了一套**双态原生置顶悬浮窗**：

1. **右上角常驻「迷你状态胶囊」**：平时只在屏幕角落悬浮一条半透明深色小胶囊，实时显示你当前头顶正在展示的气泡文字（不用找镜子也能随时用余光确认头顶状态！支持任意拖拽保存位置）。
2. **`Alt + Q` 极速呼出打字 → 回车自动归还游戏焦点**：在 VRChat 走路时随时按 **`Alt + Q`** → 屏幕正下方弹出半透明输入条并自动聚焦 → 敲字时游戏内头顶同步浮现 `• • •` 输入动画 → **按下 `Enter` 发送的瞬间，输入条自动隐藏并把鼠标键盘焦点无缝归还给 VRChat**，`WASD` 继续走路毫不卡顿！
3. **免网页「悬浮控制抽屉」**：点击胶囊上的 **`⚙ 面板`** 即可原地展开置顶小面板，直接发送、添加、编辑或删除快捷短语、插入颜文字、开关音乐轮播与 AFK、修改签名模板与透明度。

---

## PC 游戏内全局快捷键一览

全部快捷键均采用 Windows 官方 `RegisterHotKey` 标准注册（非底层键盘钩子，**100% 兼容 EAC 反作弊，零封号风险**）：

| 全局快捷键 | 功能说明 |
| :--- | :--- |
| **`Alt + Q`** *(可在面板内自定义)* | **呼出 / 收起底部极速打字条**（`Enter` 发送并自动切回 VRChat，`Esc` 取消并切回） |
| **`Alt + 1` ~ `Alt + 8`** | **游戏内盲发第 1~8 条快捷短语**（无需呼出任何窗口，不打断游戏视角） |
| **`Alt + M`** | 一键开启 / 暂停「状态与桌面音乐自动轮播」 |
| **`Alt + K`** | 一键开启 / 解除「AFK 暂离挂机计时」 |

---

## 核心特性

- **中 / 英 / 日三语一键切换（`🌐 EN` / `🌐 日本語` / `🌐 中文`）**：桌面悬浮窗与 Web 控制台均支持一键即时切换三语界面并持久化保存。
- **零第三方依赖 · 无黑框静默启动**：纯标准库实现 OSC 1.0 二进制协议，无需 `pip install`。双击 `start_windows.bat` 通过 `pythonw` 无黑框静默启动，任务栏干干净净。
- **聊天优先驻留 + 双行融合防顶替**：发聊天消息后自动驻留（默认 12 秒），第 1 行保留你的聊天话语，第 2 行静默刷新当前音乐与时间；且后台轮播强制静音（`notify=False`），绝不在房间频繁制造提示音噪音。
- **自动桌面听歌识别 & 隐私安全切屏感知**：
  - 自动抓取 **网易云音乐、QQ音乐、酷狗、Spotify、Foobar2000、MusicBee** 当前播放歌名（`{music}`）。
  - 前台软件感知（`{focus}`）采用严格隐私白名单（仅显示 `🥽 VRChat 游玩中`、`🛠️ Unity 改模中`、`🎨 Blender 建模中` 或 `🖥️ 桌面切屏中`，绝不泄露私聊或网页标题）。
- **可选 Web / 手机模式保留**：若偶尔需要手机局域网控制台，仍可通过 `python vrc_mutebox.py --web --lan` 开启（在线模拟器预览：https://monodykiu-ops.github.io/vrc-mutebox/web/ ）。

![VRC-MuteBox Web Simulator Preview](docs/demo-preview.png)

---

## 30 秒快速上手（Windows PC）

1. **在 VRChat 游戏内开启 OSC**：
   按 `R` 打开圆盘菜单（Action Menu） → **Options** → **OSC** → 开启 **Enabled**。
   *(注：VRChat 建议保持默认的无边框窗口化 Borderless 模式，以便置顶悬浮窗正常覆盖在游戏画面上方。)*
2. **下载即用（两种方式任选）**：
   - **方式一：免安装独立单文件版（推荐普通玩家 ⭐，无需安装 Python）**
     前往 [Releases 页面](https://github.com/monodykiu-ops/vrc-mutebox/releases/latest) 直接下载 **`VRC-MuteBox.exe`**（或 `VRC-MuteBox-Windows-x64.zip`），**双击 `VRC-MuteBox.exe`** → 屏幕右上角出现半透明状态胶囊即代表启动成功！（所有自定义短语与设置会自动保存在 `.exe` 同目录下的 `mutebox_config.json`，纯绿色无残留）。
   - **方式二：Python 源码运行（适合开发者）**
     克隆本仓库或下载源码包，直接双击 **`start_windows.bat`**（或运行 `python vrc_mutebox.py`）。
3. 进游戏按 **`Alt + Q`** 即可开始极速打字互动！

---

## 项目结构

```text
vrc-mutebox/
├── start_windows.bat          # Windows 无黑框静默启动脚本（直接启动桌面置顶悬浮窗）
├── vrc_mutebox.py             # 主入口（默认启动 PC 原生悬浮窗，支持 --web 切换网页模式）
├── vrc_mutebox/
│   ├── overlay.py             # 原生 Tkinter + Win32 置顶胶囊、Alt+Q 极速输入条与悬浮抽屉
│   ├── osc.py                 # 纯标准库 OSC 1.0 二进制编解码器（144字/9行安全截断）
│   ├── sensors.py             # Win32 音乐播放器歌名抓取与隐私白名单切屏检测
│   ├── engine.py              # 防刷屏速率保护、聊天优先驻留与双行融合轮播调度器
│   └── server.py              # 可选的本地 HTTP/LAN Web 服务端
├── web/                       # 在线交互模拟器页面（GitHub Pages）
├── scripts/package_release.py # 便携版发行 ZIP 自动打包脚本
└── tests/test_mutebox.py      # OSC 协议、UDP 回环、热键解析与悬浮窗生命周期单元测试
```

---

## 开发与测试

```bash
# 运行全部 24 项测试，涵盖 OSC、短语编辑、中英双语、Windows SMTC 听歌识别、设置保存可见性、热键冲突与安全校验
python -m unittest discover -s tests -v

# 打包便携版发布压缩包到 dist/
python scripts/package_release.py
```

详细更新记录请参阅 [CHANGELOG.md](CHANGELOG.md)。基于 [MIT License](LICENSE) 开源。
