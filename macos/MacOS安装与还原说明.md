# HD2 Tactical Cursors — macOS 安装与还原说明

本套装配套 Windows 版《HD2 Tactical Cursors》生成，**全部素材直接复用仓库 `build.py` 既有的矢量渲染**，没有新增或重画任何图案；同样**不涉及绝地潜兵表盘**相关内容。

macOS 系统不像 Windows 那样内置"第三方光标安装"入口，系统光标以 CoreGraphics 私有接口注册。本包采用 macOS 事实上的开源光标管理器 **Mousecape** 的导入格式（cape v2.0：单文件 plist + 帧竖向拼接的 PNG sprite sheet），应用/还原都通过 Mousecape 完成，**不修改任何系统文件、不需要关闭 SIP**。

## 一、交付物（本目录）

| 文件 | 说明 |
| --- | --- |
| `HD2 Tactical Cursors.cape` | Mousecape 可直接导入的套装文件（cape v2.0，含 30 个 macOS 光标标识符、1x + 2x 双倍率、动画帧率与 Windows `.ani` 相同 ≈83 毫秒/帧） |
| `HD2-Tactical-Cursors-macOS.zip` | 上面 `.cape` + 本说明的传输包（AirDrop/网盘/U 盘均可） |
| `frames/` | 逐帧 PNG 对照素材（每个角色 32px 与 64px 各一套，含热点标注），供人工核对帧序/热点或用其他工具重组 |
| `build_macos.py` | 本地打包工具：在装有 Python 3 + Pillow 的机器上执行 `python macos/build_macos.py` 即可从仓库现有渲染重新生成以上全部内容 |

## 二、安装步骤

1. 在 Mac 上安装 [Mousecape](https://github.com/alexzielenski/Mousecape)（开源、免费）：
   - 从 GitHub Releases 下载最新 build（当前为 build 1813）；若系统较新，也可用 master 分支自建（2024-07 有接口修复）。
   - 首次运行会要求授予"辅助功能"权限（系统设置 → 隐私与安全性 → 辅助功能），按提示勾选 Mousecape。
2. 把 `HD2 Tactical Cursors.cape` 拷贝到 Mac，双击打开（或拖进 Mousecape 窗口），套装会出现在左侧库列表。
3. 选中 **HD2 Tactical Cursors**，点击 **Apply（应用）**，光标立即生效。
4. 想开机自动生效：Mousecape 设置里勾选开机启动/自动应用（上游存在个别系统版本重启后需手动重新 Apply 的已知问题，重新点一次 Apply 即可）。

## 三、还原（回滚）步骤

- **常规还原**：打开 Mousecape，选中 HD2 Tactical Cursors，点 **Restore（还原）**；或改选其他套装/默认。Mousecape 在每次 Apply 前会自动备份系统原始光标，Restore 用的就是这份备份。
- **兜底**：如果界面异常，注销并重新登录（或重启）即可回到系统默认光标——本套装只做运行时注册，不改磁盘上的系统资源。
- 卸载 Mousecape 前先执行一次 Restore，再删除 App。

## 四、与 Windows 版的角色映射

| Windows 角色 | macOS 覆盖 | 标识符 |
| --- | --- | --- |
| 正常选择 Arrow | 主箭头 | `com.apple.coregraphics.Arrow` |
| 帮助选择 Help | 帮助 | `com.apple.cursor.40`；并近似覆盖上下文菜单箭头 `com.apple.coregraphics.ArrowCtx` |
| 后台运行 AppStarting | 应用启动/繁忙 | `com.apple.cursor.4`（雷达动画 ×12 帧） |
| 忙碌 Wait | 系统等待（沙漏/转轮位） | `com.apple.coregraphics.Wait`（雷达动画 ×12 帧） |
| 精确选择 Crosshair | 十字 | `com.apple.cursor.7`、`.8` |
| 文本选择 IBeam | 文本输入 | `com.apple.coregraphics.IBeam` |
| 不可用 No | 禁止 | `com.apple.cursor.3` |
| 垂直/水平/对角/移动 SizeNS·WE·NWSE·NESW·All | 上下/左右/对角/窗口边缘/移动调整 | `com.apple.cursor.21~23`、`.17~19`、`.27/28/31/32/34~38`、`.39`；另近似覆盖 `com.apple.coregraphics.Move` |
| 链接选择 Hand | 链接/点按 | `com.apple.cursor.13` |
| 手写 NWPen、候选 UpArrow、位置 Pin、人员 Person | —（macOS 无对应光标） | 按要求未重画、未映射 |

已知近似：`ArrowCtx`/`Move` 复用最接近的既有图案；单向调整标识符（如"向上调整"）使用与 Windows 相同的双向箭头图。这些都不影响还原——Restore 会整体回到系统默认。

## 五、本机已验证 / Mac 实机待验

**已在本机（Windows）验证**：cape 为合法 plist 且顶层键/光标键名与 Mousecape 官方样例 cape 完全一致（含键类型）；30 个标识符全部属于 Mousecape `cursorMap` 真实集合；逐角色核对热点数值（与 `build.py` 角色表一致、按 32pt 等比换算）、帧数（动画 12 帧，在 CGS 允许的 1..24 内）、sprite sheet 尺寸（32×32n / 64×64n）、RGBA 带非空 alpha、sheet 顶帧与渲染帧一一对应（并抽样目视确认雷达动画帧序自帧 0 起顺时针推进）。

**需 Mac 实机确认**（Windows 无法替代）：
1. **动画播放方向**：帧 0 位于 sheet 顶部，与 capeify 及 Mousecape 自身合成逻辑一致，但 WindowServer 实际切片方向无法在本机实测。若 Mac 上 Wait/AppStarting 动画方向反了，运行 `python macos/build_macos.py --reverse` 重新生成并重新导入即可。
2. Mousecape 在你的 macOS 版本上是否可用：社区实测 macOS Sequoia 及更早版本可用；**macOS 26 Tahoe 上游存在未解决 issue**（替换失败/未适配），Tahoe 用户暂不建议尝试。
3. 热点手感与 2x 表现在 Retina 屏上的清晰度（数值已换算，需目视确认）。

## 六、本地重新生成

```bash
# 依赖：Python 3.10+、Pillow（pip install pillow）
python macos/build_macos.py            # 生成 .cape + frames/
python macos/build_macos.py --zip      # 同时打包 zip
python macos/build_macos.py --verify   # 只做结构校验
```

素材完全来自仓库 `build.py`，若上游更新了光标渲染，重跑本脚本即可同步到 macOS 包。
