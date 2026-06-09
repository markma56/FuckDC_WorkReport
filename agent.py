# -*- coding: utf-8 -*-
import os
import random
from openai import OpenAI
import time
from utils.logger import setup_logger
from dotenv import load_dotenv

load_dotenv()
logger = setup_logger("LLMAgent")


def clean_markdown_artifacts(text: str) -> str:
    """
    终极防御：使用 Python 正则表达式物理清除 LLM 偶尔遗漏的 Markdown 杂质
    """
    if not text:
        return ""

    # 1. 物理消除所有的星号（*）和反引号（`），但保留其中的文字
    text = text.replace("**", "").replace("*", "").replace("`", "")

    # 2. 消除行首的 Markdown 标题符（如 "### 实验步骤" -> "实验步骤"）
    text = re.sub(r'^(#+)\s*', '', text, flags=re.MULTILINE)

    # 3. 消除行首的 Markdown 无序列表符（如 "- 第一步" -> "第一步"）
    text = re.sub(r'^(\s*[-+*]\s+)', '', text, flags=re.MULTILINE)

    return text.strip()
class ExperimentAgent:
    def __init__(self, config, log_callback=None):
        self.config = config
        self.log_callback = log_callback
        self.base_url = os.getenv('LLM_BASE_URL')
        self.api_key = os.getenv('LLM_API_KEY') or os.getenv('OPENAI_API_KEY')  # 支持两种常见命名方式
        self.default_model = os.getenv('LLM_MODEL') or os.getenv('LLM_DEFAULT_MODEL', 'gpt-4o-mini')
        self.global_temp = float(os.getenv('LLM_GLOBAL_TEMPERATURE', 0.7))
        self.perturb_range = config['llm'].get('student_perturbation', 0.15)
        if not all([self.base_url, self.api_key, self.default_model]):
            self._log("❌ .env 配置文件中缺少 LLM 关键变量，请在「后台管理」中检查配置！", "error")
            self.client = None  # 防止后续调用崩溃
        else:
            self.client = OpenAI(
                base_url=self.base_url,
                api_key=self.api_key,
                timeout=1200.0,  # 如果后续需要，可以在这里统一加超时（计算机网络层面防卡死）
            )
            logger.info(
                f"✅ OpenAI 客户端初始化成功 → model={self.default_model} | base_url={self.base_url}"
            )

    def _log(self, msg, level="info"):
        """统一控制台与前端 UI 的高级日志分发器"""
        formatted_msg = f"[{level.upper()}] {msg}"
        # 写入物理系统日志文件
        if level == "error":
            logger.error(formatted_msg)
        elif level == "warning" or level == "retry":
            logger.warning(formatted_msg)
        else:
            logger.info(formatted_msg)

        # 安全推送到前端 UI 的 LogWidget
        if self.log_callback:
            self.log_callback(formatted_msg)

    def _build_system_override(self, features):
        """【规则约束器】生成最高优先级的强制指令"""
        if not features:
            return ""

        rules = "\n\n【系统级强制格式覆写指令】\n(注意：以下指令优先级高于上述任何要求，即使上述要求说不要用 Markdown，也必须遵从本指令！)\n"
        if features.get('list') == 'enable':
            rules += "- 本字段必须使用 Markdown 有序列表（1. ）来罗列要点。\n"
        if features.get('code') == 'enable':
            rules += "- 本字段必须使用 Markdown 代码块（```包裹）来展示代码或命令。\n"
        if features.get('image') == 'enable':
            rules += "- 若需说明现象，请在文中适当位置生成占位符：[【此处插入图片：简述图片内容】]\n"
        return rules

    def _safe_format(self, template_str, context):
        """
        这里我们使用明确的自定义语法如 {{变量名}}，或者直接安全替换。
        假设你的 txt 使用 {变量名}，我们通过替换而非 format 来实现。
        """
        result = template_str
        for key, value in context.items():
            result = result.replace(f"{{{key}}}", str(value))
        return result

    def _calculate_temperature(self, field_config, student_seed):
        """
        计算动态 Temperature（已实现你指定的 student_seed 复现逻辑）
        公式: Base_Temp + 随机扰动（基于学号后6位固定 seed）
        """
        # 1. 基础温度（字段级优先，全局次之）
        base_temp = field_config.get('temperature', self.global_temp)

        # 2. 【核心修复】使用你指定的简单 seed 方式，保证同一个学生多次运行结果一致
        if student_seed and student_seed != 'default':
            try:
                # 取学号后6位作为 seed（足够分散且简单）
                seed_value = int(str(student_seed)[-6:])
                random.seed(seed_value)
            except (ValueError, TypeError):
                # 兜底：如果学号不是纯数字，用 hash 保证不崩溃
                random.seed(hash(str(student_seed)) % (10 ** 9))
        else:
            # 默认情况不固定 seed（保持随机）
            pass

        # 3. 学生扰动（扰动范围由 config 控制）
        perturbation = random.uniform(-self.perturb_range, self.perturb_range)

        # 4. 边界处理（litellm 推荐 temperature 范围 0.1~1.5）
        final_temp = max(0.1, min(1.5, base_temp + perturbation))
        return round(final_temp, 2)

    def generate_field(self, student_info, field_config, materials_text):
        # ==========================================
        # 🟢 核心防御：提前初始化局部变量，防止 Scope 绑定崩溃
        # ==========================================
        final_prompt = ""
        model_name = field_config.get('model', self.default_model)

        # 1. 计算 Temperature
        student_id = student_info.get('学号', 'default')
        current_temp = self._calculate_temperature(field_config, student_id)
        self._log(
            f"[{student_info.get('姓名')}] 基于学号随机种子(ID:{student_id[-6:] if len(student_id) > 6 else student_id}) 锁定 Temperature: {current_temp}",
            "process")

        # 2. 读取提示词模板文件
        prompt_path = field_config.get('prompt_file')
        try:
            with open(prompt_path, 'r', encoding='utf-8') as f:
                prompt_template = f.read()
        except Exception as e:
            self._log(f"❌ 读取提示词模板失败 {prompt_path}: {str(e)}", "error")
            return f"[AI生成失败: 读取提示词模板失败]"

        style_profile = student_info.get('写作风格', '认真严谨的理工科学生，逻辑清晰。')

        # 3. 构造渲染上下文
        context = {
            '姓名': student_info.get('姓名', ''),
            '学号': student_info.get('学号', ''),
            '班级': student_info.get('班级', ''),
            '年': student_info.get('年', ''),
            '月': student_info.get('月', ''),
            '日': student_info.get('日', ''),
            '实验名称': self.config['experiment_context'].get('experiment_name', '未知实验'),
            'materials': materials_text,
            'style_profile': style_profile,
            'length': field_config.get('target_length', '300字'),
            'student_result_context': student_info.get('student_result_context', '无前置上下文'),
        }

        # 4. API 客户端未初始化防崩过滤
        if self.client is None:
            self._log("❌ OpenAI 客户端未初始化，跳过 API 呼叫。", "error")
            return f"[AI生成失败: 客户端未初始化]"

        # 5. 严格安全的 Prompt 组装（在任何 API 呼叫前，确保 final_prompt 已被安全关联值）
        try:
            temp_prompt = self._safe_format(prompt_template, context)
            features = field_config.get('features', {})
            final_prompt = temp_prompt + self._build_system_override(features)
        except Exception as e:
            self._log(f"❌ 格式化提示词模板失败: {str(e)}", "error")
            return f"[AI生成失败: 模板格式化错误]"

        self._log(
            f"[{student_info.get('姓名')}] 开始呼叫大模型 API ({model_name}) | 提示词字节数: {len(final_prompt)}字节",
            "api")

        # 6. 带指数避让重试的 API 呼叫核心
        max_retries = 4
        start_time = time.perf_counter()
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=model_name,
                    messages=[{"role": "user", "content": final_prompt}],
                    temperature=current_temp,
                    timeout=1200.0,
                )
                latency = time.perf_counter() - start_time
                raw_report_content = response.choices[0].message.content.strip()
                generated_text = clean_markdown_artifacts(raw_report_content)
                self._log(
                    f"🎉 [{student_info.get('姓名')}] API 响应成功! | 耗时: {latency:.2f}s | 生成字数: {len(generated_text)}字",
                    "success")
                return generated_text
            except Exception as e:
                if attempt < max_retries - 1:
                    sleep_time = 2 ** attempt
                    self._log(
                        f"⚠️ [{student_info.get('姓名')}] 网络/API异常, 将在 {sleep_time}s 后进行第 {attempt + 1}/{max_retries} 次避让重试. 异常原因: {str(e)}",
                        "retry")
                    time.sleep(sleep_time)
                else:
                    self._log(f"❌ [{student_info.get('姓名')}] API 经过 {max_retries} 次重试后彻底失败! 原因: {str(e)}",
                              "error")
                    return f"[AI生成失败: 网络/API错误]"
        return None
