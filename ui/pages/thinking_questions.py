# -*- coding: utf-8 -*-
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QListWidget, QListWidgetItem, QMessageBox, QTextEdit, QComboBox
)
from PySide6.QtCore import Qt
from ui.config_manager import ConfigManager, SUBJECT_PROMPT_DIRS


class ThinkingQuestionsPage(QWidget):
    def __init__(self, config_mgr: ConfigManager):
        super().__init__()
        self._cfg = config_mgr
        self._current_prompt_file = None
        self._setup_ui()
        self._refresh()

    def _setup_ui(self):
        # 1. 采用无滚动条的左右分栏主布局，消除无用空白
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)

        # ================= 左侧：科目和提示词文件列表 (占 30% 宽度) =================
        left_panel = QVBoxLayout()
        left_panel.setSpacing(12)

        # 区域 A: 科目选择
        subj_group = QGroupBox("选择科目")
        subj_layout = QVBoxLayout(subj_group)
        self._subject_combo = QComboBox()
        self._subject_combo.addItems(self._cfg.get_subjects())
        self._subject_combo.currentTextChanged.connect(self._on_subject_changed)
        subj_layout.addWidget(self._subject_combo)
        left_panel.addWidget(subj_group)

        # 区域 B: 文件列表
        files_group = QGroupBox("生成的提示词模板列表")
        files_layout = QVBoxLayout(files_group)
        self._file_list = QListWidget()
        self._file_list.setAlternatingRowColors(True)
        self._file_list.currentItemChanged.connect(self._on_file_selected)
        files_layout.addWidget(self._file_list)
        left_panel.addWidget(files_group, 1)  # 撑满左侧垂直空间

        main_layout.addLayout(left_panel, 30)

        # ================= 右侧：大屏提示词内容编辑器 (占 70% 宽度) =================
        right_panel = QVBoxLayout()
        editor_group = QGroupBox("提示词核心控制区 (Markdown)")
        editor_layout = QVBoxLayout(editor_group)

        # 让输入框直接霸占右侧全部高度和宽度
        self._editor = QTextEdit()
        self._editor.setPlaceholderText("请在左侧选择提示词文件后开始编辑内容...")
        self._editor.setStyleSheet("""
            QTextEdit {
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 13px;
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #333;
                border-radius: 6px;
                line-height: 1.4;
            }
        """)
        editor_layout.addWidget(self._editor)

        editor_btn_row = QHBoxLayout()
        self._btn_reload = QPushButton("🔄 重新加载")
        self._btn_reload.clicked.connect(self._reload)
        self._btn_save = QPushButton("💾 保存修改")
        self._btn_save.clicked.connect(self._save)
        self._btn_save.setStyleSheet("""
            QPushButton {
                background-color: #0078d4; color: white;
                padding: 6px 20px; font-weight: bold; border-radius: 4px;
            }
            QPushButton:hover { background-color: #106ebe; }
        """)
        editor_btn_row.addWidget(self._btn_reload)
        editor_btn_row.addWidget(self._btn_save)
        editor_btn_row.addStretch()
        editor_layout.addLayout(editor_btn_row)

        right_panel.addWidget(editor_group)
        main_layout.addLayout(right_panel, 70)

    def _on_subject_changed(self, subject):
        self._cfg.switch_subject(subject)
        self._refresh()

    def _get_prompt_dir(self):
        rel = SUBJECT_PROMPT_DIRS.get(self._cfg.current_subject, 'prompts')
        return os.path.join(self._cfg.PROJECT_ROOT, rel)

    def _refresh(self):
        self._file_list.clear()
        prompt_dir = self._get_prompt_dir()
        if os.path.exists(prompt_dir):
            for f in sorted(os.listdir(prompt_dir)):
                if f.endswith('.txt'):
                    full = os.path.join(prompt_dir, f)
                    item = QListWidgetItem(f)
                    item.setData(Qt.ItemDataRole.UserRole, full)
                    self._file_list.addItem(item)

    def _on_file_selected(self, current, previous):
        if not current:
            self._editor.clear()
            self._current_prompt_file = None
            return
        path = current.data(Qt.ItemDataRole.UserRole)
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                self._editor.setPlainText(f.read())
            self._current_prompt_file = path
        else:
            self._editor.clear()
            self._current_prompt_file = None

    def _reload(self):
        self._on_file_selected(self._file_list.currentItem(), None)

    def _save(self):
        if not self._current_prompt_file:
            QMessageBox.warning(self, "提示", "请先选择一个提示词文件")
            return
        text = self._editor.toPlainText()
        with open(self._current_prompt_file, 'w', encoding='utf-8') as f:
            f.write(text)
        QMessageBox.information(self, "保存成功", "提示词文件已成功保存")

    def refresh(self):
        self._refresh()
