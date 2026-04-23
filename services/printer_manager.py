from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Optional, TYPE_CHECKING

from PySide6.QtCore import QObject, QThread, Signal

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

from models.settings import AppSettings

if TYPE_CHECKING:
    import serial


class PrintWorker(QThread):
    progress = Signal(int)
    finished_success = Signal()
    failed = Signal(str)
    log = Signal(str)

    def __init__(self, gcode_path: Path, settings: AppSettings, printer: "PrinterManager") -> None:
        super().__init__()
        self.gcode_path = gcode_path
        self.settings = settings
        self.printer = printer
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    def run(self) -> None:
        try:
            if not self.gcode_path.exists():
                raise FileNotFoundError(f"G-code file not found: {self.gcode_path}")

            lines = self.gcode_path.read_text(encoding="utf-8", errors="ignore").splitlines()
            total = max(len(lines), 1)

            self.log.emit(f"Starting job: {self.gcode_path.name}")
            self.printer.prepare_for_job()

            sent_count = 0
            for index, raw_line in enumerate(lines, start=1):
                if self._cancel_requested:
                    self.log.emit("Job cancelled.")
                    self.printer.set_state("Cancelled")
                    return

                line = raw_line.strip()

                if not line or line.startswith(";"):
                    self.progress.emit(int(index / total * 100))
                    continue

                line = self.printer.apply_xy_speed_override(line)
                self.printer.send_gcode(line)
                sent_count += 1
                self.progress.emit(int(index / total * 100))

            self.printer.finish_job_sequence()
            self.log.emit(f"Finished job. Sent {sent_count} G-code lines.")
            self.finished_success.emit()

        except Exception as e:
            self.failed.emit(str(e))


class ConveyorWorker(QThread):
    log = Signal(str)
    running_changed = Signal(bool)

    def __init__(self, printer: "PrinterManager", step_mm: float) -> None:
        super().__init__()
        self.printer = printer
        self.step_mm = step_mm
        self._stop_requested = False

    def stop(self) -> None:
        self._stop_requested = True

    def run(self) -> None:
        try:
            signed_step = -abs(self.step_mm)

            self.running_changed.emit(True)
            self.log.emit(
                f"Manual conveyor running: E{signed_step:.4f} @ F{self.printer.settings.conveyor_feedrate:.3f}"
            )

            # Setup once
            self.printer.send_gcode("M302 S0", timeout=5.0)
            self.printer.send_gcode("M83", timeout=5.0)
            self.printer.send_gcode("G92 E0", timeout=5.0)

            while not self._stop_requested:
                self.printer.send_gcode(
                    f"G1 E{signed_step:.4f} F{self.printer.settings.conveyor_feedrate:.3f}",
                    timeout=15.0,
                )
                time.sleep(0.02)

            self.printer.send_gcode("M400", timeout=15.0)
            self.printer.send_gcode("G92 E0", timeout=5.0)
            self.printer.send_gcode("M302 P0", timeout=5.0)

            self.log.emit("Manual conveyor stopped.")

        except Exception as e:
            self.log.emit(f"Conveyor worker error: {e}")

        finally:
            self.running_changed.emit(False)


