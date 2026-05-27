from PySide6.QtCore import QSettings
from PySide6.QtGui import QPalette, QColor
from PySide6.QtWidgets import QApplication


class ThemeManager:
    MODE_SYSTEM = "system"
    MODE_LIGHT = "light"
    MODE_DARK = "dark"

    def __init__(self):
        self._settings = QSettings("ExperimentAgent", "实验报告生成系统")
        self._mode = self._settings.value("theme_mode", self.MODE_SYSTEM)

    def get_mode(self):
        return self._mode

    def set_mode(self, mode):
        self._mode = mode
        self._settings.setValue("theme_mode", mode)

    def get_effective(self):
        if self._mode == self.MODE_SYSTEM:
            try:
                from PySide6.QtGui import QGuiApplication
                return self.MODE_DARK if QGuiApplication.isDarkMode() else self.MODE_LIGHT
            except AttributeError:
                pass
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                     r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
                val = winreg.QueryValueEx(key, "AppsUseLightTheme")[0]
                winreg.CloseKey(key)
                return self.MODE_DARK if val == 0 else self.MODE_LIGHT
            except Exception:
                pass
            return self.MODE_LIGHT
        return self._mode

    def apply(self, app: QApplication, window):
        effective = self.get_effective()

        if effective == self.MODE_DARK:
            qss = """
              QWidget {
                  font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
                  font-size: 13px;
                  color: #D4D4D4;
              }
              QScrollArea {
                  border: none;
                  background-color: #2D2D2D;
              }
              /* 现代卡片式 GroupBox */
              QGroupBox {
                  font-weight: bold;
                  font-size: 14px;
                  border: 1px solid #3E3E3E;
                  border-radius: 8px;
                  margin-top: 12px;
                  padding: 16px;
                  background-color: #252525;
              }
              QGroupBox::title {
                  subcontrol-origin: margin;
                  subcontrol-position: top left;
                  left: 15px;
                  padding: 0 5px;
                  color: #0078D4;
              }
              /* 极简精致输入框 */
              QLineEdit {
                  border: 1px solid #454545;
                  border-radius: 6px;
                  padding: 6px 10px;
                  background-color: #1E1E1E;
                  selection-background-color: #0078D4;
              }
              QLineEdit:focus {
                  border: 1.5px solid #0078D4;
                  background-color: #202020;
              }
              /* 高级下拉选择框 */
              QComboBox {
                  border: 1px solid #454545;
                  border-radius: 6px;
                  padding: 5px 10px;
                  background-color: #1E1E1E;
                  min-width: 6em;
              }
              QComboBox::drop-down {
                  subcontrol-origin: padding;
                  subcontrol-position: top right;
                  width: 20px;
                  border-left: none;
              }
              /* 扁平微交互按钮 */
              QPushButton {
                  background-color: #3A3A3A;
                  color: #FFFFFF;
                  border: 1px solid #454545;
                  border-radius: 6px;
                  padding: 6px 16px;
                  font-weight: 500;
              }
              QPushButton:hover {
                  background-color: #4A4A4A;
                  border-color: #5A5A5A;
              }
              QPushButton:pressed {
                  background-color: #2D2D2D;
              }
              /* 高级无界表格 */
              QTableWidget {
                  background-color: #1E1E1E;
                  gridline-color: #2F2F2F;
                  border: 1px solid #3E3E3E;
                  border-radius: 8px;
              }
              QHeaderView::section {
                  background-color: #252525;
                  color: #888888;
                  padding: 8px;
                  border: none;
                  font-weight: bold;
              }
              /* 极致丝滑细微滚动条 */
              QScrollBar:vertical {
                  border: none;
                  background: #252525;
                  width: 8px;
                  margin: 0px;
              }
              QScrollBar::handle:vertical {
                  background: #4F4F4F;
                  min-height: 20px;
                  border-radius: 4px;
              }
              QScrollBar::handle:vertical:hover {
                  background: #6F6F6F;
              }
              QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                  height: 0px;
              }
              """
        else:
            # 浅色模式 Premium QSS 样式
            qss = """
              QWidget {
                  font-family: "Segoe UI", "Microsoft YaHei", sans-serif;
                  font-size: 13px;
                  color: #2D2D2D;
              }
              QScrollArea {
                  border: none;
                  background-color: #F5F5F5;
              }
              QGroupBox {
                  font-weight: bold;
                  font-size: 14px;
                  border: 1px solid #E0E0E0;
                  border-radius: 8px;
                  margin-top: 12px;
                  padding: 16px;
                  background-color: #FFFFFF;
              }
              QGroupBox::title {
                  subcontrol-origin: margin;
                  subcontrol-position: top left;
                  left: 15px;
                  padding: 0 5px;
                  color: #0078D4;
              }
              QLineEdit {
                  border: 1px solid #D0D0D0;
                  border-radius: 6px;
                  padding: 6px 10px;
                  background-color: #FFFFFF;
              }
              QLineEdit:focus {
                  border: 1.5px solid #0078D4;
              }
              QComboBox {
                  border: 1px solid #D0D0D0;
                  border-radius: 6px;
                  padding: 5px 10px;
                  background-color: #FFFFFF;
              }
              QPushButton {
                  background-color: #F0F0F0;
                  color: #333333;
                  border: 1px solid #D0D0D0;
                  border-radius: 6px;
                  padding: 6px 16px;
              }
              QPushButton:hover {
                  background-color: #E5E5E5;
              }
              QTableWidget {
                  background-color: #FFFFFF;
                  gridline-color: #EAEAEA;
                  border: 1px solid #E0E0E0;
                  border-radius: 8px;
              }
              QHeaderView::section {
                  background-color: #F9F9F9;
                  color: #666666;
                  padding: 8px;
                  border: none;
              }
              QScrollBar:vertical {
                  border: none;
                  background: #F0F0F0;
                  width: 8px;
              }
              QScrollBar::handle:vertical {
                  background: #CDCDCD;
                  border-radius: 4px;
              }
              """
        app.setStyleSheet(qss)
        if hasattr(window, 'refresh_styles'):
            window.refresh_styles()
