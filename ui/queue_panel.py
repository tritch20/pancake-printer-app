from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from models.design import Design


class QueuePanel(QWidget):
    remove_requested = Signal(int)
    move_up_requested = Signal(int)
    move_down_requested = Signal(int)
    clear_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumWidth(280)

        self.title = QLabel("Queue")
        self.list_widget = QListWidget()

        self.up_button = QPushButton("Move Up")
        self.down_button = QPushButton("Move Down")
        self.remove_button = QPushButton("Remove")
        self.clear_button = QPushButton("Clear Queue")

        self.up_button.clicked.connect(self._move_up)
        self.down_button.clicked.connect(self._move_down)
        self.remove_button.clicked.connect(self._remove)
        self.clear_button.clicked.connect(self.clear_requested.emit)

        button_row = QHBoxLayout()
        button_row.addWidget(self.up_button)
        button_row.addWidget(self.down_button)

        layout = QVBoxLayout(self)
        layout.addWidget(self.title)
        layout.addWidget(self.list_widget)
        layout.addLayout(button_row)
        layout.addWidget(self.remove_button)
        layout.addWidget(self.clear_button)

    def refresh(self, queue: list[Design]) -> None:
        self.list_widget.clear()
        for design in queue:
            item = QListWidgetItem(f"{design.name}")
            self.list_widget.addItem(item)

    def _selected_index(self) -> int:
        return self.list_widget.currentRow()

    def _move_up(self) -> None:
        index = self._selected_index()
        if index >= 0:
            self.move_up_requested.emit(index)

    def _move_down(self) -> None:
        index = self._selected_index()
        if index >= 0:
            self.move_down_requested.emit(index)

    def _remove(self) -> None:
        index = self._selected_index()
        if index >= 0:
            self.remove_requested.emit(index)