# -*- coding: utf-8 -*-
import os
import json
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QGroupBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QScrollArea, QComboBox, QLineEdit, QLabel
)
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame

from ui.config_manager import ConfigManager


class StudentListPage(QWidget):
    def __init__(self, config_mgr: ConfigManager):
        super().__init__()
        self._cfg = config_mgr
        self._students = []
        self._setup_ui()
        self._load_list()

    def _setup_ui(self):
        # 1. 直接将主布局设置在 self 页面上，不再使用 QScrollArea 容器
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)  # 四周留出高级感呼吸边距
        layout.setSpacing(12)

        # 极简一体化工具栏
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        # 选择列下拉框
        toolbar.addWidget(QLabel("选择目标列:"))
        self._col_combo = QComboBox()
        self._col_combo.setMinimumWidth(120)
        toolbar.addWidget(self._col_combo)

        # 目标内容输入框
        toolbar.addWidget(QLabel("批量替换为:"))
        self._replace_input = QLineEdit()
        self._replace_input.setPlaceholderText("输入统一修改的内容...")
        self._replace_input.setMinimumWidth(200)
        toolbar.addWidget(self._replace_input)

        # 批量执行按钮
        self._btn_batch_apply = QPushButton("⚡ 立即替换")
        self._btn_batch_apply.clicked.connect(self._batch_replace)
        self._btn_batch_apply.setStyleSheet("""
            QPushButton {
                background-color: #f3f3f3; color: #333;
                border: 1px solid #ccc; border-radius: 4px;
                padding: 5px 15px; font-weight: bold;
            }
            QPushButton:hover { background-color: #e5e5e5; }
        """)
        toolbar.addWidget(self._btn_batch_apply)

        toolbar.addStretch()

        # 保存名单按钮
        self._btn_save = QPushButton("💾 保存名单")
        self._btn_save.clicked.connect(self._save_list)
        self._btn_save.setStyleSheet("""
            QPushButton {
                background-color: #0078d4; color: white;
                border: none; border-radius: 4px;
                padding: 6px 20px; font-weight: bold;
            }
            QPushButton:hover { background-color: #106ebe; }
        """)
        toolbar.addWidget(self._btn_save)

        layout.addLayout(toolbar)

        # 学生名单卡片容器
        table_group = QGroupBox("学生名单数据看板（支持双击格子手动编辑）")
        table_layout = QVBoxLayout(table_group)
        table_layout.setContentsMargins(8, 12, 8, 8)  # 缩减卡片内边距，让表格可视面积更大

        # 关键修改：表格将天然具备 Expanding（自动填充）属性
        self._table = QTableWidget(0, 0)
        self._table.setAlternatingRowColors(True)

        # 允许水平与垂直滚动条（QTableWidget 内部自有的滚动，非常流畅）
        self._table.setHorizontalScrollMode(QTableWidget.ScrollMode.ScrollPerPixel)
        self._table.setVerticalScrollMode(QTableWidget.ScrollMode.ScrollPerPixel)

        table_layout.addWidget(self._table)

        # 2. 将 GroupBox 添加到主布局中。由于去除了底部的 Stretch，
        # 并且 QTableWidget 默认是 Expanding 的，它会瞬间霸占整个窗口的剩余所有空间！
        layout.addWidget(table_group)

    def _load_list(self):
        """加载数据并初始化显示"""
        self._students = self._cfg.load_student_list()
        self._update_table()
        self._sync_dropdown_columns()

    def _update_table(self):
        """动态解析 JSON 的所有字段，彻底解决信息显示不全问题"""
        if not self._students:
            self._table.setRowCount(0)
            self._table.setColumnCount(0)
            return

        # 1. 动态收集所有学生记录中出现过的所有 Key，保证没有任何数据被隐藏
        headers = []
        seen_headers = set()
        for student in self._students:
            for key in student.keys():
                if key not in seen_headers:
                    seen_headers.add(key)
                    headers.append(key)

        # 2. 设置表格列头
        self._table.setColumnCount(len(headers))
        self._table.setHorizontalHeaderLabels(headers)
        self._table.setRowCount(len(self._students))

        # 3. 填充数据
        for row_idx, student in enumerate(self._students):
            for col_idx, h_name in enumerate(headers):
                val = str(student.get(h_name, ''))
                self._table.setItem(row_idx, col_idx, QTableWidgetItem(val))

        # 4. 高级列宽自适应策略：先自适应撑开，再恢复为可手动拖拽，最后拉伸最后一列
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        for col in range(self._table.columnCount()):
            # 临时获取自适应宽度后，转为可交互模式（防止用户无法拖大）
            width = self._table.columnWidth(col)
            self._table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
            self._table.setColumnWidth(col, max(width + 20, 100))  # 留出安全边距

        self._table.horizontalHeader().setStretchLastSection(True)

    def _sync_dropdown_columns(self):
        """同步表格当前列到下拉框中"""
        self._col_combo.clear()
        for col in range(self._table.columnCount()):
            header_text = self._table.horizontalHeaderItem(col).text()
            self._col_combo.addItem(header_text)

    def _sync_from_table(self):
        """将表格中用户修改的内容同步回内存数组"""
        headers = [self._table.horizontalHeaderItem(col).text() for col in range(self._table.columnCount())]
        self._students = []
        for row in range(self._table.rowCount()):
            entry = {}
            for col, h_name in enumerate(headers):
                item = self._table.item(row, col)
                entry[h_name] = item.text().strip() if item else ''
            self._students.append(entry)

    def _batch_replace(self):
        """极简批量替换：直接将选中列的所有行，批量变更为输入框的内容"""
        target_col = self._col_combo.currentText()
        replace_val = self._replace_input.text().strip()

        if not target_col:
            QMessageBox.warning(self, "提示", "当前表格无有效数据列！")
            return
        if not replace_val:
            reply = QMessageBox.question(
                self, "确认清空",
                f"你输入的内容为空，执行后将清空所有学生的【{target_col}】字段。\n是否继续？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        # 1. 锁定并同步最新数据
        self._sync_from_table()

        # 2. 批量覆盖特定列
        for student in self._students:
            student[target_col] = replace_val

        # 3. 刷新视图
        self._update_table()
        QMessageBox.information(self, "批量替换成功", f"已成功将所有行的【{target_col}】列批量替换为：{replace_val}")

    def _save_list(self):
        """同步并保存名单至 JSON 文件"""
        self._sync_from_table()
        self._cfg.save_student_list(self._students)
        QMessageBox.information(self, "保存成功", f"学生名单已成功保存，共计 {len(self._students)} 名学生信息。")

    def refresh(self):
        self._load_list()
