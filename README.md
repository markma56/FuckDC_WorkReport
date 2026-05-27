

```markdown
<p align="center">
  <img src="https://img.shields.io/badge/Status-Production%20Ready-00d4aa?style=flat-square" alt="Status"/>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/PySide6-6.8-41CD52?style=flat-square&logo=qt&logoColor=white" alt="PySide6"/>
  <img src="https://img.shields.io/badge/LLM-Agent%20Orchestration-ff6f00?style=flat-square" alt="LLM"/>
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" alt="License"/>
</p>

<h1 align="center">🤖 实验报告智能生成系统</h1>
<h3 align="center">Experiment Report Intelligent Generation System — Powered by LLM Agent</h3>

<p align="center">
  <strong>滇池学院 · 计算机科学与技术系</strong>
</p>

---

## 📋 目录

- [系统架构](#-系统架构)
- [核心技术栈](#-核心技术栈)
- [功能特性](#-功能特性)
- [快速开始](#-快速开始)
- [配置指南](#-配置指南)
- [使用流程](#-使用流程)
- [模块说明](#-模块说明)
- [开发指南](#-开发指南)
- [常见问题](#-常见问题)

---

## 🏗️ 系统架构

```
                        ┌─────────────────────────────────────┐
                        │         PySide6 桌面应用层           │
                        │  (实验配置 · 学生管理 · 配置管理 ·   │
                        │   思考题编辑 · 后台设置 · 报告生成 ·  │
                        │   输出管理)                          │
                        └──────────────────┬──────────────────┘
                                           │
              ┌────────────────────────────┼────────────────────────────┐
              │                            │                            │
              ▼                            ▼                            ▼
     ┌─────────────────┐       ┌─────────────────────┐      ┌──────────────────┐
     │ TemplateAnalyzer │       │  ExperimentAgent    │      │    DocxSkill     │
     │   (setup_agent)  │──────▶│   (agent.py)        │─────▶│  (docx_script)   │
     │  模板结构分析     │       │  AI 内容生成引擎     │      │  Word 模板引擎    │
     │  YAML配置生成     │       │  多模型支持          │      │  占位符替换       │
     │  提示词文件生成   │       │  并发生成            │      │  格式控制         │
     └─────────────────┘       └─────────────────────┘      └──────────────────┘
                                           │
                                           ▼
                                ┌─────────────────────┐
                                │   LLM API 网关      │
                                │  (OpenAI / DeepSeek │
                                │   / 通义 / 兼容API)  │
                                └─────────────────────┘
```

### 核心工作流

```
Word模板分析 → 字段提取 → 提示词生成 → YAML配置持久化
       │
       ▼
学生名单加载 → 实验资料解析 → 多线程并发生成
       │                       │
       ▼                       ▼
