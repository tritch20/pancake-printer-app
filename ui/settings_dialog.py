from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from models.settings import AppSettings


class SettingsDialog(QDialog):
    def __init__(self, settings: AppSettings, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.resize(460, 520)

        self.auto_connect = QCheckBox()
        self.auto_connect.setChecked(settings.auto_connect)

        self.preferred_port = QLineEdit(settings.preferred_port)

        self.baud_rate = QSpinBox()
        self.baud_rate.setRange(9600, 1000000)
        self.baud_rate.setValue(settings.baud_rate)

        self.auto_home = QCheckBox()
        self.auto_home.setChecked(settings.auto_home_on_connect)

        self.auto_start_queue = QCheckBox()
        self.auto_start_queue.setChecked(settings.auto_start_queue)

        self.conveyor_enabled = QCheckBox()
        self.conveyor_enabled.setChecked(settings.conveyor_enabled)

        self.conveyor_auto_mode = QCheckBox()
        self.conveyor_auto_mode.setChecked(settings.conveyor_auto_mode)

        self.conveyor_mode = QComboBox()
        self.conveyor_mode.addItems(["distance", "time"])
        self.conveyor_mode.setCurrentText(settings.conveyor_mode)

        self.conveyor_distance = QDoubleSpinBox()
        self.conveyor_distance.setRange(0, 10000)
        self.conveyor_distance.setValue(settings.conveyor_distance_mm)

        self.conveyor_feedrate = QSpinBox()
        self.conveyor_feedrate.setRange(1, 50000)
        self.conveyor_feedrate.setValue(settings.conveyor_feedrate)

        self.conveyor_run_seconds = QDoubleSpinBox()
        self.conveyor_run_seconds.setRange(0, 60)
        self.conveyor_run_seconds.setValue(settings.conveyor_run_seconds)

        self.delay_after_print = QDoubleSpinBox()
        self.delay_after_print.setRange(0, 10)
        self.delay_after_print.setValue(settings.delay_after_print_seconds)

        self.delay_after_conveyor = QDoubleSpinBox()
        self.delay_after_conveyor.setRange(0, 10)
        self.delay_after_conveyor.setValue(settings.delay_after_conveyor_seconds)

        self.prime_duration = QDoubleSpinBox()
        self.prime_duration.setRange(0, 10)
        self.prime_duration.setValue(settings.prime_duration_seconds)

        self.xy_speed_override_enabled = QCheckBox()
        self.xy_speed_override_enabled.setChecked(settings.xy_speed_override_enabled)

        self.xy_feedrate = QSpinBox()
        self.xy_feedrate.setRange(1, 50000)
        self.xy_feedrate.setValue(settings.xy_feedrate)
        self.xy_feedrate.setSuffix(" mm/min")

        form = QFormLayout()
        form.addRow("Auto Connect", self.auto_connect)
        form.addRow("Preferred Port", self.preferred_port)
        form.addRow("Baud Rate", self.baud_rate)
        form.addRow("Auto Home On Connect", self.auto_home)
        form.addRow("Auto Start Queue", self.auto_start_queue)
        form.addRow("Conveyor Enabled", self.conveyor_enabled)
        form.addRow("Conveyor Auto Mode", self.conveyor_auto_mode)
        form.addRow("Conveyor Mode", self.conveyor_mode)
        form.addRow("Conveyor Distance (mm)", self.conveyor_distance)
        form.addRow("Conveyor Feedrate", self.conveyor_feedrate)
        form.addRow("Conveyor Run Time (s)", self.conveyor_run_seconds)
        form.addRow("Delay After Print (s)", self.delay_after_print)
        form.addRow("Delay After Conveyor (s)", self.delay_after_conveyor)
        form.addRow("Prime Duration (s)", self.prime_duration)
        form.addRow("Override XY Speed", self.xy_speed_override_enabled)
        form.addRow("XY Feedrate", self.xy_feedrate)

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

    def build_settings(self) -> AppSettings:
        return AppSettings(
            auto_connect=self.auto_connect.isChecked(),
            preferred_port=self.preferred_port.text().strip(),
            baud_rate=self.baud_rate.value(),
            auto_home_on_connect=self.auto_home.isChecked(),
            auto_start_queue=self.auto_start_queue.isChecked(),
            conveyor_enabled=self.conveyor_enabled.isChecked(),
            conveyor_auto_mode=self.conveyor_auto_mode.isChecked(),
            conveyor_mode=self.conveyor_mode.currentText(),
            conveyor_distance_mm=self.conveyor_distance.value(),
            conveyor_feedrate=self.conveyor_feedrate.value(),
            conveyor_run_seconds=self.conveyor_run_seconds.value(),
            delay_after_print_seconds=self.delay_after_print.value(),
            delay_after_conveyor_seconds=self.delay_after_conveyor.value(),
            prime_duration_seconds=self.prime_duration.value(),
            xy_speed_override_enabled=self.xy_speed_override_enabled.isChecked(),
            xy_feedrate=self.xy_feedrate.value(),
        )