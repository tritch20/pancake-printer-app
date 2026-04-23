from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QPixmap
from PySide6.QtWidgets import QFrame, QLabel, QMenu, QVBoxLayout

from models.design import Design


class DesignCard(QFrame):
    clicked = Signal(object)
    delete_requested = Signal(object)

    def __init__(self, design: Design) -> None:
        super().__init__()
        self.design = design
        self.setObjectName("DesignCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumWidth(220)
        self.setMaximumWidth(260)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)

        self.image_label = QLabel()
        self.image_label.setFixedHeight(180)
        self.image_label.setAlignment(Qt.AlignCenter)

        pixmap = QPixmap(str(design.image_file))
        if not pixmap.isNull():
            self.image_label.setPixmap(
                pixmap.scaled(220, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        else:
            self.image_label.setText("No Image")
            self.image_label.setAlignment(Qt.AlignCenter)

        layout.addWidget(self.image_label)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.design)
        super().mousePressEvent(event)

    def contextMenuEvent(self, event) -> None:
        menu = QMenu(self)
        delete_action = QAction("Delete Design", self)
        delete_action.triggered.connect(lambda: self.delete_requested.emit(self.design))
        menu.addAction(delete_action)
        menu.exec(event.globalPos())