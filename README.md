<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/PySide6-6.8-41CD52?style=flat-square&logo=qt&logoColor=white" alt="PySide6"/>
  <img src="https://img.shields.io/badge/LLM-Agent-ff6f00?style=flat-square" alt="LLM"/>
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" alt="License"/>
</p>

<h1 align="center">实验报告智能生成系统</h1>
<p align="center">Experiment Report Intelligent Generation System — Powered by LLM Agent</p>

---

## 简介

基于 LLM Agent 的实验报告智能生成桌面应用。自动解析 Word 模板，提取占位符字段，调用大语言模型为每位学生并发生成实验报告内容，支持多模型、多科目、多线程。

## 界面预览

<p align="center">
  <img src="C:\Users\Administrator\Desktop\fuckdc\assets\界面.png" width="800" alt="应用界面截图"/>
</p>
## 系统架构

```mermaid
flowchart LR
    subgraph UI["🖥️ 桌面应用层"]
        A1[实验配置]
        A2[学生管理]
        A3[配置管理]
        A4[思考题编辑]
        A5[报告生成]
        A6[输出管理]
        A1 --- A2
        A2 --- A3
        A3 --- A4
        A4 --- A5
        A5 --- A6
    end

    subgraph Engine["⚙️ 核心引擎层"]
        B1["TemplateAnalyzer<br/>模板分析 · 配置生成"]
        B2["ExperimentAgent<br/>AI 内容生成 · 并发 · 温度扰动"]
        B3["DocxSkill<br/>Word 模板引擎 · 占位符替换"]
        B1 --- B2
        B2 --- B3
    end

    subgraph LLM["🤖 LLM API"]
        C1["OpenAI / DeepSeek<br/>通义 / 兼容 API"]
    end

    UI --> B1
    B1 --> B2
    B2 --> B3
    B2 --> C1
```

### 核心工作流

```mermaid
graph LR
    A["📄 Word 模板"] --> B["TemplateAnalyzer<br/>字段提取"]
    B --> C["提示词 + YAML<br/>配置持久化"]
    C --> D["学生名单 + 实验资料"]
    D --> E["多线程并发生成"]
    E --> F["📎 最终报告"]

    style A fill:#e1f5fe
    style F fill:#c8e6c9
    style E fill:#fff3e0
```

## 功能特性

### 模板智能分析
- 自动扫描 Word 模板中的 `【【field】】` 占位符结构
- 调用 LLM 智能推断各字段的撰写要求、长度、温度参数
- 一键生成完整的 YAML 配置文件 + 提示词文件体系
- 智能跳过封面页占位符、自动清洗序号

### AI 内容生成
- 多模型支持（OpenAI / DeepSeek / 通义 / 任意兼容 API）
- **基于学号的可复现温度扰动** — 同一学生多次生成结果一致，不同学生之间有区分度
- 字段级模型选择（不同字段可用不同模型）
- 上下文累积机 — 后生成的字段可参考前序字段内容，保证报告连贯性
- 指数退避重试（最多 4 次，1s/2s/4s/8s 间隔）

### 多线程并发
- 可配置最大并发数（默认 10 线程）
- 实时日志流 + 进度显示
- 随时可中断生成任务

### 学生名单管理
- JSON 导入 / 导出
- 行级增删改查
- 批量替换（支持多规则同时替换）
- 双人组队模式自动处理

### 模板引擎
- OpenXML 级 Word 处理，直接操作 `document.xml` AST
- 解决 Run 碎片化问题，继承段落与文本样式
- 支持图片占位符替换（DrawingML 注入）
- 支持 Markdown 代码块 / 列表格式控制

### 资料解析
- 支持 PDF / DOCX / PPTX / TXT / MD / C / H / PY 等多格式
- 进程池加速解析，充分利用多核 CPU
- `.doc` 格式通过 LibreOffice 无头模式自动转换

### 桌面 UI
- PySide6 Fusion 风格，7 大功能页面
- 浅色模式 / 深色模式 / 跟随系统
- QSettings 持久化主题与配置

