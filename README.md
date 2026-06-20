# Docsify Build Sidebar (Python)

跨平台 (Windows / Linux / macOS) 版本，功能等价于
<https://github.com/xxxxue/Docsify-Build-Sidebar> 。

为 Docsify 文档项目自动生成侧边栏：

- 在根目录生成 `_sidebar.md`
- 在 **每个子目录** 也生成 `_sidebar.md`（带「返回首页 / 返回上一级」链接）
- 默认同时把内容写入 `README.md`（可关闭）

输出支持 [rich](https://github.com/Textualize/rich) 美化（彩色面板、目录树、表格）；
未安装 rich 时自动降级为纯文本，功能完全不受影响。

---

## 依赖

- Python 3.6+
- 可选：`rich`（仅用于美化输出）

```bash
pip install rich      # 可选，不装也能用
```

---

## 快速开始

```bash
# 不带任何参数 —— 显示帮助信息
python build_sidebar.py

# 预览将要生成的内容（不写任何文件）
python build_sidebar.py --dry-run

# 真正生成文件
python build_sidebar.py --build
```

---

## 两种运行模式

脚本 **必须** 指定一种模式才会执行（防止误操作覆盖文件）。

| 模式 | 参数 | 说明 |
|------|------|------|
| 预览模式 | `-n` / `--dry-run` | 扫描目录并展示将要生成的侧边栏结构、文件列表和根 `_sidebar.md` 内容，**不写入任何文件**。适合先确认结果。 |
| 生成模式 | `-b` / `--build` | 真正在磁盘上生成 `_sidebar.md`（以及 `README.md`）。 |

- 不带任何参数，或使用 `-h` / `--help` → 显示帮助信息。
- 带了参数但 **没有** 指定 `-n` 或 `-b` → 报错并提示选择模式。
- `-n` 与 `-b` 互斥，不能同时使用。

---

## 命令行参数

```
用法: build_sidebar.py [-h] [--home HOME] [--no-readme] [--no-rich] [-v]
                       [-n | -b] [config]
```

> 运行 `python build_sidebar.py`（不带参数）或 `-h` / `--help` 即可看到完整的中文帮助。

| 参数 | 说明 |
|------|------|
| `config` | 配置文件路径（位置参数，默认 `./config.json`） |
| `-n`, `--dry-run` | 预览模式，不写文件 |
| `-b`, `--build` | 生成模式，写文件 |
| `--home HOME` | 直接指定文档根目录，无需配置文件（优先级高于 `config`） |
| `--no-readme` | 不生成 `README.md`（覆盖配置中的 `DisableGenerateReadmeFile`） |
| `--no-rich` | 关闭 rich 美化，使用纯文本输出 |
| `-v`, `--verbose` | 每访问一个目录打印一条日志 |
| `-h`, `--help` | 显示帮助信息 |

---

## 使用示例

```bash
# 显示帮助信息
python build_sidebar.py

# 用 ./config.json 预览
python build_sidebar.py --dry-run

# 用 ./config.json 生成
python build_sidebar.py --build

# 指定自定义配置文件 + 预览
python build_sidebar.py my_config.json -n

# 不用配置文件，直接指定文档根目录并生成
python build_sidebar.py --home ./docs -b

# 生成但不写 README.md
python build_sidebar.py --home ./docs -b --no-readme

# 纯文本输出（不使用 rich）
python build_sidebar.py -b --no-rich

# 生成并打印每个目录的处理日志
python build_sidebar.py -b -v
```

Windows 下同理，例如：`python build_sidebar.py --build`。

---

## 输出预览

预览模式（`-n`）下，rich 会渲染出运行信息面板、目录树、文件列表和根侧边栏内容，
类似：

```
╭────────────── Docsify Build Sidebar ──────────────╮
│             HomePath  ./docs                       │
│                 Mode  DRY-RUN (preview, no files…) │
│            README.md  generate                     │
│           IgnoreFile  -                             │
│            IgnoreDir  .git                          │
│ IgnoreDirNameContain  .assets                       │
╰────────────────────────────────────────────────────╯
──────────────── Sidebar structure ────────────────
docs
├── api
│   └── ref
└── guide
    ├── advanced
    │   └── deep
    └── start
```

未安装 rich 或加上 `--no-rich` 时，以上内容会以等价的纯文本形式输出。

---

## config.json

支持带 `//` 和 `/* */` 注释的 JSON（也兼容 UTF-8 BOM）。

| 字段 | 说明 |
|------|------|
| `HomePath` | Docsify 项目根目录（支持 `D:/x`、`D:\\x`、`/home/x`、`./docs`） |
| `DisableGenerateReadmeFile` | `true` 时不生成 `README.md`（等价于命令行 `--no-readme`） |
| `IgnoreFile` | 忽略的文件名（全名相等）。`_sidebar.md`、`README.md` 已默认忽略 |
| `IgnoreDir` | 忽略的目录（全名相等），如 `.git` |
| `IgnoreDirNameContain` | 忽略的目录（名称包含关键字），如 `.assets` |

示例：

```jsonc
{
    "HomePath": "E:\\Notes",
    "DisableGenerateReadmeFile": false,
    "IgnoreFile": ["_coverpage.md", "_navbar.md"],
    "IgnoreDir": [".git", "_media", "_themes"],
    "IgnoreDirNameContain": [".assets"]
}
```

> 用 `--home` 指定目录时无需配置文件；此时忽略规则为空（只默认忽略
> `_sidebar.md` 与 `README.md`）。

---

## 行为说明（与原版一致）

- 同一层级里 **先列目录、再列文件**（各自按名称排序）。
- 链接中的空格转义为 `%20`。
- 非 `.md` 文件会被跳过并在结束时列为 "Excluded files"。
- 子目录侧边栏中的路径相对于 **项目根目录**（与原版相同）。
- 子目录侧边栏顶部带「返回首页」（直接子目录）或「返回上一级 \[父目录名\]」链接。
