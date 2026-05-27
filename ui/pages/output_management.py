import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QListWidget, QListWidgetItem, QFileDialog,
    QMessageBox, QScrollArea
)
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame

from ui.config_manager import ConfigManager, PROJECT_ROOT


class OutputManagementPage(QWidget):
    def __init__(self, config_mgr: ConfigManager):
        super().__init__()
        self._cfg = config_mgr
        self._setup_ui()
        self._refresh()

    def _setup_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(12)

        # Output directory info
        info_group = QGroupBox("输出目录")
        info_layout = QVBoxLayout(info_group)

        self._output_dir_label = QLabel()
        self._output_dir_label.setText(self._cfg.get_output_dir())
        info_layout.addWidget(self._output_dir_label)

        self._btn_open_dir = QPushButton("打开输出目录")
        self._btn_open_dir.clicked.connect(self._open_output_dir)
        info_layout.addWidget(self._btn_open_dir)

        layout.addWidget(info_group)

        # Output files list
        files_group = QGroupBox("已生成的报告文件")
        files_layout = QVBoxLayout(files_group)

        btn_row = QHBoxLayout()
        self._btn_refresh = QPushButton("刷新")
        self._btn_refresh.clicked.connect(self._refresh)
        self._btn_open_file = QPushButton("打开选中文件")
        self._btn_open_file.clicked.connect(self._open_selected)
        self._btn_delete_file = QPushButton("删除选中")
        self._btn_delete_file.clicked.connect(self._delete_selected)

        btn_row.addWidget(self._btn_refresh)
        btn_row.addWidget(self._btn_open_file)
        btn_row.addWidget(self._btn_delete_file)
        btn_row.addStretch()
        files_layout.addLayout(btn_row)

        self._file_list = QListWidget()
        self._file_list.setAlternatingRowColors(True)
        files_layout.addWidget(self._file_list)

        layout.addWidget(files_group)
        layout.addStretch()

        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.addWidget(scroll)

    def _refresh(self):
        self._file_list.clear()
        output_dir = self._cfg.get_output_dir()
        if os.path.exists(output_dir):
            for f in sorted(os.listdir(output_dir), reverse=True):
                if f.endswith('.docx'):
                    full = os.path.join(output_dir, f)
                    item = QListWidgetItem(f)
                    item.setData(Qt.ItemDataRole.UserRole, full)
                    self._file_list.addItem(item)

    def _open_output_dir(self):
        output_dir = self._cfg.get_output_dir()
        if os.path.exists(output_dir):
            os.startfile(output_dir)

    def _open_selected(self):
        item = self._file_list.currentItem()
        if not item:
            QMessageBox.warning(self, "提示", "请先选择一个文件")
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        if path and os.path.exists(path):
            os.startfile(path)

    def _delete_selected(self):
        item = self._file_list.currentItem()
        if not item:
            QMessageBox.warning(self, "提示", "请先选择一个文件")
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        if not path or not os.path.exists(path):
            return
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定删除文件？\n{os.path.basename(path)}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            os.remove(path)
            self._refresh()
        except Exception as e:
            QMessageBox.warning(self, "删除失败", str(e))

    def refresh(self):
        self._refresh()
