# -*- coding: utf-8 -*-
import os
import json
import yaml
import re
from openai import OpenAI
from dotenv import load_dotenv
from docx import Document
from utils.logger import setup_logger

load_dotenv()
logger = setup_logger("SetupAgent")


class TemplateAnalyzerAgent:
    def __init__(self):
        self.base_url = os.getenv('LLM_Prom_BASE_URL')
        self.api_key = os.getenv('LLM_Prom_KEY') or os.getenv('OPENAI_API_KEY')
        self.model = os.getenv('LLM_Prom_MODEL', 'gpt-4o')
        self.subject = '科目'
        self.count = ''

        if not self.api_key:
            logger.error("❌ 缺少 API_KEY，无法启动分析 Agent。")
            self.client = None
        else:
            self.client = OpenAI(base_url=self.base_url, api_key=self.api_key)

    def _analyze_template_structure(self, template_path):
        """读取 Word 模板，提取结构并初步清洗序号"""
        logger.info(f"📄 正在解析模板结构: {template_path}")
        try:
            doc = Document(template_path)
        except Exception as e:
            logger.error(f"❌ 无法打开Word模板文件: {str(e)}")
            import sys
            sys.exit(1)

        structure = []
        for i, para in enumerate(doc.paragraphs):
            text = para.text.strip()
            if not text:
                continue

            style_name = para.style.name if hasattr(para.style, 'name') else 'Unknown'
            is_likely_heading = 'Heading' in style_name or '标题' in style_name or (
                    len(text) < 25 and not text.endswith(('。', '.', '！', '!', '？', '?', '：', ':')))

            structure.append({
                "paragraph_index": i,
                "style": style_name,
                "text": text,
                "is_likely_heading": is_likely_heading
            })

        if not structure:
            logger.error("❌ 模板提取失败：纯文字+标题为空！")
            import sys
            sys.exit(1)

        logger.info(f"✅ 提取到 {len(structure)} 个有效段落结构")
        return structure

    def _extract_clean_json(self, raw_text: str) -> dict:
        """生产级 JSON 解析器"""
        logger.info("🔧 开始解析 LLM 返回的 JSON...")
        clean_text = re.sub(r'^```json\s*', '', raw_text, flags=re.IGNORECASE | re.MULTILINE)
        clean_text = re.sub(r'^```\s*', '', clean_text, flags=re.IGNORECASE | re.MULTILINE)
        clean_text = clean_text.strip()

        try:
            return json.loads(clean_text)
        except json.JSONDecodeError as e:
            logger.warning(f"⚠️ 直接解析失败，启用降级容灾策略: {str(e)}")

        start_idx = clean_text.find('{')
        if start_idx == -1:
            raise ValueError("未在返回结果中找到 JSON 对象的起始符号 '{'")

        potential_json = clean_text[start_idx:]
        for end_idx in range(len(potential_json), 0, -1):
            if potential_json[end_idx - 1] == '}':
                candidate = potential_json[:end_idx]
                try:
                    result = json.loads(candidate)
                    logger.info("✅ 降级策略解析成功！")
                    return result
                except json.JSONDecodeError:
                    continue

        raise ValueError("JSON 结构严重损坏，清洗失败")

    # 【优化：增加了 config_path 与 prompt_dir 参数】
    def analyze_template(self, template_path, experiment_topic, experiment_subject, experiment_count, experiment_name,
                         config_path=None, prompt_dir=None):
        """生成高质量 Prompt 的核心业务逻辑"""
        logger.info(f"🔍 启动模板智能分析，主题:{experiment_subject} - {experiment_name}")
        structure_info = self._analyze_template_structure(template_path)
        self.subject = experiment_subject
        self.count = experiment_count

        system_prompt = """
        你是一名资深的“高校实验教学大纲设计专家”。你的任务是根据提供的【Word模板结构】，为一个自动化实验报告生成系统提取核心字段，并为每个字段编写**撰写指导要求**。

        必须严格以 JSON 格式输出，数据结构如下：
        {
          "experiment_context": {
            "experiment_name": "推导的标准实验名称"
          },
          "material_recommendations": "列出指导老师必须准备的具体资料",
          "fields": [
            {
              "name": "从【【】】中提取的核心标题(去除序号)",
              "type": "ai_generated",
              "prompt_filename": "英文文件名",
              "content_instruction": "具体的业务撰写指导",
              "temperature": 0.5,
              "target_length": "如 300-500字",
              "features": {"list": "enable", "code": "disable", "image": "disable"}
            }
          ]
        }

         【核心处理规则 - 必须严格遵守】
        1. **强制数量匹配**：扫描【Word模板结构信息】，统计所有 `【【】】` 符号的数量。输出的 `fields` 数组长度必须与 `【【】】` 的数量完全一致，严禁多生成或少生成。
        2. **第一页跳过规则**：**绝对忽略文档第一页（封面/基本信息页）出现的所有 `【【】】` 标记**。通常这些位置涉及学号、姓名、学科、年月日节、年级、班级等固定信息，不需要 AI 生成提示词。只从第二页及以后的正文中提取字段。
        3. **字段名提取**：准确提取 `【【XXXX】】` 中的 `XXXX` 部分。同时，必须自动清洗掉其中的序号前缀（如“一、”、“1.”、“1)”等），只保留纯文本标题。

         【关于 content_instruction 的编写指南】
        对于 `ai_generated` 的字段，结合当前的【学科】和【实验名称】和【实验内容描述】，为该段落生成一段**详尽、具体、具有指导性**的 Prompt：
        
         【关于 features 的判断逻辑】
        - "list": 需要分条目、分步骤说明时设为 "enable"，大段论述设为 "disable"。
        - "code": 涉及核心代码实现、终端回显、脚本编写时设为 "enable"。
        - "image": 需要提供截图证明（如拓扑图、波形图、抓包界面、架构图、UI界面）时设为 "enable"。
        """

        user_prompt = f"""
        【学科】：{experiment_subject} 
        【实验名称】：{experiment_name}
        【实验内容描述】: {experiment_topic}

        【Word模板结构信息(JSON)】: 
        {json.dumps(structure_info, ensure_ascii=False)}

        请严格按照上述规则，特别是“跳过第一页”和“强制数量匹配”的要求，返回 JSON 结构。
        """

        logger.info("🧠 正在呼叫大模型，进行深度架构分析与内容指导规划...")

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.2
            )

            result_json_str = response.choices[0].message.content
            analysis_result = self._extract_clean_json(result_json_str)

            # 传递参数至文件构建方法中
            self._build_project_files(analysis_result, config_path, prompt_dir)

        except Exception as e:
            logger.error(f"❌ 分析并生成系统配置失败: {str(e)}")
            import sys
            sys.exit(1)

    # 【核心逻辑：实现增量合并配置】
    def _build_project_files(self, analysis_result, config_path=None, prompt_dir=None):
        """物化配置和提示词到文件系统"""
        # 兼容处理
        if not config_path:
            config_path = "config.yaml"
        if not prompt_dir:
            prompt_dir = "prompts"

        os.makedirs(prompt_dir, exist_ok=True)
        os.makedirs("data/materials", exist_ok=True)

        # 1. 尝试读取已有的配置文件
        existing_config = {}
        if os.path.exists(config_path):
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    existing_config = yaml.safe_load(f) or {}
                logger.info(f"📂 成功读取到已有科目配置: {config_path}")
            except Exception as e:
                logger.warning(f"⚠️ 读取已有配置文件失败，将使用新配置: {e}")

        # 2. 如果没有基础元配置则初始化，确保项目配置、llm 配置不丢失
        if "project" not in existing_config:
            existing_config["project"] = {"name": "实验报告Agent", "version": "1.0.0", "max_workers": 10}
        if "llm" not in existing_config:
            existing_config["llm"] = {"student_perturbation": 0.15}

        # 3. 更新实验上下文环境
        if "experiment_context" not in existing_config:
            existing_config["experiment_context"] = {}

        existing_config["experiment_context"]["subject"] = self.subject
        existing_config["experiment_context"]["count"] = self.count
        existing_config["experiment_context"]["experiment_name"] = analysis_result.get("experiment_context", {}).get(
            "experiment_name", "未知实验")
        if "materials_path" not in existing_config["experiment_context"]:
            existing_config["experiment_context"]["materials_path"] = "data/materials"

        # 4. 提取现有所有的 plain_text 字段，防止删除用户的手动改动
        existing_fields = existing_config.get("fields", [])
        plain_text_fields = [f for f in existing_fields if f.get("type") == "plain_text"]

        # 如果现有配置为空，提供一份基础 plain_text 字段作为缺省值
        if not plain_text_fields:
            plain_text_fields = [
                {"name": "组数", "type": "plain_text"}, {"name": "姓名", "type": "plain_text"},
                {"name": "姓名2", "type": "plain_text"},
                {"name": "学号", "type": "plain_text"}, {"name": "学号2", "type": "plain_text"},
                {"name": "班级", "type": "plain_text"},
                {"name": "年", "type": "plain_text"}, {"name": "月", "type": "plain_text"},
                {"name": "日", "type": "plain_text"}, {"name": "节", "type": "plain_text"},
                {"name": "实验名称", "type": "plain_text"}
            ]

        # 5. 构建全新的字段列表（以原有的 plain_text 为基准）
        merged_fields = list(plain_text_fields)

        base_student_prompt_template = """
        【角色设定】
        你现在是一名正在撰写《{experiment_name}》实验报告的中国普通全日制本科生。
        你需要完成报告中【{field_name}】这一部分的撰写。

        【输出排版与格式：最高级绝对红线（违反将导致编译崩溃）】
        1. 【绝对纯文本要求】：输出的内容必须是纯文本格式（Plain Text）。严禁生成任何 Markdown 格式标记。
           - 严禁使用星号（*）与双星号（**）：绝对不可在任何字词、标题、数字前后添加星号！
           - 严禁使用井号（#）：严禁用于标题。
           - 严禁使用反引号（`）：严禁包裹代码或短语。
        2. 【合法排版替代方案】：
           - 如需进行重点强调或区分：请直接使用中文双引号“ ”、中文括号（ ）或书名号《 》，严禁使用星号。
           - 如需分条目/列点叙述：请直接使用换行并配合中文数字（一、二、三）或标准阿拉伯数字（1. 2. 3.）。行首绝对不要有任何 Markdown 的无序列表符号（如 - 或 + 或 * ）。
           - 段落与段落之间直接使用普通回车换行分隔。
        3. 【语气与口吻】：必须使用第一人称口吻（例如：“在本次实验中，我首先...”、“我观察到...”），语气要像真实的本科生手写报告，避免过度的“AI腔调”（如过度铺垫“总而言之”、“如前所述”、“综上所述”等套话）。
        4. 【字数范围控制】：字数必须严格控制在【{target_length}】范围内。
        5. 【基础身份信息】：如果实验报告中需要用到，学号的信息为：{学号}，姓名信息为：{姓名}，班级信息为：{班级}，实验日期：{年}年{月}月{日}日。
        6. 【参考资料依赖】：请深度结合并参考提供的实验资料：{materials}。
        7. 【写作风格对齐】：必须严格遵循此写作风格指南：{style_profile}。

        【本章节特定要求】
        {content_instruction}

        【终极自我检查机制（最后一步执行）】
        在输出你生成的最终文本之前，请启动自我检测：检查你的输出内容中是否包含“*”字符或“#”字符。如果存在，请立即将其删除或替换为普通中文字符，确保输出结果是纯净的、无 Markdown 语法的纯文本段落。
    """

        def clean_field_name(name):
            return re.sub(r'^([\d\.\s一二三四五六七八九十、\(\)（）第部分]+)\s*', '', name).strip()

        # 6. 生成并合并大模型分析的 ai_generated 字段
        for field in analysis_result.get("fields", []):
            field_name = clean_field_name(field.get("name", "未命名段落"))
            field_type = field.get("type", "ai_generated")

            if field_type == "ai_generated":
                filename_base = field.get("prompt_filename", f"prompt_{field_name}")
                filename_safe = re.sub(r'[\/:*?"<>|]', '', filename_base).replace(".txt", "")
                prompt_path = os.path.join(prompt_dir, f"{filename_safe}.txt")

                target_length = field.get("target_length", "300字")
                content_instruction = field.get("content_instruction", "请根据实验内容完成本段落的撰写。")

                final_prompt_content = base_student_prompt_template.format(
                    学号="{学号}",
                    姓名="{姓名}",
                    班级="{班级}",
                    年="{年}",
                    月="{月}",
                    日="{日}",
                    experiment_name="{实验名称}",
                    field_name=field_name,
                    target_length=target_length,
                    materials="{materials}",
                    style_profile="{style_profile}",
                    content_instruction=content_instruction
                ).strip()

                with open(prompt_path, "w", encoding="utf-8") as f:
                    f.write(final_prompt_content)

                logger.info(f"📄 已生成专属提示词: {prompt_path}")

                # 计算提示词文件相对于项目根目录的相对路径
                try:
                    from ui.config_manager import PROJECT_ROOT
                    rel_prompt_file = os.path.relpath(prompt_path, PROJECT_ROOT).replace("\\", "/")
                except Exception:
                    rel_prompt_file = os.path.join("prompts", f"{filename_safe}.txt").replace("\\", "/")

                config_field = {
                    "name": field_name,
                    "type": field_type,
                    "prompt_file": rel_prompt_file,
                    "temperature": field.get("temperature", 0.7),
                    "target_length": target_length,
                    "features": field.get("features", {"list": "disable", "code": "disable", "image": "disable"})
                }

                # 若原有配置中已存在同名 ai_generated 字段，则进行覆盖，否则进行追加
                existing_idx = -1
                for idx, f in enumerate(merged_fields):
                    if f["name"] == field_name:
                        existing_idx = idx
                        break
                if existing_idx != -1:
                    merged_fields[existing_idx] = config_field
                else:
                    merged_fields.append(config_field)

        existing_config["fields"] = merged_fields

        # 7. 保存更新至科目对应的 YAML 配置文件
        with open(config_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(existing_config, f, allow_unicode=True, sort_keys=False, default_flow_style=False)

        logger.info(f"⚙️ 成功无损合并并更新科目专用配置: {config_path}")
        print("\n" + "=" * 40)
        print("💡 【实验资料准备清单】")
        print("请在开始生成报告前，准备以下资料至 data/materials/：")
        print(f"-> {analysis_result.get('material_recommendations', '无需特殊资料。')}")
        print("=" * 40 + "\n")
