# -*- coding: utf-8 -*-
import os
import json
import threading
import concurrent.futures
from PySide6.QtCore import Signal, QObject, Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QGroupBox,
    QFileDialog, QMessageBox, QScrollArea, QCheckBox, QLabel,
    QProgressBar
)
from PySide6.QtWidgets import QFrame

from ui.config_manager import ConfigManager
from ui.widgets.log_widget import LogWidget


class GenSignals(QObject):
    log = Signal(str)
    progress = Signal(int, int)
    finished = Signal()
    error = Signal(str)


class GenLogHandler:
    def __init__(self, signals: GenSignals, logger_name="GenUI"):
        self._signals = signals
        self.name = logger_name

    def info(self, msg):
        self._signals.log.emit(f"[INFO] {msg}")

    def warning(self, msg):
        self._signals.log.emit(f"[WARN] {msg}")

    def error(self, msg):
        self._signals.log.emit(f"[ERROR] {msg}")


def run_generation(config, template_path, students, materials_context, signals, stop_event):
    try:
        from agent import ExperimentAgent
        # 1. 将 UI 层的信号发射函数直接绑定给 Agent 的日志通道
        agent = ExperimentAgent(config, log_callback=signals.log.emit)

        output_dir = config.get('project', {}).get('output_dir', '')
        if not output_dir or not os.path.isabs(output_dir):
            from ui.config_manager import PROJECT_ROOT
            output_dir = os.path.join(PROJECT_ROOT, 'output', 'final')
        os.makedirs(output_dir, exist_ok=True)

        ctx = config.get('experiment_context', {})
        subject = ctx.get('subject', '实验')
        count = ctx.get('count', '')
        filename_format = ctx.get('output_filename_format', '{姓名} {学号} {subject}实验报告')

        total = len(students)
        done = 0
        max_workers = config.get('project', {}).get('max_workers', 4)

        signals.log.emit(f"[SYSTEM] ======================== 任务启动 ========================")
        signals.log.emit(f"[SYSTEM] 目标学科: {subject} | 批次数量: {total}人 | 最大并发线程数: {max_workers}")
        signals.log.emit(f"[SYSTEM] 正在读取资料库字节数: {len(materials_context) if materials_context else 0} 字节")
        signals.log.emit(f"[SYSTEM] ---------------------------------------------------------------")

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_map = {}
            for idx, student in enumerate(students):
                if stop_event and stop_event.is_set():
                    signals.log.emit("[SYSTEM] 🛑 收到用户强制中断信号，正在安全终止多线程守护...")
                    signals.finished.emit()
                    return

                # 构建动态输出文件名
                fmt = filename_format
                for k, v in student.items():
                    fmt = fmt.replace(f"{{{k}}}", str(v))
                fmt = fmt.replace("{subject}", subject)
                fmt = fmt.replace("{count}", count)
                fmt = fmt.replace("{count_number}", str(idx + 1))

                if not fmt.endswith('.docx'):
                    fmt += '.docx'

                output_path = os.path.join(output_dir, fmt)

                future = executor.submit(
                    _generate_single,
                    student, config, template_path, output_path,
                    materials_context, agent, signals, idx
                )
                future_map[future] = student.get('姓名', f'学生{idx + 1}')

            for future in concurrent.futures.as_completed(future_map):
                name = future_map[future]
                try:
                    future.result()
                    done += 1
                    signals.progress.emit(done, total)
                    signals.log.emit(f"[PROGRESS] 🟢 [{done}/{total}] 学生【{name}】实验报告生成并压制成功。")
                except Exception as e:
                    done += 1
                    signals.progress.emit(done, total)
                    signals.log.emit(f"[PROGRESS] 🔴 [{done}/{total}] 学生【{name}】在生成中发生致命崩溃: {str(e)}")

        signals.log.emit(f"[SYSTEM] ==================== 批量任务圆满结束 ====================")
        signals.finished.emit()
    except Exception as e:
        signals.error.emit(str(e))
        signals.finished.emit()


def _generate_single(student, config, template_path, output_path, materials_context, agent, signals, idx):
    from docx_script import DocxSkill
    import time

    student_name = student.get('姓名', '未知')
    signals.log.emit(f"[THREAD] 线程线程池已分配给 -> 学生: {student_name} (学号: {student.get('学号', '无')})")

    # 1. AST 结构解析初始化日志
    ast_start = time.perf_counter()
    docx_skill = DocxSkill(template_path)
    signals.log.emit(
        f"[WORD-AST] 成功解压 Word OpenXML ZIP。成功构建 AST DOM 树。耗时: {(time.perf_counter() - ast_start) * 1000:.1f}ms")

    accumulated_context = ""

    # 2. 字段填充细节循环
    for field in config.get('fields', []):
        field_name = field['name']
        field_type = field['type']

        if field_type == "ai_generated":
            student['student_result_context'] = accumulated_context

            # 调用 Agent（内部会产生详细的 API、Temp 决策和 Retry 日志并直接回传至 UI）
            generated_text = agent.generate_field(
                student_info=student,
                field_config=field,
                materials_text=materials_context
            )
            features = field.get('features', {})
            accumulated_context += f"【{field_name}】\n{generated_text}\n\n"

            # AST 样式渲染日志
            docx_skill.replace_text_field(field_name, generated_text, features)
            signals.log.emit(
                f"[WORD-AST] [{student_name}] 成功将 AI 文本注入 XML 节点 <{field_name}> (已应用样式 features: {features})")

        elif field_type == "plain_text":
            plain_value = str(student.get(field_name, ""))
            docx_skill.replace_text_field(field_name, plain_value)
            signals.log.emit(f"[STATIC-FILL] [{student_name}] 填充静态字段 -> 【{field_name}】: '{plain_value}'")

    # 3. 重新压缩 Word 并计算物理大小
    docx_skill.save(output_path)

    # 物理字节大小计算 (KB)
    try:
        file_size_kb = os.path.getsize(output_path) / 1024
        size_str = f"{file_size_kb:.1f} KB"
    except Exception:
        size_str = "未知大小"

    signals.log.emit(
        f"[DOCX-PACK] [{student_name}] OpenXML 结构压缩写回成功! 物理生成报告落盘: {os.path.basename(output_path)} ({size_str})")


