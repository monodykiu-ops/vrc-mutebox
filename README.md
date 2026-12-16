<div align="center">
  <img src="icons/logo.svg" width="84" height="84" alt="VRC-MuteBox Logo" />
  <h1>VRC-MuteBox</h1>
  <p><strong>VRChat 无麦党（Mute）&amp; 听歌挂机党轻量级零依赖 OSC 气泡状态盒</strong></p>
  <p>
    零第三方依赖（无需 pip install） · 官方 OSC 协议 100% 合规 · 手机局域网无线打字 · 双行聊天+音乐融合防顶替
  </p>
  <p>
    <img src="https://img.shields.io/badge/VRChat-Official%20OSC-06b6d4?style=flat-square" alt="VRChat Official OSC" />
    <img src="https://img.shields.io/badge/Dependencies-Zero%20(Pure%20Stdlib)-3b82f6?style=flat-square" alt="Zero Dependencies" />
    <img src="https://img.shields.io/badge/Mobile%20VR-LAN%20Remote-8b5cf6?style=flat-square" alt="Mobile VR LAN Remote" />
    <img src="https://img.shields.io/badge/License-MIT-blue?style=flat-square" alt="MIT License" />
  </p>
</div>

---

## 为什么做 VRC-MuteBox？

很多 **VRChat 无麦党（Mute 玩家）、桌面党与听歌挂机党** 在使用现有 OSC 状态工具时经常遇到三大痛点：

1. **装环境劝退**：动辄需要安装几百 MB 运行库或 `pip install` 一堆容易报错的第三方包。
2. **打字慢 / 头显打字难受**：戴着 Quest / Pico / Vive 头显用激光笔戳虚拟键盘极慢，等敲完字朋友已经走开了。
3. **音乐轮播把刚发的聊天顶掉**：传统状态栏每隔 5 秒刷新一次歌名，导致你刚发出去的一句聊天话语 2 秒后就被歌名覆盖，朋友根本没来得及看清！

**VRC-MuteBox** 采用 **100% Python 标准库纯原生实现 OSC 1.0 二进制协议**（双击即跑，零 `pip` 依赖），并专门设计了**聊天优先驻留 + 双行融合显示 + 手机局域网无线打字**体验：

![VRC-MuteBox Console Preview](docs/demo-preview.png)

---

## 核心特性

- **100% 官方 OSC 协议 · 零依赖开箱即用**
  - 纯标准库实现 RFC 规范 OSC 1.0 UDP 数据包编解码（`/chatbox/input`、`/chatbox/typing`、`/avatar/parameters/*`），完全符合 VRChat 官方规范，**零 EAC 反作弊风险**。
- **实时“正在输入...”气泡联动 + 颜文字/快捷短语宏面板**
  - 你在输入框敲字的瞬间，游戏内角色头顶会自动浮现官方 `• • •` 正在输入动画气泡，提示好友稍等。
  - 内置分类快捷短语（打招呼 / 夸模型 / 求合照 / 暂离倒水 / 晚安）与高频颜文字栏，支持随时添加个人专属短语，点击一秒上屏。
- **头显党福音：手机/平板秒变无线打字键盘（`--lan` 模式）**
  - 开启局域网模式后，同一 Wi-Fi 下直接用手机浏览器打开控制台地址，戴着头显盲摸手机输入法或点按快捷短语卡片即可实时发气泡，也可固定在 `OVR Toolkit` / `XSOverlay` 手腕悬浮窗中。
- **智能「聊天优先驻留」与「双行融合轮播」**
  - **绝不顶掉聊天**：发送手动消息后自动进入优先驻留倒计时（默认 12 秒），或开启**双行融合模式**（第 1 行保留你刚说的话，第 2 行静默刷新当前音乐与时间）。
  - **静音防骚扰设计**：手动发消息可选开启提示音（`notify=True`），而后台音乐/时间/AFK 轮播强制静默更新（`notify=False`），绝不在房间里频繁制造提示音噪音。
