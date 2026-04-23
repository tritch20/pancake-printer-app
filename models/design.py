from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict


@dataclass
class Design:
    id: str
    name: str
    image_path: str
    gcode_path: str
    estimated_time_seconds: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Design":
        return cls(
            id=data["id"],
            name=data["name"],
            image_path=data["image_path"],
            gcode_path=data["gcode_path"],
            estimated_time_seconds=data.get("estimated_time_seconds", 0),
        )

    @property
    def image_file(self) -> Path:
        return Path(self.image_path)

    @property
    def gcode_file(self) -> Path:
        return Path(self.gcode_path)