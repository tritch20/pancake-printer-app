from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from typing import List

from models.design import Design


class DesignLibrary:
    def __init__(self, designs_root: Path) -> None:
        self.designs_root = designs_root
        self.library_file = designs_root / "library.json"
        self.designs_root.mkdir(parents=True, exist_ok=True)

    def load_designs(self) -> List[Design]:
        if not self.library_file.exists():
            self._save_designs([])
            return []

        with self.library_file.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return [Design.from_dict(item) for item in data]

    def _save_designs(self, designs: List[Design]) -> None:
        with self.library_file.open("w", encoding="utf-8") as f:
            json.dump([d.to_dict() for d in designs], f, indent=2)

    def add_design(self, name: str, image_source: Path, gcode_source: Path, estimated_time_seconds: int) -> Design:
        design_id = uuid.uuid4().hex[:10]
        design_folder = self.designs_root / design_id
        design_folder.mkdir(parents=True, exist_ok=True)

        image_dest = design_folder / image_source.name
        gcode_dest = design_folder / gcode_source.name

        shutil.copy2(image_source, image_dest)
        shutil.copy2(gcode_source, gcode_dest)

        design = Design(
            id=design_id,
            name=name,
            image_path=str(image_dest),
            gcode_path=str(gcode_dest),
            estimated_time_seconds=estimated_time_seconds,
        )

        designs = self.load_designs()
        designs.append(design)
        self._save_designs(designs)
        return design

    def delete_design(self, design_id: str) -> None:
        designs = self.load_designs()
        design_to_delete = next((d for d in designs if d.id == design_id), None)

        if design_to_delete is None:
            return

        design_folder = Path(design_to_delete.image_path).parent

        remaining = [d for d in designs if d.id != design_id]
        self._save_designs(remaining)

        if design_folder.exists() and design_folder.is_dir():
            shutil.rmtree(design_folder, ignore_errors=True)