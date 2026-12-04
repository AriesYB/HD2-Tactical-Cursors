# HD2 Tactical Cursors

绝地潜兵（Helldivers 2）风格的战术光标包，同时支持 **Windows 10/11** 与 **macOS**。

![HD2 Tactical Cursors 光标总览](preview.png)

![高清最大档对比](preview-hd.png)

## 功能亮点

- **战术终端 UI 风格**：还原 Helldivers 2 配装参谋界面的切角面板、扫描线与瞄准刻度语言。
- **黄黑配色**：主色 `#ffe81f` 战术黄、辅助色 `#ffb901` 琥珀、描边墨黑 `#10100b`，深色桌面上同样清晰。
- **Windows 全状态覆盖**：17 种系统指针状态，静态指针提供 32–256 像素原生多档，并附带 1280 像素素材应对超高缩放。
- **macOS 全标识符覆盖**：标准版覆盖 30 个系统光标标识符，Tahoe 版覆盖 39 个；1x/2x 双倍率适配 Retina。
- **动画帧率一致**：Windows `.ani` 与 macOS `.cape` 的雷达动画均为 12 帧、约 83 毫秒/帧，两端观感统一。
- **macOS 额外 Tahoe 主题**：针对 macOS 26 Tahoe 新增的光标标识符提供独立套装，可与标准版同时导入。

## 下载与安装

在线下载入口：<https://ikanp.top/hd-cursor/>

### Windows

仓库根目录的 [`HD2 Tactical Cursors.zip`](HD2%20Tactical%20Cursors.zip) 为完整安装包。

1. 将 ZIP **完整解压**到任意文件夹。
2. 双击 `Install.cmd`。安装程序会把光标复制到当前用户的本地应用数据目录，注册「HD2 Tactical Cursors」方案，并打开鼠标属性；无需管理员权限。
3. 在「鼠标属性 → 指针 → 方案」下拉框中选择 **HD2 Tactical Cursors**，点击「应用」。
4. 恢复默认：在同一处选回「Windows 默认（系统方案）」并应用。

安装脚本会根据当前指针大小与主屏显示缩放选择素材；修改指针大小或显示缩放后，可重新运行 `Install.cmd`。如需为高缩放屏幕强制使用 1280 像素素材，运行 `Install.cmd -ExtraHiDPI`。

### macOS

macOS 通过开源光标管理器 [Mousecape](https://github.com/alexzielenski/Mousecape) 导入，不修改系统文件、无需关闭 SIP。

1. 安装 Mousecape，并按提示授予「辅助功能」权限。
2. 下载 [`macos/HD2-Tactical-Cursors-macOS.zip`](macos/HD2-Tactical-Cursors-macOS.zip)，或直接使用以下两个套装文件：
   - [`HD2 Tactical Cursors.cape`](macos/HD2%20Tactical%20Cursors.cape)：标准版，覆盖 30 个光标标识符。
   - [`HD2 Tactical Cursors - Tahoe.cape`](macos/HD2%20Tactical%20Cursors%20-%20Tahoe.cape)：macOS 26 Tahoe 专用，覆盖 39 个标识符。
3. 双击 `.cape` 文件或拖入 Mousecape 窗口完成导入，选中主题后点击 **Apply（应用）**。
4. 恢复默认：在 Mousecape 中选择 **Restore（还原）**；Mousecape 会在应用前自动备份系统原始光标。

完整步骤、回滚说明与已知兼容问题见 [`macos/MacOS安装与还原说明.md`](macos/MacOS%E5%AE%89%E8%A3%85%E4%B8%8E%E8%BF%98%E5%8E%9F%E8%AF%B4%E6%98%8E.md)。

## 光标角色对照（Windows）

| 角色文件 | 系统状态 | 说明 |
| --- | --- | --- |
| `Arrow.cur` | 正常选择 | 主选择箭头 |
| `Help.cur` | 帮助选择 | 带问号的帮助箭头 |
| `AppStarting.ani` | 后台运行 | 雷达扫描动画（12 帧） |
| `Wait.ani` | 忙碌 | 雷达扫描动画（12 帧） |
| `Crosshair.cur` | 精确选择 | 十字准星 |
| `IBeam.cur` | 文本选择 | 文本插入光标 |
| `NWPen.cur` | 手写 | 笔形光标 |
| `No.cur` | 不可用 | 禁止符号 |
| `SizeNS.cur` | 垂直调整 | 上下调整 |
| `SizeWE.cur` | 水平调整 | 左右调整 |
| `SizeNWSE.cur` | 对角调整 ↘ | 左上—右下调整 |
| `SizeNESW.cur` | 对角调整 ↙ | 右上—左下调整 |
| `SizeAll.cur` | 移动 | 四向移动 |
| `UpArrow.cur` | 候选选择 | 向上候选箭头 |
| `Hand.cur` | 链接选择 | 抓取/点按手势 |
| `Pin.cur` | 位置选择 | 位置标记 |
| `Person.cur` | 人员选择 | 人员标记 |

macOS 版按系统实际使用的光标标识符映射上述角色；macOS 没有对应状态的 `NWPen`、`UpArrow`、`Pin`、`Person` 不做映射。详细对应关系见 macOS 安装说明。

## 从源码构建

依赖 Python 3.10+ 与 [Pillow](https://python-pillow.org/)：

```bash
pip install pillow
```

**Windows 光标包、预览图与 ZIP：**

```bash
python build.py
```

脚本会重新生成 `package/Cursors/`、`preview.png`、`preview-hd.png` 与 `HD2 Tactical Cursors.zip`。

**macOS Mousecape 套装：**

```bash
python macos/build_macos.py          # 生成标准版、Tahoe 版 .cape 与逐帧对照素材
python macos/build_macos.py --zip    # 额外打包传输用 ZIP
python macos/build_macos.py --verify # 仅校验已生成的 .cape
```

macOS 构建复用根目录 `build.py` 的同一套矢量渲染，不新增或重画素材。

## 致谢

- 素材复用原《HD2 Tactical Cursors》Windows 版的渲染结果，指针图形为原创设计。
- 灵感来自 **Helldivers 2** 的战术 UI。本项目为社区作品，与 Arrowhead Game Studios 无关。
- macOS 光标导入依赖开源项目 [Mousecape](https://github.com/alexzielenski/Mousecape)。

## License

本项目尚未指定开源许可证（No license specified）。在补充许可证之前，请勿默认获得复制、修改或再分发授权。
