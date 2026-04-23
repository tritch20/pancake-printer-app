from __future__ import annotations

import json
from pathlib import Path

from models.settings import AppSettings


class SettingsManager:
    def __init__(self, settings_file: Path) -> None:
        self.settings_file = settings_file

    def load(self) -> AppSettings:
        if not self.settings_file.exists():
            settings = AppSettings()
            self.save(settings)
            return settings

        with self.settings_file.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return AppSettings.from_dict(data)

    def save(self, settings: AppSettings) -> None:
        self.settings_file.parent.mkdir(parents=True, exist_ok=True)
        with self.settings_file.open("w", encoding="utf-8") as f:
            json.dump(settings.to_dict(), f, indent=2)