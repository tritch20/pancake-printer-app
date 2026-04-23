from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from models.design import Design
from services.design_library import DesignLibrary
from services.printer_manager import PrinterManager
from services.queue_manager import QueueManager
from services.settings_manager import SettingsManager
from ui.add_design_dialog import AddDesignDialog
from ui.design_card import DesignCard
from ui.manual_controls_panel import ManualControlsPanel
from ui.printer_status_bar import PrinterStatusBar
from ui.queue_panel import QueuePanel
from ui.settings_dialog import SettingsDialog


class MainWindow(QMainWindow):
    def __init__(
        self,
        design_library: DesignLibrary,
        queue_manager: QueueManager,
        printer_manager: PrinterManager,
        settings_manager: SettingsManager,
    ) -> None:
        super().__init__()
        self.design_library = design_library
        self.queue_manager = queue_manager
        self.printer_manager = printer_manager
        self.settings_manager = settings_manager
        self.designs: list[Design] = []

        self.setWindowTitle("Pancake Printer")
        self.resize(1500, 900)

        self._build_ui()
        self._connect_signals()
        self.load_designs()
        self.refresh_ports()
        self._update_conveyor_button_text()

        if self.printer_manager.settings.auto_connect:
            self.printer_manager.auto_connect()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)

        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        top_bar = QHBoxLayout()
        self.title_label = QLabel("Pancake Design Library")
        self.add_button = QPushButton("Add Design")
        self.settings_button = QPushButton("Settings")
        self.start_queue_button = QPushButton("Start Queue")
        self.run_next_button = QPushButton("Run Next Print")

        top_bar.addWidget(self.title_label)
        top_bar.addStretch()
        top_bar.addWidget(self.add_button)
        top_bar.addWidget(self.settings_button)
        top_bar.addWidget(self.start_queue_button)
        top_bar.addWidget(self.run_next_button)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.grid_layout = QGridLayout(self.scroll_content)
        self.grid_layout.setSpacing(16)
        self.scroll_area.setWidget(self.scroll_content)

        self.queue_panel = QueuePanel()
        self.manual_controls = ManualControlsPanel()
        self.status_bar_widget = PrinterStatusBar()

        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(90)

        center_layout = QHBoxLayout()

        gallery_column = QVBoxLayout()
        gallery_column.addWidget(self.scroll_area)
        gallery_column.addWidget(self.manual_controls)
        gallery_column.addWidget(self.log_output)

        right_column = QVBoxLayout()
        right_column.addWidget(self.queue_panel)

        center_layout.addLayout(gallery_column, 1)
        center_layout.addLayout(right_column)

        main_layout.addLayout(top_bar)
        main_layout.addLayout(center_layout, 1)
        main_layout.addWidget(self.status_bar_widget)

    def _connect_signals(self) -> None:
        self.add_button.clicked.connect(self.open_add_design_dialog)
        self.settings_button.clicked.connect(self.open_settings_dialog)
        self.start_queue_button.clicked.connect(self.start_queue)
        self.run_next_button.clicked.connect(self.start_next_job)

        self.queue_panel.remove_requested.connect(self.queue_manager.remove_at)
        self.queue_panel.move_up_requested.connect(self.queue_manager.move_up)
        self.queue_panel.move_down_requested.connect(self.queue_manager.move_down)
        self.queue_panel.clear_requested.connect(self.queue_manager.clear)
        self.queue_manager.queue_updated.connect(self.refresh_queue)

        self.status_bar_widget.connect_button.clicked.connect(self._toggle_connection)
        self.status_bar_widget.refresh_ports_button.clicked.connect(self.refresh_ports)
        self.status_bar_widget.pause_button.clicked.connect(self.printer_manager.pause_print)
        self.status_bar_widget.resume_button.clicked.connect(self.printer_manager.resume_print)
        self.status_bar_widget.cancel_button.clicked.connect(self.printer_manager.cancel_print)
        self.status_bar_widget.estop_button.clicked.connect(self.printer_manager.emergency_stop)
        self.status_bar_widget.clear_estop_button.clicked.connect(self.printer_manager.clear_emergency_stop)

        self.manual_controls.pump_on_button.clicked.connect(self.printer_manager.start_pump)
        self.manual_controls.pump_off_button.clicked.connect(self.printer_manager.stop_pump)
        self.manual_controls.prime_button.clicked.connect(self.printer_manager.prime_pump)
        self.manual_controls.conveyor_button.clicked.connect(self._toggle_manual_conveyor)
        self.manual_controls.home_button.clicked.connect(self.printer_manager.home_machine)

        self.printer_manager.connection_changed.connect(self._on_connection_changed)
        self.printer_manager.homed_changed.connect(self._on_homed_changed)
        self.printer_manager.state_changed.connect(self._on_state_changed)
        self.printer_manager.progress_changed.connect(self.status_bar_widget.progress.setValue)
        self.printer_manager.log_message.connect(self._append_log)
        self.printer_manager.job_finished.connect(self._handle_job_finished)
        self.printer_manager.conveyor_state_changed.connect(self._on_conveyor_state_changed)

    def _update_conveyor_button_text(self) -> None:
        if self.printer_manager.conveyor_running:
            self.manual_controls.conveyor_button.setText("Conveyor OFF")
        else:
            self.manual_controls.conveyor_button.setText("Conveyor ON")

    def _toggle_manual_conveyor(self) -> None:
        self.printer_manager.toggle_conveyor_manual()
        self._update_conveyor_button_text()

    def _on_conveyor_state_changed(self, running: bool) -> None:
        self._update_conveyor_button_text()

    def delete_design(self, design: Design) -> None:
        reply = QMessageBox.question(
            self,
            "Delete Design",
            f"Delete '{design.name}' permanently?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if reply == QMessageBox.Yes:
            try:
                self.design_library.delete_design(design.id)
                self.load_designs()
                self._append_log(f"Deleted design: {design.name}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to delete design:\n{e}")

    def refresh_ports(self) -> None:
        ports = self.printer_manager.available_ports()
        dropdown = self.status_bar_widget.port_dropdown

        current = dropdown.currentText()
        dropdown.clear()

        if not ports:
            self._append_log("No COM ports found.")
            return

        dropdown.addItems(ports)

        preferred = self.printer_manager.settings.preferred_port
        if preferred and preferred in ports:
            dropdown.setCurrentText(preferred)
        elif current and current in ports:
            dropdown.setCurrentText(current)

        self._append_log(f"Available ports: {ports}")

    def _toggle_connection(self) -> None:
        if self.printer_manager.connected:
            self.printer_manager.disconnect()
            self._update_conveyor_button_text()
            return

        selected_port = self.status_bar_widget.port_dropdown.currentText().strip()
        if not selected_port:
            self._append_log("No COM port selected.")
            return

        self.printer_manager.settings.preferred_port = selected_port
        self.settings_manager.save(self.printer_manager.settings)

        success = self.printer_manager.connect(selected_port)
        if not success:
            self._append_log(f"Failed to connect to {selected_port}")

        self._update_conveyor_button_text()

    def _on_connection_changed(self, connected: bool) -> None:
        self.status_bar_widget.connection_label.setText("Connected" if connected else "Disconnected")
        self.status_bar_widget.connect_button.setText("Disconnect" if connected else "Connect")

    def _on_homed_changed(self, homed: bool) -> None:
        self.status_bar_widget.homed_label.setText("Homed" if homed else "Not Homed")

    def _on_state_changed(self, state: str) -> None:
        self.status_bar_widget.state_label.setText(state)

    def _append_log(self, message: str) -> None:
        self.log_output.append(message)

    def _handle_job_finished(self) -> None:
        if self.queue_manager.current_job() is not None:
            self.queue_manager.set_current_job_complete()

        if self.printer_manager.settings.auto_start_queue and self.queue_manager.has_pending():
            self._append_log("Auto-starting next queued print...")
            self.start_next_job()

    def load_designs(self) -> None:
        self.designs = self.design_library.load_designs()
        self.refresh_design_grid()

    def refresh_design_grid(self) -> None:
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        columns = 4
        for index, design in enumerate(self.designs):
            card = DesignCard(design)
            card.clicked.connect(self.queue_manager.add_to_queue)
            card.delete_requested.connect(self.delete_design)
            row = index // columns
            col = index % columns
            self.grid_layout.addWidget(card, row, col)

        self.grid_layout.setRowStretch((len(self.designs) // columns) + 1, 1)

    def refresh_queue(self) -> None:
        self.queue_panel.refresh(self.queue_manager.get_queue())

    def open_add_design_dialog(self) -> None:
        dialog = AddDesignDialog(self)
        if dialog.exec():
            values = dialog.get_values()
            try:
                if not values["name"]:
                    raise ValueError("Design name is required.")
                if not values["image_path"].exists():
                    raise FileNotFoundError("Image file not found.")
                if not values["gcode_path"].exists():
                    raise FileNotFoundError("G-code file not found.")

                self.design_library.add_design(
                    name=values["name"],
                    image_source=values["image_path"],
                    gcode_source=values["gcode_path"],
                    estimated_time_seconds=values["estimated_time_seconds"],
                )
                self.load_designs()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def open_settings_dialog(self) -> None:
        dialog = SettingsDialog(self.printer_manager.settings, self)
        if dialog.exec():
            new_settings = dialog.build_settings()
            self.printer_manager.settings = new_settings
            self.settings_manager.save(new_settings)

    def start_next_job(self) -> None:
        if self.printer_manager.current_state == "Printing":
            self._append_log("Printer already running.")
            return

        design = self.queue_manager.pop_next()
        if design is None:
            self._append_log("Queue is empty.")
            return

        self._append_log(f"Starting: {design.name}")
        self.printer_manager.start_print(design.gcode_file)

    def start_queue(self) -> None:
        if self.printer_manager.current_state == "Printing":
            self._append_log("Printer already running.")
            return

        if not self.printer_manager.settings.auto_start_queue:
            self._append_log("Auto-start queue is OFF. Use 'Run Next Print' to start each job.")
            return

        self.start_next_job()