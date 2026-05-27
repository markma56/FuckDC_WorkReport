from PySide6.QtWidgets import QTextEdit, QPushButton, QHBoxLayout, QVBoxLayout, QWidget
from PySide6.QtCore import Signal, QObject


class LogSignal(QObject):
    append = Signal(str)
    clear_signal = Signal()


class LogWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._signals = LogSignal()
        self._signals.append.connect(self._append_text)
        self._signals.clear_signal.connect(self._clear_text)

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        btn_layout = QHBoxLayout()
        self._btn_clear = QPushButton("清空日志")
        self._btn_clear.setFixedHeight(24)
        self._btn_clear.setStyleSheet("font-size: 11px; padding: 0 8px;")
        self._btn_clear.clicked.connect(self.clear)
        btn_layout.addStretch()
        btn_layout.addWidget(self._btn_clear)

        self._text = QTextEdit()
        self._text.setReadOnly(True)
        self._text.setStyleSheet("""
            QTextEdit {
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #333;
            }
        """)

        layout.addLayout(btn_layout)
        layout.addWidget(self._text)

    def _append_text(self, text):
        self._text.append(text)
        scrollbar = self._text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _clear_text(self):
        self._text.clear()

    def info(self, msg):
        self._signals.append.emit(f"[INFO] {msg}")

    def warning(self, msg):
        self._signals.append.emit(f"[WARN] {msg}")

    def error(self, msg):
        self._signals.append.emit(f"[ERROR] {msg}")

    def clear(self):
        self._signals.clear_signal.emit()
