from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)


class AddDesignDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add Pancake Design")
        self.resize(500, 220)

        self.name_edit = QLineEdit()
        self.image_edit = QLineEdit()
        self.gcode_edit = QLineEdit()
        self.time_spin = QSpinBox()
        self.time_spin.setRange(0, 3600)
        self.time_spin.setSuffix(" sec")

        form = QFormLayout()
        form.addRow("Design Name", self.name_edit)
        form.addRow("Image File", self._file_row(self.image_edit, "Image Files (*.png *.jpg *.jpeg *.webp)"))
        form.addRow("G-code File", self._file_row(self.gcode_edit, "G-code Files (*.gcode *.txt)"))
        form.addRow("Estimated Time", self.time_spin)

        self.save_button = QPushButton("Save")
        self.cancel_button = QPushButton("Cancel")
        self.save_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.save_button)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addStretch()
        layout.addLayout(buttons)

    def _file_row(self, line_edit: QLineEdit, filter_text: str):
        container = QHBoxLayout()
        wrapper = QVBoxLayout()

        browse = QPushButton("Browse")
        browse.clicked.connect(lambda: self._browse_file(line_edit, filter_text))

        row_widget = QHBoxLayout()
        row_widget.addWidget(line_edit)
        row_widget.addWidget(browse)

        from PySide6.QtWidgets import QWidget
        widget = QWidget()
        widget.setLayout(row_widget)
        return widget

    def _browse_file(self, target: QLineEdit, filter_text: str) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select File", "", filter_text)
        if path:
            target.setText(path)

    def get_values(self):
        return {
            "name": self.name_edit.text().strip(),
            "image_path": Path(self.image_edit.text().strip()),
            "gcode_path": Path(self.gcode_edit.text().strip()),
            "estimated_time_seconds": self.time_spin.value(),
        }