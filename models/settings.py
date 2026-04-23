from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict


@dataclass
class AppSettings:
    auto_connect: bool = True
    preferred_port: str = ""
    baud_rate: int = 115200
    auto_home_on_connect: bool = True

    auto_start_queue: bool = False

    conveyor_enabled: bool = True
    conveyor_auto_mode: bool = True
    conveyor_mode: str = "distance"  # distance or time
    conveyor_distance_mm: float = 120.0
    conveyor_feedrate: int = 800
    conveyor_run_seconds: float = 2.0
    delay_after_print_seconds: float = 0.25
    delay_after_conveyor_seconds: float = 0.25

    prime_duration_seconds: float = 1.0

    safe_x: float = 0.0
    safe_y: float = 0.0

    xy_speed_override_enabled: bool = False
    xy_feedrate: int = 3000  # mm/min

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AppSettings":
        return cls(**data)