- **自动听歌识别 & 隐私安全的切屏状态**
  - Windows 下零依赖自动识别 **网易云音乐、QQ音乐、酷狗、Spotify、Foobar2000、MusicBee** 当前播放曲目（`{music}`）。
  - **隐私白名单切屏感知（`{focus}`）**：仅识别 `🥽 VRChat 游玩中`、`🛠️ Unity 改模中`、`🎨 Blender 建模中` 或通用 `🖥️ 桌面切屏中`，**绝不读取或泄露浏览器与私聊窗口标题**。
- **一键 AFK 暂离计时 & 模型参数同步**
  - 开启 AFK 自动统计离开时长（如 `💤 AFK 暂离挂机中（已离开 12m）`），并支持同步触发 Avatar 身上的布尔参数（如 `/avatar/parameters/AFK = True` 触发睡眠姿势或挂机牌）。

---

## 在线体验与快速上手

### 1. 免安装在线交互模拟器

直接打开在线演示页：**https://monodykiu-ops.github.io/vrc-mutebox/web/** ，无需启动游戏即可在网页端实时预览 VRChat 头顶双行气泡效果、快捷短语宏面板与 OSC 数据包日志。

### 2. 本地启动直连 VRChat（仅需 Python 3.8+，无需安装任何第三方库）

1. **在 VRChat 游戏内开启 OSC**：
   按下 `R`（或手柄长按菜单键）打开圆盘菜单（Action Menu） → **Options** → **OSC** → 开启 **Enabled**。
2. **下载并启动 VRC-MuteBox**：
   - 从 [Releases](https://github.com/monodykiu-ops/vrc-mutebox/releases) 下载 `vrc-mutebox-v1.0.0.zip` 解压（或 `git clone https://github.com/monodykiu-ops/vrc-mutebox.git`）。
   - **Windows 用户**：直接双击运行 **`start_windows.bat`**（默认开启电脑端 + 手机局域网无线端）！
   - **命令行运行**：
     ```bash
     # 仅本机浏览器访问 (http://127.0.0.1:7860)
     python vrc_mutebox.py

     # 开启局域网手机/平板无线访问，并指定端口
     python vrc_mutebox.py --lan --port 7860
     ```

---

## 可用轮播模板变量

| 变量名 | 示例输出 | 说明 |
| :--- | :--- | :--- |
| `{music}` | `YOASOBI - 群青` | 自动抓取桌面音乐播放器当前曲目（无播放时自动跳过纯音乐模板） |
| `{time}` | `21:45` | 本地当前时间 (`HH:MM`) |
| `{focus}` | `🛠️ Unity 改模中` | 隐私安全的当前前台软件状态 |
| `{custom}` | `无麦安静听大家聊天中` | 你在右侧面板自定义的常驻签名 |
| `{afk_duration}` | `15m` | 开启 AFK 模式后的自动累计离开时长 |

---

## 项目结构

```text
vrc-mutebox/
├── vrc_mutebox.py             # 零依赖命令行启动入口
├── start_windows.bat          # Windows 一键启动脚本（自动开启局域网手机无线端）
├── vrc_mutebox/
│   ├── osc.py                 # 纯标准库 OSC 1.0 二进制编解码器与 VRChat 144字/9行安全截断
│   ├── sensors.py             # Win32 音乐播放器曲目抓取与隐私安全前台进程感知
│   ├── engine.py              # 防刷屏速率保护、聊天优先驻留与双行融合轮播引擎
│   └── server.py              # 本地多线程 HTTP & REST API 服务
├── web/                       # 赛博毛玻璃 Web 控制台（同时支持本地直连与静态在线模拟）
├── scripts/package_release.py # 便携版发行 ZIP 自动打包脚本
└── tests/test_mutebox.py      # OSC 4字节对齐、UDP 回环与引擎自动化测试
```

---

## 开发与测试

```bash
# 运行全部 OSC 协议对齐、本地 UDP 套接字回环与 API 测试
python -m unittest discover -s tests -v

# 打包便携版发布压缩包到 dist/
python scripts/package_release.py
```

---

## 开源协议

基于 [MIT License](LICENSE) 开源，祝你在 VRChat 逛图与交友愉快！
