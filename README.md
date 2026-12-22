# ⚡ python-office 桌面版

基于开源项目 [CoderWanFeng/python-office](https://github.com/CoderWanFeng/python-office) 的 **81 项功能**，用 PySide6 重新实现的桌面客户端。

无需写代码、无需记命令行，点选参数即可完成日常办公自动化。

---

## ✨ 功能一览（81 项 / 14 分类）

| 分类 | 数量 | 主要功能 |
|------|------|----------|
| 📕 PDF 处理 | 13 | 转 Word、转图片、文本转 PDF、合并、拆分、加密解密、水印、删页 |
| 📊 Excel 处理 | 12 | 模拟数据、合并拆分、转 PDF/CSV/JSON/Markdown、搜索、去重、对比、列统计 |
| 📄 Word 文档 | 5 | 转 PDF、合并、doc/docx 互转、提取图片 |
| 🖼️ 图像处理 | 9 | 压缩、水印、词云、铅笔画、卡通化、GIF、二维码解析、下载 |
| 📁 文件处理 | 10 | 批量重命名、前后缀、插入、清单导出、搜索、分组 |
| 🎬 PPT 处理 | 3 | 转 PDF、转图片、合并 |
| 🎥 视频处理 | 5 | 视频转 MP3、音频转文字、加水印、文本转语音、剪辑 |
| 🛠️ 实用工具 | 10 | 翻译、二维码、密码、天气、URL转IP、彩票、测速、文章生成 |
| 🔤 Markdown | 1 | Excel 转 Markdown 表格 |
| 💰 金融计算 | 1 | 股票 T+0 收益计算 |
| 🔍 OCR 识别 | 1 | 增值税发票识别导出 Excel |
| 🌐 网页处理 | 1 | 网页转电子书（TXT/PDF） |
| 💬 微信自动化 | 7 | 发消息、定时、群发、发文件、收消息、关键词/智能聊天 |
| 🏷️ 标注处理 | 3 | 筛选未标注图像、修改 XML 标签、筛选无标注 JSON |

标记 ☁ 的技能需要联网或云端密钥（翻译、天气、OCR、语音识别、微信自动化等）。

---

## 📦 下载与安装

各平台安装包与源代码在 [Releases](https://github.com/ljqing/python-office-desktop/releases) 页面下载，仓库本身不存放编译产物：

| 平台 | Release 资产 | 使用方法 |
|------|-------------|----------|
| Windows 10/11 (x64) | `python-office-desktop-v*-win64.zip` | 解压后双击 `python-office-desktop.exe`，免安装 Python |
| macOS (Apple Silicon) | `python-office-desktop-v*-macos-arm64.tar.gz` | 解压后把 `.app` 拖入「应用程序」；首次打开需在「系统设置 → 隐私与安全性」放行 |
| Linux (x64) | `python-office-desktop-v*-linux-x64.tar.gz` | 解压后运行 `./python-office-desktop/python-office-desktop`（需 Qt 运行库） |
| 源代码 | `python-office-desktop-v*-source.zip` / `.tar.gz` | 解压后按下方「源码运行」或「打包成 exe」操作 |

> 多平台构建由 `.github/workflows/release.yml` 自动完成：推送 `v*` 标签后，GitHub Actions 会在 Windows / macOS / Linux 三个环境分别构建并上传到同一 Release。

---

## 🚀 运行

### 方式一：源码运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动
python main.py
```

Windows 用户也可直接双击 `run.bat`。

### 方式二：打包成 exe

```bash
# 双击 build.bat，或手动执行：
python -m PyInstaller build.spec --noconfirm
```

打包结果位于 `dist/python-office-desktop/`，双击其中的 `python-office-desktop.exe` 即可运行，无需安装 Python。

---

## 📖 使用说明

1. **左侧**选择功能分类，或直接在顶部**搜索**技能名称。
2. **中间**点击具体技能。
3. **右侧**填写参数（文件/目录参数可点「浏览」选择），点击 **▶ 运行**。所有功能的**输出文件默认保存到系统桌面**，输出参数留空即可；如手动填写路径，程序会自动补齐对应扩展名（如 `.docx` / `.pdf` / `.xlsx` / `.png`）。
4. 底部「运行日志 / 结果」显示执行输出；生成文件后点「打开结果文件」定位。
5. 点击顶部 **🧪 单元测试**：自动为全部 81 项功能准备临时测试文件，逐项执行并验证结果（生成文件是否存在、是否为空、DOCX/XLSX/PDF/图片/JSON 等格式是否可读、文本输出是否有效），实时显示通过/失败/跳过统计与耗时，可查看单项完整日志并导出文本报告。

> 单元测试只写入系统临时目录，不触碰你的文件。依赖云密钥、真实微信窗口、Office COM 或可选库的功能默认标为「跳过」并注明原因；勾选「尝试执行需外部依赖的功能」可强制运行以查看真实报错。

---

## ✅ 测试覆盖情况

当前版本内置自动化测试套件（`app/core/unit_test.py`），**81 项功能中已实际测试通过 60 项，失败 0 项，未测试 21 项**（自动跳过，原因见下表）。

### 按分类统计

| 分类 | 总数 | ✅ 已测试通过 | ⚠️ 未测试 |
|------|------|--------------|-----------|
| 📕 PDF 处理 | 13 | 13 | 0 |
| 📊 Excel 处理 | 12 | 12 | 0 |
| 📄 Word 文档 | 5 | 2 | 3 |
| 🖼️ 图像处理 | 9 | 7 | 2 |
| 📁 文件处理 | 10 | 10 | 0 |
| 🎬 PPT 处理 | 3 | 0 | 3 |
| 🎥 视频处理 | 5 | 0 | 5 |
| 🛠️ 实用工具 | 10 | 10 | 0 |
| 🔤 Markdown | 1 | 1 | 0 |
| 💰 金融计算 | 1 | 1 | 0 |
| 🔍 OCR 识别 | 1 | 0 | 1 |
| 🌐 网页处理 | 1 | 1 | 0 |
| 💬 微信自动化 | 7 | 0 | 7 |
| 🏷️ 标注处理 | 3 | 3 | 0 |
| **合计** | **81** | **60** | **21** |

### ✅ 已测试并通过（60 项）

校验内容包括：执行无异常、结果文件已生成且非空，并进一步检查 DOCX / XLSX / PDF / 图片 / JSON 等格式可读性、文本输出有效性。

- **PDF 处理（13/13）**：PDF 转 Word、PDF 转图片、文本转 PDF、拆分 PDF、合并 PDF、删除 PDF 页面、加密 PDF、解密 PDF、PDF 文字水印、PDF 图片水印、PDF 参数化水印、PDF 快速水印、PDF 交互式水印
- **Excel 处理（12/12）**：生成模拟数据、合并 Excel 到多 Sheet、拆分 Sheet 为文件、合并为单个 Sheet、搜索 Excel 内容、按列拆分 Excel、Excel 转 PDF、Excel 转 CSV、Excel 转 JSON、列统计分析、Excel 去重、Excel 差异对比
- **Word 文档（2/5）**：合并 Word、提取 Word 图片
- **图像处理（7/9）**：压缩图片、图片转 GIF、图片加水印、下载图片、生成词云、图片转铅笔画、去除水印
- **文件处理（10/10）**：批量替换文件名、文件名插入内容、文件名加前缀、文件名加后缀、文件清单导出、按类型插行、搜索指定类型文件、按名称分组文件、查找文件列表、按 Excel 批量重命名
- **实用工具（10/10）**：文本翻译、生成二维码、生成随机密码、查询天气、URL 转 IP、生成彩票号码、生成仿写文章、生成 WiFi 密码表、网络测速、课程信息
- **Markdown（1/1）**：Excel 转 Markdown
- **金融计算（1/1）**：股票 T+0 收益计算
- **网页处理（1/1）**：网页转电子书
- **标注处理（3/3）**：筛选未标注图像、修改 XML 标签、筛选无标注 JSON

### ⚠️ 未测试 / 自动跳过（21 项）

这些功能依赖本机 Office、云端密钥、真实微信窗口或可选第三方库，在自动化测试中会安全跳过，**尚未在自动套件中验证实际运行效果**：

| 分类 | 功能 | 未测试原因 |
|------|------|-----------|
| Word 文档 | Word 转 PDF、Doc 转 Docx、Docx 转 Doc | 需本机安装 Microsoft Word（COM 转换） |
| 图像处理 | 图片转卡通 | 需百度 AI 图像美化 API Key / Secret |
| 图像处理 | 解析二维码 | 需安装 `opencv-python` 或 `pyzbar` |
| PPT 处理 | PPT 转 PDF、PPT 转图片 | 需本机安装 Microsoft PowerPoint（COM 转换） |
| PPT 处理 | 合并 PPT | 需安装 `python-pptx` |
| 视频处理 | 视频转 MP3、视频加水印、视频剪辑 | 需安装 `moviepy` 及 ffmpeg |
| 视频处理 | 音频转文字 | 需腾讯云 ASR 凭证 |
| 视频处理 | 文本转语音 | 需安装 `pyttsx3` 及系统语音引擎 |
| OCR 识别 | 增值税发票识别 | 需百度 OCR 发票识别 AppID / APIKey |
| 微信自动化 | 发送消息、定时发送消息、关键词自动回复、发送文件、群发消息、接收消息、智能聊天机器人 | 会操作真实微信窗口，需桌面微信 + `PyOfficeRobot` |

> 在单元测试窗口勾选「尝试执行需外部依赖的功能」可强制运行上述项目，查看真实的成功或报错结果；具备对应环境后（如安装 `python-pptx`、`opencv-python`），对应项会自动纳入测试而不再跳过。命令行也可直接运行 `python -c "import sys; sys.path.insert(0,'.'); from app.core.unit_test import run_all_tests; print(run_all_tests().to_text())"` 生成完整报告。

---

## 📕 PDF 转 Word 说明

`PDF 转 Word` 支持保留页面尺寸、文字字号/加粗/颜色/对齐、表格与图片，并提供三种模式：

| 模式 | 说明 |
|---|---|
| **智能（推荐）** | 还原文字、表格与图片；若检测到扫描件（几乎无文字且以图片为主），自动转为整页图片，避免生成空白 Word |
| **文本保真** | 仅提取文字与图片，不做表格识别 |
| **整页图片** | 每页渲染为图片插入 Word，最大程度保留原貌（不可编辑） |

- 加密 PDF 请在「打开密码」中填写密码。
- 输出路径留空时自动生成同目录同名 `.docx`；手填文件名不带后缀也会自动补 `.docx`。
- 图片模式生成的 Word 不可编辑文字，如需可编辑请先使用「OCR 识别」功能。

---

## ⚠️ 环境依赖说明

- **Word/PPT 转 PDF、doc/docx 互转**：需要本机安装 Microsoft Word / PowerPoint（通过 COM 调用）。
- **微信自动化**：需要 Windows + 桌面微信已登录 + `pip install PyOfficeRobot`。
- **OCR / 卡通化 / 语音识别**：需要对应平台的 API 密钥（百度 / 腾讯云），在表单中填写。
- **翻译 / 天气 / 测速 / 下载**：需要联网。
- 其余 PDF / Excel / 图片 / 文件 / 工具等功能均为本地实现，离线可用。

可选依赖（按需安装）：

```bash
pip install pywin32          # Word/PPT COM 转换
pip install PyOfficeRobot    # 微信自动化
pip install moviepy pyttsx3  # 视频/语音功能
pip install pyzbar           # 二维码解析备用方案
```

---

## 🏗️ 项目结构

```
python-office-desktop/
├── main.py                  # 入口
├── requirements.txt         # 依赖
├── build.spec               # PyInstaller 跨平台配置
├── build.bat / run.bat      # 一键打包 / 运行
├── .github/workflows/
│   └── release.yml          # 打 tag 自动构建三平台安装包并发布
├── scripts/
│   └── build_release.py     # 将构建产物打包为平台分发包
├── assets/                  # 应用图标（png / ico / icns）
└── app/
    ├── core/
    │   ├── schema.py        # 参数与技能数据模型
    │   ├── registry.py      # 81 项技能声明式注册表
    │   ├── engine.py        # 执行引擎 + 输出捕获
    │   └── unit_test.py     # 81 项自动化测试夹具与结果校验
    ├── impl/                # 14 个分类后端实现
    │   ├── pdf_impl.py / excel_impl.py / word_impl.py / ...
    │   └── _helpers.py
    └── ui/
        ├── main_window.py   # 主窗口
        ├── form_widget.py   # 动态表单
        ├── worker.py        # 后台线程
        ├── test_dialog.py   # 单元测试窗口
        └── theme.py         # 主题样式
```

---

## 📜 许可

原项目采用 Apache-2.0 许可。本桌面客户端为学习/二次开发用途。
