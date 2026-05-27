from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
    QStackedWidget, QFrame, QApplication, QComboBox, QLabel
)
from PySide6.QtCore import Qt

from ui.config_manager import ConfigManager
from ui.theme import ThemeManager
from ui.pages.experiment_config import ExperimentConfigPage
from ui.pages.student_list import StudentListPage
from ui.pages.config_management import ConfigManagementPage
from ui.pages.thinking_questions import ThinkingQuestionsPage
from ui.pages.backend_settings import BackendSettingsPage
from ui.pages.generate_report import GenerateReportPage
from ui.pages.output_management import OutputManagementPage


class NavButton(QPushButton):
    def __init__(self, text, icon_char="☰"):
        super().__init__()
        self.setText(f"  {icon_char}  {text}")
        self.setFixedHeight(44)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setCheckable(True)


class MainWindow(QMainWindow):
    def __init__(self, theme_mgr):
        super().__init__()
        self._cfg = ConfigManager()
        self._theme_mgr = theme_mgr
        self._setup_window()
        self._setup_ui()

    def _setup_window(self):
        self.setWindowTitle("Word报告生成系统 v1.0")
        self.resize(1280, 860)
        self.setMinimumSize(960, 640)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left sidebar
        self._sidebar = QFrame()
        self._sidebar.setFixedWidth(200)
        sidebar_layout = QVBoxLayout(self._sidebar)
        sidebar_layout.setContentsMargins(8, 12, 8, 12)
        sidebar_layout.setSpacing(4)

        self._title = QPushButton("Word报告生成系统")
        self._title.setEnabled(False)
        sidebar_layout.addWidget(self._title)

        self._sep = QFrame()
        self._sep.setFrameShape(QFrame.Shape.HLine)
        sidebar_layout.addWidget(self._sep)

        self._nav_btn_group = []
        nav_items = [
            ("实验配置", ""),
            ("名单管理", ""),
            ("配置管理", ''),
            ("提示词管理", ""),
            ("AI配置", ""),
            ("生成内容", ""),
            ("输出管理", ""),
        ]

        for text, icon in nav_items:
            btn = NavButton(text, icon)
            btn.clicked.connect(lambda checked, t=text: self._switch_page(t))
            sidebar_layout.addWidget(btn)
            self._nav_btn_group.append(btn)

        sidebar_layout.addStretch()

        self._theme_label = QLabel("主题设置")
        sidebar_layout.addWidget(self._theme_label)

        self._theme_combo = QComboBox()
        self._theme_combo.addItem("跟随系统", ThemeManager.MODE_SYSTEM)
        self._theme_combo.addItem("浅色模式", ThemeManager.MODE_LIGHT)
        self._theme_combo.addItem("深色模式", ThemeManager.MODE_DARK)

        current = self._theme_mgr.get_mode()
        idx = self._theme_combo.findData(current)
        if idx >= 0:
            self._theme_combo.setCurrentIndex(idx)

        self._theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        sidebar_layout.addWidget(self._theme_combo)

        self._ver = QPushButton("v1.0")
        self._ver.setEnabled(False)
        sidebar_layout.addWidget(self._ver)

        main_layout.addWidget(self._sidebar)

        # Right content area
        self._content_frame = QFrame()
        content_layout = QVBoxLayout(self._content_frame)
        content_layout.setContentsMargins(0, 0, 0, 0)

        self._stack = QStackedWidget()

        self._pages = {}
        page_classes = [
            ("实验配置", ExperimentConfigPage),
            ("名单管理", StudentListPage),
            ("配置管理", ConfigManagementPage),
            ("提示词管理", ThinkingQuestionsPage),
            ("AI配置", BackendSettingsPage),
            ("生成内容", GenerateReportPage),
            ("输出管理", OutputManagementPage),
        ]

        for name, cls in page_classes:
            page = cls(self._cfg)
            self._pages[name] = page
            self._stack.addWidget(page)

        content_layout.addWidget(self._stack)
        main_layout.addWidget(self._content_frame, 1)

        if self._nav_btn_group:
            self._nav_btn_group[0].setChecked(True)
        self._stack.setCurrentIndex(0)

        self.refresh_styles()

    def refresh_styles(self):
        theme = self._theme_mgr.get_effective()

        if theme == ThemeManager.MODE_DARK:
            self._sidebar.setStyleSheet("""
                QFrame {
                    background-color: #252525;
                    border-right: 1px solid #383838;
                }
            """)
            self._title.setStyleSheet("""
                QPushButton {
                    color: #ffffff; font-size: 15px; font-weight: bold;
                    padding: 12px 8px; border: none; background-color: transparent;
                }
            """)
            self._sep.setStyleSheet("color: #383838;")
            self._ver.setStyleSheet("""
                QPushButton {
                    color: #888; font-size: 11px;
                    padding: 4px; border: none; background-color: transparent;
                }
            """)
            self._content_frame.setStyleSheet("background-color: #2d2d2d;")
            self._theme_label.setStyleSheet("color: #aaa; font-size: 11px; padding: 4px 8px;")
            for btn in self._nav_btn_group:
                btn.setStyleSheet("""
                    QPushButton {
                        text-align: left; padding-left: 16px;
                        border: none; border-radius: 6px; font-size: 14px;
                        color: #e0e0e0; background-color: transparent;
                    }
                    QPushButton:hover { background-color: #3a3a3a; color: #ffffff; }
                    QPushButton:checked {
                        background-color: #0078d4; color: #ffffff; font-weight: bold;
                    }
                """)
        else:
            self._sidebar.setStyleSheet("""
                QFrame {
                    background-color: #e8e8e8;
                    border-right: 1px solid #d0d0d0;
                }
            """)
            self._title.setStyleSheet("""
                QPushButton {
                    color: #333333; font-size: 15px; font-weight: bold;
                    padding: 12px 8px; border: none; background-color: transparent;
                }
            """)
            self._sep.setStyleSheet("color: #d0d0d0;")
            self._ver.setStyleSheet("""
                QPushButton {
                    color: #999; font-size: 11px;
                    padding: 4px; border: none; background-color: transparent;
                }
            """)
            self._content_frame.setStyleSheet("background-color: #f5f5f5;")
            self._theme_label.setStyleSheet("color: #666; font-size: 11px; padding: 4px 8px;")
            for btn in self._nav_btn_group:
                btn.setStyleSheet("""
                    QPushButton {
                        text-align: left; padding-left: 16px;
                        border: none; border-radius: 6px; font-size: 14px;
                        color: #444444; background-color: transparent;
                    }
                    QPushButton:hover { background-color: #d0d0d0; color: #222222; }
                    QPushButton:checked {
                        background-color: #0078d4; color: #ffffff; font-weight: bold;
                    }
                """)

    def _on_theme_changed(self, index):
        mode = self._theme_combo.currentData()
        self._theme_mgr.set_mode(mode)
        app = QApplication.instance()
        if app:
            self._theme_mgr.apply(app, self)

    def _switch_page(self, name):
        idx = list(self._pages.keys()).index(name)
        self._stack.setCurrentIndex(idx)

        for btn in self._nav_btn_group:
            btn.setChecked(False)
        if 0 <= idx < len(self._nav_btn_group):
            self._nav_btn_group[idx].setChecked(True)

        page = self._pages.get(name)
        if hasattr(page, 'refresh'):
            page.refresh()

    def closeEvent(self, event):
        gen_page = self._pages.get("生成报告")
        if gen_page and hasattr(gen_page, '_gen_thread') and gen_page._gen_thread and gen_page._gen_thread.is_alive():
            from PySide6.QtWidgets import QMessageBox
            reply = QMessageBox.question(
                self, "确认退出",
                "正在生成报告，退出将终止生成任务。确定退出吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                gen_page._stop_generation()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
