from __future__ import annotations

from collections import deque
from typing import Deque, List, Optional

from PySide6.QtCore import QObject, Signal

from models.design import Design


class QueueManager(QObject):
    queue_updated = Signal()
    current_job_changed = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._queue: Deque[Design] = deque()
        self._current_job: Optional[Design] = None

    def add_to_queue(self, design: Design) -> None:
        self._queue.append(design)
        self.queue_updated.emit()

    def remove_at(self, index: int) -> None:
        items = list(self._queue)
        if 0 <= index < len(items):
            items.pop(index)
            self._queue = deque(items)
            self.queue_updated.emit()

    def move_up(self, index: int) -> None:
        items = list(self._queue)
        if 0 < index < len(items):
            items[index - 1], items[index] = items[index], items[index - 1]
            self._queue = deque(items)
            self.queue_updated.emit()

    def move_down(self, index: int) -> None:
        items = list(self._queue)
        if 0 <= index < len(items) - 1:
            items[index + 1], items[index] = items[index], items[index + 1]
            self._queue = deque(items)
            self.queue_updated.emit()

    def clear(self) -> None:
        self._queue.clear()
        self.queue_updated.emit()

    def pop_next(self) -> Optional[Design]:
        if not self._queue:
            return None
        self._current_job = self._queue.popleft()
        self.current_job_changed.emit(self._current_job)
        self.queue_updated.emit()
        return self._current_job

    def set_current_job_complete(self) -> None:
        self._current_job = None
        self.current_job_changed.emit(None)

    def get_queue(self) -> List[Design]:
        return list(self._queue)

    def current_job(self) -> Optional[Design]:
        return self._current_job

    def has_pending(self) -> bool:
        return len(self._queue) > 0