┌─────────────────────────────────────────────┐
│  对于每位学生 / 每组学生：                    │
│  1. DocxSkill 加载 Word 模板                │
│  2. 遍历 fields 配置列表                     │
│  3. plain_text 字段 → 直接替换               │
│  4. ai_generated 字段 → LLM 生成 → 替换      │
│  5. 保存为 {name}_{id}_{subject}实验报告.docx  │
└─────────────────────────────────────────────┘
```

---

## 🔬 核心技术栈

### 前端层

| 技术 | 说明 |
|------|------|
| **PySide6** | Qt6 官方 Python 绑定，Fusion 风格渲染 |
| **QStackedWidget** | 多页面导航架构，7 大功能模块 |
| **QPalette 主题系统** | 支持浅色/深色/跟随系统三模式 |
| **QThread + Signals** | 异步生成不阻塞 UI |

### AI 引擎层

| 技术 | 说明 |
|------|------|
| **ExperimentAgent** | 核心生成 Agent，温度自适应扰动算法 |
| **TemplateAnalyzerAgent** | 模板结构智能分析 + 自动配置生成 |
| **温度扰动算法** | 基于学号后 6 位固定 seed，保证同一学生多次生成结果一致但不同学生之间有区分度 |
| **指数退避重试** | 网络层 4 次重试 (1s, 2s, 4s, 8s) |
| **上下文累积机** | 后生成的字段可参考前序字段内容，保证报告连贯性 |

### 文档引擎层

| 技术 | 说明 |
|------|------|
| **python-docx** | Word 模板底层操作 |
| **DocxSkill** | 占位符替换引擎，支持 `【【field】】` 格式 |
| **MaterialParser** | 多格式资料解析 (PDF/DOCX/PPTX/TXT/MD) |

### 配置体系

| 技术 | 说明 |
|------|------|
| **YAML** | 分层配置 (project / llm / experiment_context / fields) |
| **JSON** | 学生名单数据结构化存储 |
| **TXT 预设缓存** | 输出文件名格式预设持久化 |
| **.env** | 敏感信息分离，多模型切换 |

---

## ✨ 功能特性

### 📐 模板智能分析
- 自动扫描 Word 模板中的 `【【field】】` 占位符结构
- 调用 LLM 智能推断各字段的撰写要求、长度、温度参数
- 一键生成完整的 YAML 配置文件 + 提示词文件体系
- 智能处理第一页封面信息跳过、序号清洗

### 👥 学生名单管理
- JSON 导入/导出
- 批量替换（支持多规则同时替换）
- 行级增删改操作
- 双人组队模式自动处理

### 🤖 AI 内容生成
- 多模型支持（OpenAI / DeepSeek / 通义 / 任意兼容 API）
- 基于学号的可复现温度扰动
- 字段级模型选择（不同字段可用不同模型）
- 并发多线程生成（可配置最大并发数）
- 实时日志流 + 进度显示
- 可随时中断生成任务

### 🎨 主题系统
- 浅色模式 / 深色模式 / 跟随系统
- 全局 QPalette 调色板 + 局部样式表
- 设置持久化（QSettings）

### 📁 输出管理
- 生成文件列表展示
- 一键打开文件/目录
- 文件删除管理

---

## 🚀 快速开始

### 环境要求

- **Python** ≥ 3.10
- **操作系统** Windows 10/11（推荐），macOS / Linux

### 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/MarkMa15/FuckDC_WorkReport.git
cd FuckDC_WorkReport

# 2. 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或
venv\Scripts\activate     # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入你的 API Key 和 Base URL
```

### 启动应用

```bash
python main_ui.py
```

---

## ⚙️ 配置指南

### `.env` 配置

```ini
# ========== 内容生成模型（必配） ==========
LLM_API_KEY=sk-your-api-key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat

# ========== 模板分析模型（可选，默认复用上方配置） ==========
LLM_Prom_KEY=sk-your-api-key
LLM_Prom_BASE_URL=https://api.deepseek.com
LLM_Prom_MODEL=deepseek-chat

# ========== 生成参数（可选） ==========
LLM_GLOBAL_TEMPERATURE=0.7
```

> **提示**：支持任何兼容 OpenAI SDK 的 API 服务（DeepSeek、通义千问、GLM、Ollama 本地模型等），只需修改 `BASE_URL` 和 `API_KEY`。

### 多科目配置

系统内置 4 个科目配置，可独立管理：

| 科目 | 配置文件 | 提示词目录 |
|------|---------|-----------|
| 嵌入式系统设计 | `config-embedded.yaml` | `prompts/embedded/` |
| 计算机网络 | `config-network.yaml` | `prompts/network/` |
| 数据结构 | `config-datastructure.yaml` | `prompts/datastructure/` |
| 人工智能 | `config-ai.yaml` | `prompts/ai/` |

---

## 📖 使用流程

### 完整工作流

```
1️⃣ 实验配置
   ├── 选择科目
   ├── 填写实验信息（名称、次数）
   ├── 选择 Word 模板
   ├── 选择/导入学生名单
   ├── 添加实验参考资料
   ├── 配置输出文件名格式
   └── [可选] 一键分析模板并生成配置

2️⃣ 学生名单管理
   ├── 导入/导出 JSON
   ├── 增删改查
   └── 批量替换

3️⃣ 配置管理
   ├── 查看各科目 YAML 配置
   ├── 在线编辑
   └── 备份

4️⃣ 思考题编辑
   ├── 选择科目
   ├── 查看/编辑提示词文件
   └── 实时保存

5️⃣ 后台设置
   ├── LLM API 配置
   └── 生成参数调节

6️⃣ 生成报告
   ├── 选择生成模式（单人/双人组队）
   ├── 点击「开始生成」
   ├── 实时日志监控
   └── 随时可中断

7️⃣ 输出管理
   ├── 查看已生成报告
   ├── 一键打开
   └── 文件管理
```

