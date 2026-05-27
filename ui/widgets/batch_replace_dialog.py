from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QCheckBox, QComboBox
)
from PySide6.QtCore import Qt


class BatchReplaceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("批量替换")
        self.setModal(True)
        self.setMinimumWidth(500)
        self.setMinimumHeight(400)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Add row controls
        add_layout = QHBoxLayout()
        self._find_input = QLineEdit()
        self._find_input.setPlaceholderText("查找内容")
        self._replace_input = QLineEdit()
        self._replace_input.setPlaceholderText("替换为")
        self._btn_add = QPushButton("添加规则")
        self._btn_add.clicked.connect(self._add_rule)
        add_layout.addWidget(QLabel("查找:"))
        add_layout.addWidget(self._find_input)
        add_layout.addWidget(QLabel("替换:"))
        add_layout.addWidget(self._replace_input)
        add_layout.addWidget(self._btn_add)

        self._col_select = QComboBox()
        self._col_select.addItems(["全部列", "组数", "姓名", "学号", "班级"])
        self._col_select.setStyleSheet("font-size: 12px; padding: 3px;")
        add_layout.addWidget(QLabel("目标列:"))
        add_layout.addWidget(self._col_select)
        add_layout.addWidget(QLabel("查找:"))
        # Rules table
        self._table = QTableWidget(0, 3)
        self._table.setHorizontalHeaderLabels(["查找", "替换为", "操作"])
        self._table.horizontalHeader().setStretchLastSection(False)
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self._table.setColumnWidth(2, 60)

        # Action buttons
        btn_layout = QHBoxLayout()
        self._btn_apply = QPushButton("执行替换")
        self._btn_apply.clicked.connect(self._apply)
        self._btn_apply.setStyleSheet("""
            QPushButton {
                background-color: #0078d4; color: white;
                padding: 6px 16px; font-weight: bold; border-radius: 4px;
            }
            QPushButton:hover { background-color: #106ebe; }
        """)
        self._btn_cancel = QPushButton("取消")
        self._btn_cancel.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(self._btn_apply)
        btn_layout.addWidget(self._btn_cancel)

        layout.addLayout(add_layout)
        layout.addWidget(self._table)
        layout.addLayout(btn_layout)

    def _add_rule(self):
        find_text = self._find_input.text().strip()
        replace_text = self._replace_input.text().strip()
        if not find_text:
            return

        row = self._table.rowCount()
        self._table.insertRow(row)
        self._table.setItem(row, 0, QTableWidgetItem(find_text))
        self._table.setItem(row, 1, QTableWidgetItem(replace_text))
        btn_del = QPushButton("删除")
        btn_del.clicked.connect(lambda: self._delete_row(row))
        self._table.setCellWidget(row, 2, btn_del)

        self._find_input.clear()
        self._replace_input.clear()

    def _delete_row(self, row):
        self._table.removeRow(row)

    def get_rules(self):
        rules = []
        for row in range(self._table.rowCount()):
            find_item = self._table.item(row, 0)
            replace_item = self._table.item(row, 1)
            if find_item and find_item.text().strip():
                rules.append({
                    'find': find_item.text().strip(),
                    'replace': replace_item.text().strip() if replace_item else ''
                })
        return {
            "target_col": self._col_select.currentText(),
            "rules": rules
        }

    def _apply(self):
        rules = self.get_rules()
        if not rules:
            QMessageBox.warning(self, "提示", "请至少添加一条替换规则")
            return
        self.accept()
