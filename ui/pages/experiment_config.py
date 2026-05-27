import os
import shutil
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QComboBox,
    QLineEdit, QPushButton, QGroupBox, QListWidget, QListWidgetItem,
    QFileDialog, QMessageBox, QScrollArea, QDialog, QTextEdit
)
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame

from ui.config_manager import ConfigManager, SUBJECT_PROMPT_DIRS, PROJECT_ROOT

OUTPUT_PRESETS_FILE = os.path.join(PROJECT_ROOT, 'data', 'template', 'output_filename_presets.txt')


class ThoughtQuestionsDialog(QDialog):
    """思考题输入对话框，跳过则使用空文本，继续则使用用户输入"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("实验描述（可附带思考题）")
        self.setModal(True)
        self.setMinimumWidth(520)
        self.setMinimumHeight(380)

        layout = QVBoxLayout(self)

        label = QLabel("请输入实验描述内容（可留空或点击跳过）：")
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText(
            "在此输入实验描述（可附带思考题）...\n例如：\n1. KNN算法中K值的选择对分类结果有什么影响？\n2. 欧氏距离和曼哈顿距离的适用场景有何区别？\n3. 训练集和测试集的划分比例对模型性能有何影响？")

        btn_layout = QHBoxLayout()
        self.skip_btn = QPushButton("跳过")
        self.skip_btn.clicked.connect(self._on_skip)
        self.continue_btn = QPushButton("继续")
        self.continue_btn.clicked.connect(self._on_continue)

        btn_layout.addStretch()
        btn_layout.addWidget(self.skip_btn)
        btn_layout.addWidget(self.continue_btn)

        layout.addWidget(label)
        layout.addWidget(self.text_edit)
        layout.addLayout(btn_layout)

        self.user_text = ""
        self.skipped = True

    def _on_skip(self):
        self.skipped = True
        self.user_text = ""
        self.accept()

    def _on_continue(self):
        self.skipped = False
        self.user_text = self.text_edit.toPlainText().strip()
        self.accept()


class ExperimentConfigPage(QWidget):
    def __init__(self, config_mgr: ConfigManager):
        super().__init__()
        self._cfg = config_mgr
        self._setup_ui()
        self._load_data()

    def _setup_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(12)

        # Subject switch
        subj_group = QGroupBox("科目切换")
        subj_layout = QHBoxLayout(subj_group)

        self._subject_combo = QComboBox()
        self._subject_combo.addItems(self._cfg.get_subjects())
        self._subject_combo.currentTextChanged.connect(self._on_subject_changed)

        subj_layout.addWidget(self._subject_combo)
        subj_layout.addStretch()
        layout.addWidget(subj_group)

        # Experiment info
        info_group = QGroupBox("实验信息")
        info_layout = QFormLayout(info_group)

        self._exp_name = QLineEdit()
        self._exp_name.setPlaceholderText("实验名称")
        info_layout.addRow("实验名称:", self._exp_name)

        self._exp_count = QLineEdit()
        self._exp_count.setPlaceholderText("例如: 第7次")
        info_layout.addRow("实验次数:", self._exp_count)

        # Output filename format
        self._output_filename_format = QLineEdit()
        self._output_filename_format.setPlaceholderText("{姓名} {学号} {subject}实验报告")
        info_layout.addRow("文件名格式:", self._output_filename_format)

        # Preset selector
        preset_layout = QHBoxLayout()
        self._preset_combo = QComboBox()
        self._preset_combo.setMinimumWidth(200)
        self._preset_combo.currentIndexChanged.connect(self._on_preset_selected)
        self._btn_save_preset = QPushButton("保存预设")
        self._btn_save_preset.setFixedHeight(24)
        self._btn_save_preset.setStyleSheet("font-size: 11px; padding: 0 8px;")
        self._btn_save_preset.clicked.connect(self._save_preset)
        preset_layout.addWidget(self._preset_combo)
        preset_layout.addWidget(self._btn_save_preset)
        preset_layout.addStretch()
        info_layout.addRow("预设:", preset_layout)

        self._var_layout = QHBoxLayout()
        var_label = QLabel("插入变量:")
        var_label.setStyleSheet("color: #888; font-size: 11px;")
        self._var_layout.addWidget(var_label)
        self._var_buttons = []
        for var_name in ["{subject}", "{count}"]:
            btn = QPushButton(var_name)
            btn.setFixedHeight(24)
            btn.setStyleSheet("font-size: 11px; padding: 0 8px;")
            btn.clicked.connect(lambda checked, v=var_name: self._insert_var(v))
            self._var_layout.addWidget(btn)
            self._var_buttons.append(btn)
        self._var_layout.addStretch()
        info_layout.addRow("", self._var_layout)

        layout.addWidget(info_group)

        # Template selection
        tpl_group = QGroupBox("Word 模板")
        tpl_layout = QHBoxLayout(tpl_group)

        self._template_path = QLineEdit()
        self._template_path.setReadOnly(True)
        self._template_path.setPlaceholderText("未选择模板")
        self._btn_browse_template = QPushButton("浏览...")
        self._btn_browse_template.clicked.connect(self._browse_template)

        tpl_layout.addWidget(self._template_path)
        tpl_layout.addWidget(self._btn_browse_template)
        layout.addWidget(tpl_group)

        # Template analysis tool
        analysis_group = QGroupBox("模板分析工具")
        analysis_layout = QVBoxLayout(analysis_group)

        self._btn_analyze = QPushButton("分析当前模板并生成配置")
        self._btn_analyze.clicked.connect(self._run_template_analysis)
        analysis_layout.addWidget(self._btn_analyze)

        analysis_desc = QLabel("使用 setup_agent 分析 Word 模板结构，自动生成实验字段配置和提示词文件")
        analysis_desc.setWordWrap(True)
        analysis_desc.setStyleSheet("color: #888; font-size: 11px;")
        analysis_layout.addWidget(analysis_desc)

        layout.addWidget(analysis_group)

        # Student list selection
        stu_group = QGroupBox("学生名单")
        stu_layout = QHBoxLayout(stu_group)

        self._student_list_path = QLineEdit()
        self._student_list_path.setReadOnly(True)
        self._student_list_path.setPlaceholderText("未选择学生名单文件")
        self._btn_browse_student_list = QPushButton("浏览...")
        self._btn_browse_student_list.clicked.connect(self._browse_student_list)

        stu_layout.addWidget(self._student_list_path)
        stu_layout.addWidget(self._btn_browse_student_list)
        layout.addWidget(stu_group)

        # Materials management
        mat_group = QGroupBox("实验资料管理")
        mat_layout = QVBoxLayout(mat_group)

        btn_row = QHBoxLayout()
        self._btn_add_material = QPushButton("添加资料")
        self._btn_add_material.clicked.connect(self._add_material)
        self._btn_delete_material = QPushButton("删除选中")
        self._btn_delete_material.clicked.connect(self._delete_material)
        self._btn_refresh_materials = QPushButton("刷新")
        self._btn_refresh_materials.clicked.connect(self._refresh_materials)

        btn_row.addWidget(self._btn_add_material)
        btn_row.addWidget(self._btn_delete_material)
        btn_row.addWidget(self._btn_refresh_materials)
        btn_row.addStretch()
        mat_layout.addLayout(btn_row)

        self._material_list = QListWidget()
        self._material_list.setAlternatingRowColors(True)
        mat_layout.addWidget(self._material_list)

        layout.addWidget(mat_group)

        # 底部操作按钮行（保存与清空重置）
        btn_row = QHBoxLayout()

        # 1. 保存配置按钮
        self._btn_save = QPushButton("💾 保存当前配置")
        self._btn_save.clicked.connect(self._save_config)
        self._btn_save.setStyleSheet("""
            QPushButton {
                background-color: #0078d4; color: white;
                padding: 8px 24px; font-size: 14px; font-weight: bold;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #106ebe; }
        """)
        btn_row.addWidget(self._btn_save)

        # 2. 警示红：清空科目配置按钮
        self._btn_clear_config = QPushButton("🗑️ 清空科目配置")
        self._btn_clear_config.clicked.connect(self._clear_subject_config)
        self._btn_clear_config.setStyleSheet("""
            QPushButton {
                background-color: #d32f2f; color: white;
                padding: 8px 24px; font-size: 14px; font-weight: bold;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #b71c1c; }
        """)
        btn_row.addWidget(self._btn_clear_config)
        btn_row.addStretch()  # 靠左对齐

        layout.addLayout(btn_row)
        layout.addStretch()

        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.addWidget(scroll)

    def _load_data(self):
        ctx = self._cfg.experiment_context
        self._exp_name.setText(ctx.get('experiment_name', ''))
        self._exp_count.setText(ctx.get('count', ''))
        self._output_filename_format.setText(ctx.get('output_filename_format', ''))

        # Load presets and restore combo selection
        self._load_presets()

        # Add plain_text field variable buttons dynamically
        self._rebuild_var_buttons()

        # Load template path
        tpl_path = self._cfg.get_template_path()
        if tpl_path:
            self._template_path.setText(tpl_path)

        # Load student list path
        stu_path = self._cfg.get_student_list_path()
        if stu_path and os.path.exists(stu_path):
            self._student_list_path.setText(stu_path)

        self._refresh_materials()

    def _clear_subject_config(self):
        """物理删除当前科目的 YAML 配置文件及 prompts 提示词模板"""
        subject = self._subject_combo.currentText()

        # 1. 强力安全二次确认，防止误触
        reply = QMessageBox.warning(
            self, "⚠️ 危险操作确认",
            f"您确定要彻底清空科目【{subject}】的配置吗？\n\n"
            "此操作将物理删除：\n"
            f"1. 该科目的 YAML 配置文件 (config-*.yaml)\n"
            f"2. 该科目对应的 prompts 文件夹内所有提示词文本\n\n"
            "⚠️ 注意：删除后无法恢复，配置将重置为最初默认值！",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            # 2. 物理删除配置文件
            config_path = self._cfg.get_config_path(subject)
            if os.path.exists(config_path):
                os.remove(config_path)
                QMessageBox.information(
                    self, "已成功删除配置文件",
                    f"【{subject}】已成功删除配置文件"
                )

            # 3. 物理删除并重建干净的提示词目录
            prompt_dir_rel = SUBJECT_PROMPT_DIRS.get(subject)
            if prompt_dir_rel:
                prompt_dir = os.path.join(self._cfg.PROJECT_ROOT, prompt_dir_rel)
                if os.path.exists(prompt_dir):
                    shutil.rmtree(prompt_dir)
                    # 重新创建一个干净的空目录，防止系统读取时因路径不存在崩溃
                    os.makedirs(prompt_dir, exist_ok=True)
                    QMessageBox.information(
                        self, "已成功删除提示词文件",
                        f"【{subject}】已成功删除提示词文件"
                    )

            # 4. 驱动 ConfigManager 重新加载该科目（由于文件没了，它会自动加载代码里写好的缺省 baseline）
            self._cfg.switch_subject(subject)

            # 5. 刷新当前页面的 UI 数据显示
            self._load_data()

            QMessageBox.information(
                self, "重置成功",
                f"科目【{subject}】的配置文件和提示词模板已被彻底清空并重置为初始状态！"
            )

        except Exception as e:
            QMessageBox.critical(
                self, "重置失败",
                f"在执行清空操作时发生异常错误，请检查文件是否被占用：\n{str(e)}"
            )

    def _load_presets(self):
        """Load filename format presets from text file into the combo box."""
        self._preset_combo.blockSignals(True)
        self._preset_combo.clear()
        self._preset_combo.addItem("— 选择预设 —", "")
        if os.path.exists(OUTPUT_PRESETS_FILE):
            with open(OUTPUT_PRESETS_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        self._preset_combo.addItem(line, line)
        self._preset_combo.blockSignals(False)

    def _save_preset(self):
        """Save the current format text as a new preset."""
        text = self._output_filename_format.text().strip()
        if not text:
            QMessageBox.warning(self, "提示", "请先输入文件名格式")
            return

        # Check if it already exists
        os.makedirs(os.path.dirname(OUTPUT_PRESETS_FILE), exist_ok=True)
        presets = []
        if os.path.exists(OUTPUT_PRESETS_FILE):
            with open(OUTPUT_PRESETS_FILE, 'r', encoding='utf-8') as f:
                presets = [l.strip() for l in f if l.strip() and not l.startswith('#')]

        if text in presets:
            QMessageBox.information(self, "提示", "该预设已存在")
            return

        with open(OUTPUT_PRESETS_FILE, 'a', encoding='utf-8') as f:
            f.write(text + '\n')

        # Reload and select the new preset
        self._load_presets()
        idx = self._preset_combo.findText(text)
        if idx >= 0:
            self._preset_combo.setCurrentIndex(idx)
        QMessageBox.information(self, "保存成功", f"预设已保存:\n{text}")

    def _on_preset_selected(self, index):
        """Fill the format input when a preset is selected."""
        text = self._preset_combo.itemData(index)
        if text:
            self._output_filename_format.setText(text)

    def _rebuild_var_buttons(self):
        """Rebuild variable insertion buttons from config fields + special vars"""
        field_vars = ['{姓名}', '{组数}', '{学号}', '{班级}', '{年}', '{月}', '{日}', '{实验名称}']
        # for f in self._cfg.fields:
        #     if f.get('type') == 'plain_text':
        #         field_vars.append(f"{{{f['name']}}}")

        # Remove old dynamic buttons (keep first 2 special ones)
        for btn in self._var_buttons[2:]:
            self._var_layout.removeWidget(btn)
            btn.deleteLater()
        self._var_buttons = self._var_buttons[:2]

        # Add field variable buttons before the stretch
        existing = {b.text() for b in self._var_buttons}
        insert_idx = self._var_layout.count() - 1  # always before stretch
        for v in field_vars:
            if v not in existing:
                btn = QPushButton(v)
                btn.setFixedHeight(24)
                btn.setStyleSheet("font-size: 11px; padding: 0 8px;")
                btn.clicked.connect(lambda checked, val=v: self._insert_var(val))
                self._var_layout.insertWidget(insert_idx, btn)
                self._var_buttons.append(btn)

    def _insert_var(self, var_name):
        """Insert variable placeholder at cursor position in the filename format field"""
        self._output_filename_format.insert(var_name)

    def _on_subject_changed(self, subject):
        self._cfg.switch_subject(subject)
        self._load_data()

    def _browse_template(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 Word 模板", str(self._cfg.get_template_dir()),
            "Word 文档 (*.docx);;所有文件 (*)"
        )
        if path:
            self._template_path.setText(path)

    def _browse_student_list(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择学生名单", "",
            "JSON 文件 (*.json);;所有文件 (*)"
        )
        if path:
            self._student_list_path.setText(path)

    def _add_material(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择实验资料", "",
            "资料文件 (*.pdf *.docx *.doc *.txt *.md *.pptx *.c *.h *.py);;所有文件 (*)"
        )
        if not files:
            return
        dest_dir = self._cfg.get_materials_dir()
        os.makedirs(dest_dir, exist_ok=True)
        for f in files:
            shutil.copy2(f, os.path.join(dest_dir, os.path.basename(f)))
        self._refresh_materials()

    def _delete_material(self):
        item = self._material_list.currentItem()
        if not item:
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        if not path or not os.path.exists(path):
            return
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定删除材料文件？\n{os.path.basename(path)}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            os.remove(path)
        except PermissionError:
            QMessageBox.warning(
                self, "删除失败",
                f"文件正在被其他程序占用，无法删除。\n请关闭相关程序后重试。"
            )
        except Exception as e:
            QMessageBox.warning(self, "删除失败", str(e))
        self._refresh_materials()

    def _refresh_materials(self):
        self._material_list.clear()
        mat_dir = self._cfg.get_materials_dir()
        if os.path.exists(mat_dir):
            for f in sorted(os.listdir(mat_dir)):
                full = os.path.join(mat_dir, f)
                if os.path.isfile(full):
                    item = QListWidgetItem(f)
                    item.setData(Qt.ItemDataRole.UserRole, full)
                    self._material_list.addItem(item)

    def _save_config(self):
        ctx = self._cfg.experiment_context
        ctx['experiment_name'] = self._exp_name.text()
        ctx['count'] = self._exp_count.text()
        if self._output_filename_format.text():
            ctx['output_filename_format'] = self._output_filename_format.text()

        # Store full paths for template and student list
        project_cfg = self._cfg.project_config
        if self._template_path.text():
            project_cfg['template_file'] = self._template_path.text()
        if self._student_list_path.text():
            project_cfg['student_list'] = self._student_list_path.text()

        self._cfg.save_config()
        QMessageBox.information(self, "保存成功", "配置已保存")

    def _run_template_analysis(self):
        from PySide6.QtWidgets import QProgressDialog
        template = self._template_path.text()
        if not template or not os.path.exists(template):
            QMessageBox.warning(self, "提示", "请先选择有效的 Word 模板文件")
            return

        subject = self._subject_combo.currentText()

        # 思考题对话框：可填可跳过
        dialog = ThoughtQuestionsDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        questions_text = dialog.user_text
        user_skipped = dialog.skipped

        try:
            from setup_agent import TemplateAnalyzerAgent
            analyzer = TemplateAnalyzerAgent()
            exp_name = self._exp_name.text() or "实验"
            count = self._exp_count.text() or ""

            # 传递实验信息作为分析上下文
            topic = exp_name
            if questions_text:
                topic += "\n\n思考题：\n" + questions_text

            progress = QProgressDialog("正在分析模板...", None, 0, 0, self)
            progress.setWindowTitle("分析中")
            progress.show()
            QMessageBox.information(self, "提示",
                                    "模板分析将调用 LLM，请稍候。\n分析完成后将自动生成配置文件和提示词。\n\n注意：需在 .env 中配置 LLM_Prom_KEY")
            config_path = self._cfg.get_config_path(subject)

            # 2. 动态获取当前科目专属的 prompts 存储文件夹
            prompt_dir_rel = SUBJECT_PROMPT_DIRS.get(subject, 'prompts')
            prompt_dir = os.path.join(self._cfg.PROJECT_ROOT, prompt_dir_rel)

            # 3. 将这两个专属路径传入分析方法中，完成专属更新
            analyzer.analyze_template(
                template_path=template,
                experiment_topic=topic,
                experiment_subject=subject,
                experiment_count=count,
                experiment_name=exp_name,
                config_path=config_path,
                prompt_dir=prompt_dir
            )
            progress.close()

            # 后处理：根据用户输入处理思考题提示词文件
            self._post_process_questions(subject, questions_text, user_skipped)

            self._cfg.load_config(subject)
            self._load_data()
            QMessageBox.information(self, "完成", "模板分析完成，配置文件已生成")
        except Exception as e:
            QMessageBox.critical(self, "分析失败", f"模板分析出错: {e}")

    def _post_process_questions(self, subject, questions_text, skipped):
        """分析完成后，根据用户是否填写思考题来处理提示词文件"""
        prompt_dir_rel = SUBJECT_PROMPT_DIRS.get(subject, 'prompts')
        prompt_dir = os.path.join(self._cfg.PROJECT_ROOT, prompt_dir_rel)

        if not os.path.exists(prompt_dir):
            return

        # 查找思考题相关文件
        questions_file = None
        for f in os.listdir(prompt_dir):
            if f.endswith('.txt') and any(kw in f.lower() for kw in ['question', '思考', 'thought']):
                questions_file = os.path.join(prompt_dir, f)
                break

        # 如果没找到但用户提供了思考题，创建 questions.txt
        if not questions_file and not skipped and questions_text:
            questions_file = os.path.join(prompt_dir, 'questions.txt')

        if not questions_file:
            return

        section_marker = "【本章节特定要求】"

        if skipped or not questions_text:
            # 跳过/未填写 → 将思考题提示词置空
            with open(questions_file, 'w', encoding='utf-8') as f:
                f.write(f"【角色设定】\n无需填写本部分内容。\n\n{section_marker}\n无")
        else:
            # 填写了思考题 → 注入到提示词文件中
            if os.path.exists(questions_file):
                with open(questions_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                if section_marker in content:
                    before, after = content.split(section_marker, 1)
                    # 找到该章节后的下一个章节标记或文件末尾
                    rest = after
                    next_section_pos = None
                    for m in ["\n【", "\n\n【"]:
                        pos = rest.find(m, 1)
                        if pos != -1 and (next_section_pos is None or pos < next_section_pos):
                            next_section_pos = pos
                    if next_section_pos:
                        after_section = rest[next_section_pos:]
                    else:
                        after_section = ""
                    new_content = (before + section_marker +
                                   "\n请根据以下思考题进行解答：\n" + questions_text + "\n" + after_section)
                else:
                    new_content = content + f"\n{section_marker}\n请根据以下思考题进行解答：\n{questions_text}\n"
                with open(questions_file, 'w', encoding='utf-8') as f:
                    f.write(new_content)
            else:
                with open(questions_file, 'w', encoding='utf-8') as f:
                    f.write(
                        f"【角色设定】\n你现在是一名正在撰写实验报告的学生。\n\n{section_marker}\n请根据以下思考题进行解答：\n{questions_text}\n")
