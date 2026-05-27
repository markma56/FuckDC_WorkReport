# -*- coding: utf-8 -*-
import os
import shutil
import yaml
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QGroupBox,
    QListWidget, QListWidgetItem, QMessageBox, QTextEdit, QLabel
)
from PySide6.QtCore import Qt
from ui.config_manager import ConfigManager, SUBJECT_CONFIGS


class ConfigManagementPage(QWidget):
    def __init__(self, config_mgr: ConfigManager):
        super().__init__()
        self._cfg = config_mgr
        self._setup_ui()
        self._load_subject_list()

    def _setup_ui(self):
        # 1. 主布局：左右分栏
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)

        # ================= 左侧控制面板 (占 35% 宽度) =================
        left_panel = QVBoxLayout()
        left_panel.setSpacing(12)

        # 区域 A: 科目配置文件列表
        cfg_group = QGroupBox("1. 科目配置文件")
        cfg_layout = QVBoxLayout(cfg_group)
        self._cfg_list = QListWidget()
        self._cfg_list.setAlternatingRowColors(True)
        self._cfg_list.currentItemChanged.connect(self._on_config_selected)
        cfg_layout.addWidget(self._cfg_list)

        cfg_btn_row = QHBoxLayout()
        self._btn_open_cfg = QPushButton("📂 打开物理文件")
        self._btn_open_cfg.clicked.connect(self._open_config)
        self._btn_backup_cfg = QPushButton("🛡️ 备份配置")
        self._btn_backup_cfg.clicked.connect(self._backup_config)
        cfg_btn_row.addWidget(self._btn_open_cfg)
        cfg_btn_row.addWidget(self._btn_backup_cfg)
        cfg_layout.addLayout(cfg_btn_row)
        left_panel.addWidget(cfg_group, 2)  # 权重 2

        # 区域 B (新增): 可视化字段管理器
        fields_group = QGroupBox("2. 实验字段管理 (快速删除)")
        fields_layout = QVBoxLayout(fields_group)

        self._fields_list = QListWidget()
        self._fields_list.setAlternatingRowColors(True)
        self._fields_list.setToolTip("当前科目生成的全部字段，选择后可点击下方按钮直接移除。")
        fields_layout.addWidget(self._fields_list)

        self._btn_delete_field = QPushButton("🗑️ 删除选中的不需要字段")
        self._btn_delete_field.clicked.connect(self._delete_selected_field)
        self._btn_delete_field.setStyleSheet("""
            QPushButton {
                background-color: #d32f2f; color: white;
                font-weight: bold; border-radius: 4px; padding: 6px;
            }
            QPushButton:hover { background-color: #b71c1c; }
        """)
        fields_layout.addWidget(self._btn_delete_field)
        left_panel.addWidget(fields_group, 3)  # 权重 3 (高度高一些)

        main_layout.addLayout(left_panel, 35)

        # ================= 右侧编辑器面板 (占 65% 宽度) =================
        right_panel = QVBoxLayout()
        editor_group = QGroupBox("配置编辑区 (YAML)")
        editor_layout = QVBoxLayout(editor_group)

        # 100% 填满高度的编辑器
        self._config_editor = QTextEdit()
        self._config_editor.setPlaceholderText("选择配置文件后显示内容...")
        self._config_editor.setStyleSheet("""
            QTextEdit {
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #333;
                border-radius: 6px;
            }
        """)
        editor_layout.addWidget(self._config_editor)

        editor_btn_row = QHBoxLayout()
        self._btn_reload = QPushButton("🔄 重新加载")
        self._btn_reload.clicked.connect(self._reload_config)
        self._btn_save_config = QPushButton("💾 保存修改")
        self._btn_save_config.clicked.connect(self._save_config_changes)
        self._btn_save_config.setStyleSheet("""
            QPushButton {
                background-color: #0078d4; color: white;
                padding: 6px 20px; font-weight: bold; border-radius: 4px;
            }
            QPushButton:hover { background-color: #106ebe; }
        """)
        editor_btn_row.addWidget(self._btn_reload)
        editor_btn_row.addWidget(self._btn_save_config)
        editor_btn_row.addStretch()
        editor_layout.addLayout(editor_btn_row)

        right_panel.addWidget(editor_group)
        main_layout.addLayout(right_panel, 65)

    def _load_subject_list(self):
        self._cfg_list.clear()
        for subject, fname in SUBJECT_CONFIGS.items():
            path = os.path.join(self._cfg.PROJECT_ROOT, fname)
            exists = os.path.exists(path)
            label = f"{subject} ({fname})" if exists else f"{subject} ({fname}) [未创建]"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, path)
            item.setData(Qt.ItemDataRole.UserRole + 1, subject)
            self._cfg_list.addItem(item)

    def _on_config_selected(self, current, previous):
        if not current:
            self._fields_list.clear()
            return
        path = current.data(Qt.ItemDataRole.UserRole)
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
                self._config_editor.setPlainText(content)
                # 动态加载并解析字段列表
                self._load_fields_from_yaml(content)
        else:
            self._config_editor.setPlainText("")
            self._fields_list.clear()

    def _load_fields_from_yaml(self, yaml_text):
        """解析 YAML 文本并将 fields 显示在左侧列表中"""
        self._fields_list.clear()
        try:
            data = yaml.safe_load(yaml_text)
            if data and "fields" in data:
                for field in data["fields"]:
                    f_name = field.get("name", "未命名字段")
                    f_type = field.get("type", "plain_text")
                    label = f"{f_name} [{f_type}]"
                    item = QListWidgetItem(label)
                    item.setData(Qt.ItemDataRole.UserRole, f_name)  # 存储纯粹的字段名
                    self._fields_list.addItem(item)
        except Exception:
            pass  # 防止临时编辑 YAML 语法不完整时解析崩溃

    def _delete_selected_field(self):
        """可视化删除字段核心逻辑"""
        item = self._fields_list.currentItem()
        if not item:
            QMessageBox.warning(self, "提示", "请先在字段列表中选择一个要删除的字段！")
            return

        field_name = item.data(Qt.ItemDataRole.UserRole)
        reply = QMessageBox.question(
            self, "确认删除字段",
            f"确定要在内存中删除字段【{field_name}】吗？\n\n"
            "⚠️ 注意：删除后，右侧 YAML 文本会自动更新，您仍需要点击右下角「保存修改」以同步到磁盘文件。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        yaml_text = self._config_editor.toPlainText()
        try:
            data = yaml.safe_load(yaml_text) or {}
            if "fields" in data:
                # 过滤掉同名字段
                original_len = len(data["fields"])
                data["fields"] = [f for f in data["fields"] if f.get("name") != field_name]

                if len(data["fields"]) == original_len:
                    QMessageBox.warning(self, "删除失败", "在 YAML 文件中未定位到匹配的字段名称。")
                    return

                # 重新序列化并回写到编辑器中，让用户清晰看到改动
                new_yaml = yaml.safe_dump(data, allow_unicode=True, sort_keys=False, default_flow_style=False)
                self._config_editor.setPlainText(new_yaml)

                # 刷新左侧可视化字段列表
                self._load_fields_from_yaml(new_yaml)
                QMessageBox.information(self, "删除成功",
                                        f"字段【{field_name}】已从编辑器中移出。请务必记得点击右下角「保存修改」！")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"解析/修改 YAML 失败，请检查右侧 YAML 格式是否正确:\n{e}")

    def _open_config(self):
        item = self._cfg_list.currentItem()
        if not item:
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        if os.path.exists(path):
            os.startfile(path)

    def _backup_config(self):
        item = self._cfg_list.currentItem()
        if not item:
            QMessageBox.warning(self, "提示", "请先选择一个配置")
            return
        src = item.data(Qt.ItemDataRole.UserRole)
        if not os.path.exists(src):
            QMessageBox.warning(self, "提示", "配置文件不存在")
            return
        backup_dir = os.path.join(self._cfg.PROJECT_ROOT, 'backup')
        os.makedirs(backup_dir, exist_ok=True)
        dst = os.path.join(backup_dir, os.path.basename(src) + '.bak')
        shutil.copy2(src, dst)
        QMessageBox.information(self, "备份成功", f"已备份到:\n{dst}")

    def _reload_config(self):
        self._on_config_selected(self._cfg_list.currentItem(), None)

    def _save_config_changes(self):
        item = self._cfg_list.currentItem()
        if not item:
            QMessageBox.warning(self, "提示", "请先选择一个配置文件")
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        text = self._config_editor.toPlainText()
        try:
            yaml.safe_load(text)
        except Exception as e:
            QMessageBox.warning(self, "YAML 格式错误", f"请检查格式:\n{e}")
            return
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)
        QMessageBox.information(self, "保存成功", "配置文件已保存到磁盘")
        self._load_fields_from_yaml(text)

    def refresh(self):
        self._load_subject_list()
