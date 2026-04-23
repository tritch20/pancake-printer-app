from __future__ import annotations

from PySide6.QtWidgets import QFrame, QPushButton, QHBoxLayout


class ManualControlsPanel(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("ManualControls")

        # Buttons
        self.pump_on_button = QPushButton("Pump ON")
        self.pump_off_button = QPushButton("Pump OFF")
        self.prime_button = QPushButton("Prime")
        self.conveyor_button = QPushButton("Conveyor ON")
        self.home_button = QPushButton("Home")

        # Layout (horizontal, compact)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(8)

        layout.addWidget(self.pump_on_button)
        layout.addWidget(self.pump_off_button)
        layout.addWidget(self.prime_button)
        layout.addWidget(self.conveyor_button)
        layout.addWidget(self.home_button)
        layout.addStretch()