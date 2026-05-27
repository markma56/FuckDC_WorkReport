#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
实验报告生成系统 - 桌面可视化合一版
"""

import sys
import os
import yaml
import json
import re
import concurrent.futures
from dotenv import load_dotenv

# ---------------------------------------------------------
# 【路径安全阀】：动态获取并校验项目根目录，彻底解决工作目录偏移导致的路径混乱
# ---------------------------------------------------------
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# 强力容灾：如果检测到当前路径在 ui 目录下，则自动往上一级锁定为真正的项目根目录
if os.path.basename(PROJECT_ROOT) == "ui":
    PROJECT_ROOT = os.path.dirname(PROJECT_ROOT)

# 将项目根目录强制注入 sys.path，保证所有模块（ui, utils, agent 等）能被正确导入
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# 加载环境变量与日志器
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

# PySide6 界面相关导入
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from ui.main_window import MainWindow
from ui.theme import ThemeManager

# 业务逻辑相关导入
from utils.material_parser import MaterialParser
from utils.logger import setup_logger
from agent import ExperimentAgent
from docx_script import DocxSkill

logger = setup_logger("Orchestrator")


# ---------------------------------------------------------
# 后端业务逻辑函数
# ---------------------------------------------------------

def load_config(config_filename="config.yaml"):
    """使用绝对路径加载配置文件"""
    config_path = os.path.join(PROJECT_ROOT, config_filename)
    if not os.path.exists(config_path):
        # 降级容灾：如果专属配置不存在，尝试读取全局 config.yaml
        config_path = os.path.join(PROJECT_ROOT, "config.yaml")

    logger.info(f"⚙️ 正在加载配置文件: {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_student_list(json_path):
    """安全地加载学生名单，支持相对与绝对路径"""
    if not os.path.isabs(json_path):
        json_path = os.path.join(PROJECT_ROOT, json_path)

    if not os.path.exists(json_path):
        logger.error(f"❌ 学生名单文件不存在: {json_path}")
        return []
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def process_single_student(student, config, template_path, output_dir, materials_context, agent):
    """
    分离单个学生的处理逻辑，为了支持多线程并发
    """
    student_name = student.get("姓名", "未知")
    student_id = student.get("学号", "0000")
    logger.info(f"--- 开始处理学生: {student_name} ({student_id}) ---")

    docx_skill = DocxSkill(template_path)

    # 【优化 6：上下文状态累积机】让后生成的字段能参考前面生成的字段
    accumulated_context = ""

    for field in config['fields']:
        field_name = field['name']
        field_type = field['type']

        if field_type == "ai_generated":
            # 将累积的上下文写入 student 字典供 Agent 读取
            student['student_result_context'] = accumulated_context

            generated_text = agent.generate_field(
                student_info=student,
                field_config=field,
                materials_text=materials_context
            )
            features = field.get('features', {})
            accumulated_context += f"【{field_name}】\n{generated_text}\n\n"

            docx_skill.replace_text_field(field_name, generated_text, features)

        elif field_type == "plain_text":
            plain_value = str(student.get(field_name, ""))
            docx_skill.replace_text_field(field_name, plain_value)

    # 动态获取输出文件名格式
    exp_ctx = config.get('experiment_context', {})
    subject = exp_ctx.get('subject', '未知科目')
    count = exp_ctx.get('count', '')
    exp_name = exp_ctx.get('experiment_name', '')

    # 支持从配置动态渲染文件名，如果没有，则使用默认命名格式
    filename_format = exp_ctx.get('output_filename_format', '{姓名} {学号} {subject}实验报告')

    # 替换文件名占位符
    output_filename = filename_format.format(
        姓名=student_name,
        学号=student_id,
        subject=subject,
        count=count,
        experiment_name=exp_name,
        班级=student.get('班级', '班级'),
        组数=student.get('组数', '0')
    )
    if not output_filename.endswith(".docx"):
        output_filename += ".docx"

    output_path = os.path.join(output_dir, output_filename)

    docx_skill.save(output_path)
    logger.info(f"✅ 成功生成报告: {output_path}")


def main(temp_file, config_file="config.yaml"):
    """
    核心报告生成逻辑：支持动态传入模板文件和科目专属配置文件。
    由 UI 界面线程或后台 worker 导入并调用。
    """
    logger.info("=== 实验报告生成 Agent 启动 ===")

    # ---------------------------------------------------------
    # 【阶段一：前置数据与资料解析】（严格在主线程单线程执行）
    # ---------------------------------------------------------
    logger.info(">>> 阶段一：开始初始化与资料解析...")

    # 加载动态配置文件
    config = load_config(config_file)

    # 模板路径锁定为绝对路径
    if os.path.isabs(temp_file):
        template_path = temp_file
    else:
        template_path = os.path.join(PROJECT_ROOT, "data", "template", temp_file)

    # 【核心修复】：输出路径强行锁定在项目根目录下的 output/final，决不进入 ui/output/final
    output_dir = os.path.join(PROJECT_ROOT, "output", "final")
    os.makedirs(output_dir, exist_ok=True)

    # 1. 解析资料 (阻塞式)
    materials_path = config.get('experiment_context', {}).get('materials_path', 'data/materials')
    if not os.path.isabs(materials_path):
        materials_path = os.path.join(PROJECT_ROOT, materials_path)

    logger.info(f"正在解析实验资料，路径: {materials_path}")
    parser = MaterialParser(materials_path)
    materials_context = parser.parse_all()
    if not materials_context:
        logger.warning("警告：解析出的实验资料为空！请检查资料文件。")

    # 2. 获取学生名单
    student_list_setting = config.get('project', {}).get('student_list', '普通名单.json')
    students = load_student_list(student_list_setting)
    if not students:
        logger.warning("学生名单为空，没有需要生成的报告。")
        return

    logger.info(">>> 阶段一完成！资料解析完毕。")

    # ---------------------------------------------------------
    # 【阶段二：多线程并发生成报告】
    # ---------------------------------------------------------
    logger.info(">>> 阶段二：启动多线程生成实验报告...")

    agent = ExperimentAgent(config)

    max_workers = config.get('project', {}).get('max_workers', 4)
    logger.info(f"启用多线程并发，最大线程数: {max_workers}，待处理学生数: {len(students)}")

    # 使用线程池并发执行
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_student = {
            executor.submit(
                process_single_student,
                student, config, template_path, output_dir, materials_context, agent
            ): student.get("姓名", "未知")
            for student in students
        }

        for future in concurrent.futures.as_completed(future_to_student):
            student_name = future_to_student[future]
            try:
                future.result()
            except Exception as e:
                logger.error(f"❌ 处理学生 [{student_name}] 时发生致命异常: {str(e)}", exc_info=True)

    logger.info("=== 批量生成任务圆满结束 ===")


# ---------------------------------------------------------
# GUI 客户端启动函数
# ---------------------------------------------------------

def run_ui():
    """启动 UI 可视化桌面端"""
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("实验报告生成系统")
    app.setOrganizationName("ExperimentAgent")

    app.setStyle("Fusion")

    theme_mgr = ThemeManager()
    window = MainWindow(theme_mgr)
    theme_mgr.apply(app, window)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    # 直接运行该 main.py 文件，默认启动可视化桌面端
    run_ui()