class PrinterManager(QObject):
    connection_changed = Signal(bool)
    homed_changed = Signal(bool)
    state_changed = Signal(str)
    progress_changed = Signal(int)
    log_message = Signal(str)
    emergency_state_changed = Signal(bool)
    job_finished = Signal()
    conveyor_state_changed = Signal(bool)

    def __init__(self, settings: AppSettings) -> None:
        super().__init__()
        self.settings = settings
        self.connected = False
        self.homed = False
        self.emergency_stopped = False
        self.current_state = "Disconnected"
        self.serial_connection: Optional["serial.Serial"] = None
        self.worker: Optional[PrintWorker] = None
        self.conveyor_worker: Optional[ConveyorWorker] = None
        self.conveyor_running = False
        self.serial_lock = threading.Lock()

    def available_ports(self) -> list[str]:
        if serial is None:
            return []
        return [p.device for p in serial.tools.list_ports.comports()]

    def auto_connect(self) -> bool:
        ports = self.available_ports()

        if not ports:
            self.log_message.emit("No COM ports found.")
            return False

        self.log_message.emit(f"Available ports: {ports}")

        if self.settings.preferred_port and self.settings.preferred_port in ports:
            self.log_message.emit(f"Trying preferred port: {self.settings.preferred_port}")
            return self.connect(self.settings.preferred_port)

        self.log_message.emit("No preferred printer port set. Auto-connect skipped.")
        return False

    def connect(self, port: str) -> bool:
        if serial is None:
            self.log_message.emit("pyserial not installed.")
            return False

        try:
            self.serial_connection = serial.Serial(
                port=port,
                baudrate=self.settings.baud_rate,
                timeout=1,
                write_timeout=1,
            )

            time.sleep(2.0)

            try:
                self.serial_connection.reset_input_buffer()
                self.serial_connection.reset_output_buffer()
            except Exception:
                pass

            self.settings.preferred_port = port
            self.connected = True
            self.connection_changed.emit(True)
            self.set_state(f"Connected: {port}")
            self.log_message.emit(f"Connected to {port}")

            self.send_gcode("M302 S0", timeout=5.0)

            if self.settings.auto_home_on_connect:
                try:
                    self.home_machine()
                except Exception as e:
                    self.log_message.emit(f"Auto-home failed: {e}")
                    self.log_message.emit("Connection is still active. You can press Home again manually.")

            return True

        except Exception as e:
            self.log_message.emit(f"Failed to connect: {e}")
            self.connected = False
            self.connection_changed.emit(False)
            self.serial_connection = None
            return False

    def disconnect(self) -> None:
        try:
            if self.conveyor_running:
                self.stop_conveyor()

            if self.serial_connection is not None:
                self.serial_connection.close()
        except Exception:
            pass

        self.serial_connection = None
        self.connected = False
        self.homed = False
        self.conveyor_running = False
        self.connection_changed.emit(False)
        self.homed_changed.emit(False)
        self.conveyor_state_changed.emit(False)
        self.set_state("Disconnected")
        self.log_message.emit("Disconnected.")

    def set_state(self, state: str) -> None:
        self.current_state = state
        self.state_changed.emit(state)

    def home_machine(self) -> None:
        if not self.connected:
            raise RuntimeError("Cannot home: printer not connected.")

        self.set_state("Homing")
        self.log_message.emit("Homing machine...")
        self.send_gcode("G28", timeout=45.0)
        self.send_gcode("M400", timeout=15.0)
        self.homed = True
        self.homed_changed.emit(True)
        self.set_state("Idle")
        self.log_message.emit("Machine homed.")

    def prepare_for_job(self) -> None:
        if not self.connected:
            raise RuntimeError("Printer is not connected.")
        if not self.homed:
            raise RuntimeError("Machine is not homed.")
        self.set_state("Printing")

    def finish_job_sequence(self) -> None:
        self.stop_pump()
        time.sleep(self.settings.delay_after_print_seconds)

        if self.settings.conveyor_enabled and self.settings.conveyor_auto_mode:
            self.run_post_print_conveyor()
            time.sleep(self.settings.delay_after_conveyor_seconds)

        self.set_state("Idle")
        self.progress_changed.emit(0)
        self.log_message.emit("Job completed.")

    def run_post_print_conveyor(self) -> None:
        self.log_message.emit("Running post-print conveyor movement...")
        self.send_gcode("M302 S0", timeout=5.0)
        self.send_gcode("M83", timeout=5.0)
        self.send_gcode("G92 E0", timeout=5.0)
        self.send_gcode(
            f"G1 E-{abs(self.settings.conveyor_distance_mm):.4f} F{self.settings.conveyor_feedrate:.3f}",
            timeout=30.0,
        )
        self.send_gcode("M400", timeout=15.0)
        self.send_gcode("G92 E0", timeout=5.0)
        self.send_gcode("M302 P0", timeout=5.0)

    def manual_conveyor_step(self) -> None:
        self.send_gcode("M302 S0", timeout=5.0)
        self.send_gcode("M83", timeout=5.0)
        self.send_gcode("G92 E0", timeout=5.0)
        self.send_gcode(
            f"G1 E-{abs(self.settings.conveyor_distance_mm):.4f} F{self.settings.conveyor_feedrate:.3f}",
            timeout=30.0,
        )
        self.send_gcode("M400", timeout=15.0)
        self.send_gcode("G92 E0", timeout=5.0)
        self.send_gcode("M302 P0", timeout=5.0)
        self.log_message.emit("Manual conveyor move executed.")

    def toggle_conveyor_manual(self) -> None:
        if self.conveyor_running:
            self.stop_conveyor()
        else:
            self.start_conveyor_continuous()

    def start_conveyor_continuous(self) -> None:
        if self.conveyor_running:
            return

        if not self.connected:
            self.log_message.emit("Cannot start conveyor: printer not connected.")
            return

        if self.current_state == "Printing":
            self.log_message.emit("Cannot start conveyor while printing.")
            return

        step_mm = .25

        self.conveyor_worker = ConveyorWorker(self, step_mm=step_mm)
        self.conveyor_worker.log.connect(self.log_message.emit)
        self.conveyor_worker.running_changed.connect(self._on_conveyor_running_changed)
        self.conveyor_worker.finished.connect(self._on_conveyor_worker_finished)
        self.conveyor_worker.start()

        self.log_message.emit("Conveyor ON requested.")

    def stop_conveyor(self) -> None:
        if not self.conveyor_running:
            self.log_message.emit("Conveyor already OFF.")
            return

        if self.conveyor_worker is not None:
            self.conveyor_worker.stop()

        self.log_message.emit("Conveyor OFF requested.")

    def _on_conveyor_running_changed(self, running: bool) -> None:
        self.conveyor_running = running
        self.conveyor_state_changed.emit(running)

    def _on_conveyor_worker_finished(self) -> None:
        self.conveyor_worker = None
        self.conveyor_running = False
        self.conveyor_state_changed.emit(False)
        self.log_message.emit("Conveyor worker finished.")

    def start_print(self, gcode_path: Path) -> None:
        if self.emergency_stopped:
            self.log_message.emit("Cannot start print: emergency stop is active.")
            return

        if self.worker and self.worker.isRunning():
            self.log_message.emit("A print is already running.")
            return

        self.worker = PrintWorker(gcode_path, self.settings, self)
        self.worker.progress.connect(self.progress_changed.emit)
        self.worker.finished_success.connect(self._on_print_finished)
        self.worker.failed.connect(self._on_print_failed)
        self.worker.log.connect(self.log_message.emit)
        self.worker.start()

    def _on_print_finished(self) -> None:
        self.set_state("Idle")
        self.log_message.emit("Print finished successfully.")
        self.job_finished.emit()

    def _on_print_failed(self, message: str) -> None:
        self.set_state("Error")
        self.log_message.emit(f"Print failed: {message}")

    def cancel_print(self) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.cancel()

        self.stop_pump()
        self.set_state("Cancelled")
        self.log_message.emit("Print cancel requested.")

    def pause_print(self) -> None:
        self.set_state("Paused")
        self.log_message.emit("Pause pressed. Add firmware-specific pause logic if needed.")

    def resume_print(self) -> None:
        self.set_state("Printing")
        self.log_message.emit("Resume pressed. Add firmware-specific resume logic if needed.")

    def emergency_stop(self) -> None:
        self.emergency_stopped = True

        try:
            if self.serial_connection and self.serial_connection.is_open:
                self.serial_connection.write(b"M112\n")
                self.serial_connection.flush()
        except Exception:
            pass

        try:
            self.stop_pump()
        except Exception:
            pass

        try:
            if self.conveyor_running:
                self.stop_conveyor()
        except Exception:
            pass

        self.cancel_print()
        self.set_state("EMERGENCY STOP")
        self.emergency_state_changed.emit(True)
        self.log_message.emit("Emergency stop activated.")

    def clear_emergency_stop(self) -> None:
        self.emergency_stopped = False
        self.emergency_state_changed.emit(False)
        self.homed = False
        self.homed_changed.emit(False)
        self.set_state("Idle" if self.connected else "Disconnected")
        self.log_message.emit("Emergency stop cleared. Re-home required.")

    def send_gcode(self, line: str, wait_for_ok: bool = True, timeout: float = 10.0) -> None:
        if not self.serial_connection or not self.serial_connection.is_open:
            raise RuntimeError("Serial connection is not open.")

        clean_line = line.strip()
        if not clean_line:
            return

        with self.serial_lock:
            self.log_message.emit(f"> {clean_line}")

            command = (clean_line + "\n").encode("utf-8")
            self.serial_connection.write(command)
            self.serial_connection.flush()

            if not wait_for_ok:
                return

            start_time = time.time()
            while time.time() - start_time < timeout:
                response = self.serial_connection.readline().decode("utf-8", errors="ignore").strip()

                if not response:
                    continue

                self.log_message.emit(f"< {response}")

                lower = response.lower()
                if lower == "ok" or lower.startswith("ok "):
                    return

                if "error" in lower:
                    raise RuntimeError(f"Printer error after '{clean_line}': {response}")

                if "busy" in lower:
                    continue

            raise TimeoutError(f"Timed out waiting for ok after: {clean_line}")

    def start_pump(self) -> None:
        self.send_gcode("M106 S255", timeout=5.0)
        self.log_message.emit("Pump ON")

    def stop_pump(self) -> None:
        self.send_gcode("M107", timeout=5.0)
        self.log_message.emit("Pump OFF")

    def prime_pump(self) -> None:
        self.start_pump()
        time.sleep(self.settings.prime_duration_seconds)
        self.stop_pump()
        self.log_message.emit("Pump primed.")

    def apply_xy_speed_override(self, line: str) -> str:
        if not self.settings.xy_speed_override_enabled:
            return line

        stripped = line.strip()
        if not stripped:
            return line

        upper = stripped.upper()
        if not (upper.startswith("G0") or upper.startswith("G1")):
            return line

        has_xy = ("X" in upper) or ("Y" in upper)
        if not has_xy:
            return line

        parts = stripped.split()
        filtered_parts = [p for p in parts if not p.upper().startswith("F")]
        filtered_parts.append(f"F{self.settings.xy_feedrate}")
        return " ".join(filtered_parts)