## 快速开始

### 环境要求

- **Python** >= 3.10
- **操作系统** Windows 10/11（推荐），macOS / Linux

### 安装

```bash
# 克隆仓库
git clone https://github.com/MarkMa15/FuckDC_WorkReport.git
cd FuckDC_WorkReport

# 创建虚拟环境（推荐）
python -m venv venv
venv\Scripts\activate     # Windows
# source venv/bin/activate  # Linux/macOS

# 安装依赖
pip install -r requirements.txt
```

### 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填入你的 API Key：

```ini
# ========== 内容生成模型（必配） ==========
LLM_API_KEY=sk-your-api-key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=your-AI-Model

# ========== 模板分析模型（可选，默认复用上方配置） ==========
LLM_Prom_KEY=sk-your-api-key
LLM_Prom_BASE_URL=https://api.deepseek.com
LLM_Prom_MODEL=your-AI-Model

# ========== 生成参数（可选） ==========
LLM_GLOBAL_TEMPERATURE=0.7
```

> **提示**：支持任何兼容 OpenAI SDK 的 API 服务（DeepSeek、通义千问、GLM、Ollama 本地模型等），只需修改 `BASE_URL` 、 `API_KEY`和`AI_MODEL`。

### 启动

```bash
python main_ui.py
```

## 配置指南

### YAML 配置结构

每个科目对应一份独立的 YAML 配置文件，结构如下：

```yaml
project:
  name: 实验报告Agent
  version: 1.0.0
  max_workers: 10          # 最大并发线程数
  student_list: 普通名单.json

llm:
  student_perturbation: 0.15  # 温度扰动范围

experiment_context:
  subject: 科目名称
  experiment_name: 实验名称
  count: 1
  materials_path: data/materials
  output_filename_format: '{姓名} {学号} {subject}实验报告'

fields:
  - name: 姓名
    type: plain_text

  - name: 实验目的
    type: ai_generated
    prompt_file: prompts/experiment_purpose.txt
    temperature: 0.7
    target_length: 300-500字
    features:
      list: disable
      code: disable
      image: disable
```

### 字段类型

| 类型 | 说明 |
|------|------|
| `plain_text` | 直接从学生字典取值替换，无需 AI 生成 |
| `ai_generated` | 调用 LLM 生成内容，支持温度、长度、格式控制 |

### 特性开关 (features)

| 键 | 值 | 说明 |
|----|-----|------|
| `list` | `enable` / `disable` | 是否使用有序列表罗列要点 |
| `code` | `enable` / `disable` | 是否使用 Markdown 代码块 |
| `image` | `enable` / `disable` | 是否生成图片占位符 |

### 文件名格式化

输出文件名支持以下占位符：

| 占位符 | 说明 |
|--------|------|
| `{姓名}` | 学生姓名 |
| `{学号}` | 学号 |
| `{subject}` | 科目名称 |
| `{count}` | 实验次数 |
| `{experiment_name}` | 实验名称 |
| `{班级}` | 班级 |
| `{组数}` | 组号 |

## 使用流程

```
配置 LLM API → 选择 Word 模板 → 分析模板生成配置 → 导入学生名单 → 添加参考资料 → 生成报告
```

### 详细步骤

1. **实验配置** — 选择科目、填写实验信息、选择 Word 模板和学生名单
2. **模板分析** — 一键分析模板占位符，自动生成 YAML 配置和提示词文件
3. **思考题编辑** — 查看 / 编辑各字段的提示词模板，实时保存
4. **生成报告** — 选择单人 / 双人模式，点击开始，实时查看日志
5. **输出管理** — 查看已生成报告，一键打开文件或目录

### 模板占位符格式

在 Word 模板中使用 `【【字段名】】` 格式标记需要替换的内容：

```
【【姓名】】    →  从学生名单取值直接替换
【【实验目的】】 →  调用 LLM 生成内容后替换
```

## 项目结构