### 首次使用快速入门

```mermaid
graph LR
    A[配置 LLM API] --> B[选择 Word 模板]
    B --> C[分析模板]
    C --> D[导入学生名单]
    D --> E[添加参考资料]
    E --> F[生成报告]
```

---

## 📦 模块说明

```
FuckDC_WorkReport/
├── main_ui.py                          # 桌面应用入口
├── main.py                             # CLI 命令行入口
├── agent.py                            # ExperimentAgent - AI 内容生成引擎
├── setup_agent.py                      # TemplateAnalyzerAgent - 模板分析 Agent
├── docx_script.py                      # DocxSkill - Word 模板操作引擎
├── config.yaml                         # 计算机网络配置文件
├── config-embedded.yaml                # 嵌入式系统设计配置文件
├── config-network.yaml                 # 计算机网络配置文件
├── config-datastructure.yaml           # 数据结构配置文件
├── config-ai.yaml                      # 人工智能配置文件
├── .env                                # 环境变量（API Key 等敏感信息）
├── requirements.txt                    # 依赖清单
│
├── ui/
│   ├── __init__.py
│   ├── main_window.py                  # 主窗口框架 + 侧边栏导航
│   ├── theme.py                        # 主题管理器（浅色/深色/跟随系统）
│   ├── config_manager.py               # 配置管理器（YAML/JSON/.env）
│   ├── pages/
│   │   ├── experiment_config.py        # 实验配置页
│   │   ├── student_list.py             # 学生名单管理页
│   │   ├── config_management.py        # 配置管理页
│   │   ├── thinking_questions.py       # 思考题编辑页
│   │   ├── backend_settings.py         # 后台设置页
│   │   ├── generate_report.py          # 报告生成页
│   │   └── output_management.py        # 输出管理页
│   └── widgets/
│       ├── batch_replace_dialog.py     # 批量替换对话框
│       └── log_widget.py               # 日志显示组件
│
├── data/
│   ├── materials/                      # 实验资料（PDF/DOCX/PPTX/TXT）
│   ├── template/                       # Word 模板 + 文件名预设
│   └── prompts/                        # 提示词文件（按科目分目录）
│
├── output/final/                       # 生成的实验报告输出目录
│
└── utils/
    ├── logger.py                       # 日志工具
    └── material_parser.py              # 资料解析器（PDF/DOCX/PPTX）
```

---

## 🛠️ 开发指南

### 添加新科目

1. 在 `ui/config_manager.py` 的 `SUBJECT_CONFIGS` 和 `SUBJECT_PROMPT_DIRS` 中添加映射
2. 创建对应的提示词目录 `prompts/new-subject/`
3. 在 UI 的「实验配置」页选择新科目，使用「分析当前模板并生成配置」一键生成

### 扩展字段类型

系统支持两种字段类型：
- **`plain_text`**：直接从学生字典取值替换
- **`ai_generated`**：调用 LLM 生成内容

可在 `config.yaml` 的 `fields` 数组中添加新字段：

```yaml
fields:
  - name: 实验心得
    type: ai_generated
    prompt_file: prompts/reflection.txt
    temperature: 0.8
    target_length: 200-300字
    features:
      list: disable
      code: disable
      image: disable
```

---

## ❓ 常见问题

### Q: 生成内容质量不理想？
调整 `.env` 中的 `LLM_GLOBAL_TEMPERATURE`（默认 0.7），降低可使内容更保守稳定。也可在 YAML 配置中针对单个字段调整 `temperature`。

### Q: 如何切换不同的大模型？
系统支持为内容生成和模板分析分别配置不同的模型。在 `.env` 中配置 `LLM_BASE_URL` 和 `LLM_API_KEY` 即可切换任意兼容 OpenAI SDK 的服务。

### Q: 模板分析失败？
- 确保模板文件未被其他程序打开
- 确保模板中包含 `【【】】` 格式的占位符
- 检查 `.env` 中模板分析模型的 API 配置

### Q: 并发生成时内存占用高？
在 YAML 配置中降低 `project.max_workers` 的值（默认 10），建议根据 CPU 核心数调整。

---

## 📄 License

[MIT License](LICENSE)

---

<p align="center">
  <sub>Built with ❤️ for 滇池学院 计算机科学与技术系</sub>
</p>
```