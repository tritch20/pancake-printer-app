from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QWidget,
)


class PrinterStatusBar(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.connection_label = QLabel("Disconnected")
        self.homed_label = QLabel("Not Homed")
        self.state_label = QLabel("Idle")

        self.port_dropdown = QComboBox()
        self.port_dropdown.setMinimumWidth(140)

        self.refresh_ports_button = QPushButton("Refresh Ports")

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        self.connect_button = QPushButton("Connect")
        self.pause_button = QPushButton("Pause")
        self.resume_button = QPushButton("Resume")
        self.cancel_button = QPushButton("Cancel")
        self.estop_button = QPushButton("EMERGENCY STOP")
        self.clear_estop_button = QPushButton("Clear E-Stop")

        self.estop_button.setObjectName("EmergencyButton")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        layout.addWidget(QLabel("Port:"))
        layout.addWidget(self.port_dropdown)
        layout.addWidget(self.refresh_ports_button)
        layout.addWidget(self.connection_label)
        layout.addWidget(self.homed_label)
        layout.addWidget(self.state_label)
        layout.addWidget(self.progress, 1)
        layout.addWidget(self.connect_button)
        layout.addWidget(self.pause_button)
        layout.addWidget(self.resume_button)
        layout.addWidget(self.cancel_button)
        layout.addWidget(self.estop_button)
        layout.addWidget(self.clear_estop_button)