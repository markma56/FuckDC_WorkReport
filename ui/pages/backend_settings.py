import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QLabel, QLineEdit,
    QPushButton, QGroupBox, QMessageBox, QScrollArea
)
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame

from ui.config_manager import ConfigManager


class BackendSettingsPage(QWidget):
    def __init__(self, config_mgr: ConfigManager):
        super().__init__()
        self._cfg = config_mgr
        self._setup_ui()
        self._load_env()

    def _setup_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(12)

        # LLM settings
        llm_group = QGroupBox("LLM 接口配置（生成报告使用）")
        llm_layout = QFormLayout(llm_group)

        self._llm_base_url = QLineEdit()
        self._llm_base_url.setPlaceholderText("https://api.openai.com/v1")
        llm_layout.addRow("Base URL:", self._llm_base_url)

        self._llm_api_key = QLineEdit()
        self._llm_api_key.setPlaceholderText("sk-...")
        self._llm_api_key.setEchoMode(QLineEdit.EchoMode.Password)
        llm_layout.addRow("API Key:", self._llm_api_key)

        self._llm_model = QLineEdit()
        self._llm_model.setPlaceholderText("gpt-4o-mini")
        llm_layout.addRow("Model:", self._llm_model)

        layout.addWidget(llm_group)

        # Prompt analysis LLM settings
        prom_group = QGroupBox("Prompt 分析接口配置（模板分析使用）")
        prom_layout = QFormLayout(prom_group)

        self._prom_base_url = QLineEdit()
        self._prom_base_url.setPlaceholderText("https://api.openai.com/v1")
        prom_layout.addRow("Base URL:", self._prom_base_url)

        self._prom_api_key = QLineEdit()
        self._prom_api_key.setPlaceholderText("sk-...")
        self._prom_api_key.setEchoMode(QLineEdit.EchoMode.Password)
        prom_layout.addRow("API Key:", self._prom_api_key)

        self._prom_model = QLineEdit()
        self._prom_model.setPlaceholderText("gpt-4o")
        prom_layout.addRow("Model:", self._prom_model)

        layout.addWidget(prom_group)

        # Temperature settings
        temp_group = QGroupBox("生成参数")
        temp_layout = QFormLayout(temp_group)

        self._global_temp = QLineEdit()
        self._global_temp.setPlaceholderText("0.7")
        temp_layout.addRow("全局温度:", self._global_temp)

        self._perturbation = QLineEdit()
        self._perturbation.setPlaceholderText("0.15")
        temp_layout.addRow("学生扰动:", self._perturbation)

        layout.addWidget(temp_group)

        # Save button
        self._btn_save = QPushButton("保存配置")
        self._btn_save.clicked.connect(self._save_env)
        self._btn_save.setStyleSheet("""
            QPushButton {
                background-color: #0078d4; color: white;
                padding: 8px 24px; font-size: 14px; font-weight: bold;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #106ebe; }
        """)
        layout.addWidget(self._btn_save)
        layout.addStretch()

        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.addWidget(scroll)

    def _load_env(self):
        env = self._cfg._env_data
        self._llm_base_url.setText(env.get('LLM_BASE_URL', ''))
        self._llm_api_key.setText(env.get('LLM_API_KEY', ''))
        self._llm_model.setText(env.get('LLM_MODEL', ''))
        self._prom_base_url.setText(env.get('LLM_Prom_BASE_URL', ''))
        self._prom_api_key.setText(env.get('LLM_Prom_KEY', ''))
        self._prom_model.setText(env.get('LLM_Prom_MODEL', ''))
        self._global_temp.setText(env.get('LLM_GLOBAL_TEMPERATURE', ''))
        self._perturbation.setText(env.get('LLM_PERTURBATION', ''))

    def _save_env(self):
        env = {
            'LLM_BASE_URL': self._llm_base_url.text().strip(),
            'LLM_API_KEY': self._llm_api_key.text().strip(),
            'LLM_MODEL': self._llm_model.text().strip(),
            'LLM_Prom_BASE_URL': self._prom_base_url.text().strip(),
            'LLM_Prom_KEY': self._prom_api_key.text().strip(),
            'LLM_Prom_MODEL': self._prom_model.text().strip(),
            'LLM_GLOBAL_TEMPERATURE': self._global_temp.text().strip(),
            'LLM_PERTURBATION': self._perturbation.text().strip(),
        }
        self._cfg.save_env(env)
        QMessageBox.information(self, "保存成功", "后台配置已保存")