class GenerateReportPage(QWidget):
    def __init__(self, config_mgr: ConfigManager):
        super().__init__()
        self._cfg = config_mgr
        self._gen_thread = None
        self._stop_event = threading.Event()
        self._signals = GenSignals()
        self._setup_ui()

    def _setup_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(12)

        # Config info
        info_group = QGroupBox("生成配置信息")
        info_layout = QVBoxLayout(info_group)

        self._info_label = QLabel("请先在「实验配置」页面完成配置")
        self._info_label.setWordWrap(True)
        info_layout.addWidget(self._info_label)

        layout.addWidget(info_group)
        # Control buttons
        ctrl_layout = QHBoxLayout()

        self._btn_start = QPushButton("开始生成")
        self._btn_start.setStyleSheet("""
            QPushButton {
                background-color: #0078d4; color: white;
                padding: 8px 24px; font-size: 14px; font-weight: bold;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #106ebe; }
        """)
        self._btn_start.clicked.connect(self._start_generation)

        self._btn_stop = QPushButton("停止生成")
        self._btn_stop.setEnabled(False)
        self._btn_stop.setStyleSheet("""
            QPushButton {
                background-color: #d32f2f; color: white;
                padding: 8px 24px; font-size: 14px; font-weight: bold;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #b71c1c; }
        """)
        self._btn_stop.clicked.connect(self._stop_generation)

        ctrl_layout.addWidget(self._btn_start)
        ctrl_layout.addWidget(self._btn_stop)
        ctrl_layout.addStretch()

        layout.addLayout(ctrl_layout)

        # Progress
        self._progress_bar = QProgressBar()
        self._progress_bar.setVisible(False)
        layout.addWidget(self._progress_bar)

        # Log
        log_group = QGroupBox("生成日志")
        log_layout = QVBoxLayout(log_group)

        self._log_widget = LogWidget()
        log_layout.addWidget(self._log_widget)

        layout.addWidget(log_group)

        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.addWidget(scroll)

        # Connect signals
        self._signals.log.connect(self._log_widget._signals.append.emit)
        self._signals.progress.connect(self._on_progress)
        self._signals.finished.connect(self._on_finished)
        self._signals.error.connect(self._on_error)

    def _start_generation(self):
        # Validate config
        template_path = self._cfg.get_template_path()
        if not template_path or not os.path.exists(template_path):
            QMessageBox.warning(self, "提示", "请先在「实验配置」页面选择有效的 Word 模板")
            return

        students = self._cfg.load_student_list()
        if not students:
            QMessageBox.warning(self, "提示", "学生名单为空，请先导入名单")
            return

        # Get materials context
        materials_context = ""
        mat_dir = self._cfg.get_materials_dir()
        if os.path.exists(mat_dir):
            from utils.material_parser import MaterialParser
            try:
                parser = MaterialParser(mat_dir)
                materials_context = parser.parse_all()
            except Exception as e:
                self._log_widget.error(f"资料解析失败: {e}")

        config_data = self._cfg.config
        config_data['project']['output_dir'] = self._cfg.get_output_dir()

        self._stop_event.clear()
        self._btn_start.setEnabled(False)
        self._btn_stop.setEnabled(True)
        self._progress_bar.setVisible(True)
        self._progress_bar.setMaximum(len(students))
        self._progress_bar.setValue(0)
        self._log_widget.clear()

        self._gen_thread = threading.Thread(
            target=run_generation,
            args=(config_data, template_path, students, materials_context,
                  self._signals, self._stop_event),
            daemon=True
        )
        self._gen_thread.start()

    def _stop_generation(self):
        self._stop_event.set()
        self._log_widget.warning("正在终止生成任务...")

    def _on_progress(self, done, total):
        self._progress_bar.setMaximum(total)
        self._progress_bar.setValue(done)

    def _on_finished(self):
        self._btn_start.setEnabled(True)
        self._btn_stop.setEnabled(False)
        self._gen_thread = None

    def _on_error(self, msg):
        QMessageBox.critical(self, "生成错误", msg)

    def refresh(self):
        template = self._cfg.get_template_path()
        students = self._cfg.load_student_list()
        ctx = self._cfg.experiment_context
        subject = ctx.get('subject', '')
        exp_name = ctx.get('experiment_name', '')
        count = ctx.get('count', '')

        info_parts = [f"科目: {subject}", f"实验: {exp_name}", f"次数: {count}"]
        if template:
            info_parts.append(f"模板: {os.path.basename(template)}")
        info_parts.append(f"学生数: {len(students)}")
        self._info_label.setText(" | ".join(info_parts))