```
FuckDC_WorkReport/
├── main_ui.py                # 桌面应用入口
├── main.py                   # 核心业务逻辑 + CLI 入口
├── agent.py                  # ExperimentAgent — AI 内容生成引擎
├── setup_agent.py            # TemplateAnalyzerAgent — 模板分析 Agent
├── docx_script.py            # DocxSkill — OpenXML 级 Word 模板引擎
├── config*.yaml              # 各科目配置文件
├── .env                      # 环境变量（API Key 等敏感信息）
├── requirements.txt          # 依赖清单
│
├── ui/
│   ├── main_window.py        #   主窗口 + 侧边栏导航
│   ├── theme.py              #   主题管理器（浅色/深色/跟随系统）
│   ├── config_manager.py     #   配置管理器（YAML/JSON/.env）
│   ├── pages/
│   │   ├── experiment_config.py    # 实验配置页
│   │   ├── student_list.py         # 学生名单管理页
│   │   ├── config_management.py    # 配置管理页
│   │   ├── thinking_questions.py   # 思考题编辑页
│   │   ├── backend_settings.py     # 后台设置页
│   │   ├── generate_report.py      # 报告生成页
│   │   └── output_management.py    # 输出管理页
│   └── widgets/
│       ├── batch_replace_dialog.py # 批量替换对话框
│       └── log_widget.py           # 日志显示组件
│
├── data/
│   ├── materials/            # 实验参考资料（PDF/DOCX/PPTX/TXT）
│   ├── template/             # Word 模板
│   └── prompts/              # 提示词文件（按科目分目录）
│
├── output/final/             # 生成的实验报告输出目录
│
└── utils/
    ├── logger.py             # 日志工具
    └── material_parser.py    # 多格式资料解析器
```

## 技术亮点

### 温度扰动算法

基于学号后 6 位生成固定随机种子，保证同一学生多次生成结果一致，不同学生之间有自然区分度：

```python
seed_value = int(student_id[-6:])    # 取学号后6位
random.seed(seed_value)              # 固定种子
perturbation = random.uniform(-0.15, 0.15)
final_temp = max(0.1, min(1.5, base_temp + perturbation))
```

### 上下文累积机

后生成的字段可参考前序字段内容，保证报告各章节之间的连贯性和逻辑一致性：

```python
accumulated_context = ""
for field in config['fields']:
    student['student_result_context'] = accumulated_context
    generated_text = agent.generate_field(...)
    accumulated_context += f"【{field['name']}】\n{generated_text}\n\n"
```

### OpenXML 模板引擎

将 `.docx` 视为 ZIP 包，直接解析 `document.xml` 进行 AST 操作，解决 Run 碎片化问题，精确继承段落样式。

## 添加新科目

1. 在 `ui/config_manager.py` 的 `SUBJECT_CONFIGS` 和 `SUBJECT_PROMPT_DIRS` 中添加映射
2. 创建提示词目录 `prompts/new-subject/`
3. 在 UI「实验配置」页选择新科目，使用「分析当前模板并生成配置」一键生成

## 常见问题

| 问题 | 解决方案 |
|------|----------|
| 生成内容质量不理想 | 调整 `.env` 中 `LLM_GLOBAL_TEMPERATURE`（默认 0.7），或在 YAML 中针对单个字段调整 `temperature` |
| 如何切换大模型 | 修改 `.env` 中 `LLM_BASE_URL` 和 `LLM_API_KEY`，支持任何 OpenAI SDK 兼容服务 |
| 模板分析失败 | 确保模板文件未被其他程序打开，模板中包含 `【【】】` 格式占位符，检查 API 配置 |
| 并发生成内存占用高 | 降低 YAML 中 `project.max_workers` 的值（默认 10），建议根据 CPU 核心数调整 |
| 生成的报告格式混乱 | 在 YAML 配置的 `features` 中关闭不需要的格式（list/code/image） |
| 学生名单导入失败 | 确保 JSON 文件格式正确，包含 `姓名`、`学号` 等必要字段 |

## License

[MIT License](LICENSE)

---

<p align="center"><sub>Built with ❤️</sub></p>
