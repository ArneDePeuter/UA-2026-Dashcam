from abc import ABC, abstractmethod
from typing import Optional
import asyncio
import threading


class Worker(ABC):
    @abstractmethod
    def start(self) -> None:
        ...


class SyncWorker(Worker, ABC):
    @abstractmethod
    def stop(self) -> None:
        ...


class AsyncWorker(Worker, ABC):
    @abstractmethod
    async def stop(self) -> None:
        ...


class ThreadWorker(SyncWorker, ABC):
    def __init__(self, *, name: str) -> None:
        self._name = name
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_guarded,
            name=self._name,
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None

    @property
    def stopping(self) -> bool:
        return self._stop_event.is_set()

    def _run_guarded(self) -> None:
        try:
            self.run()
        finally:
            self.cleanup()

    @abstractmethod
    def run(self) -> None:
        ...

    def cleanup(self) -> None:
        pass


class TaskWorker(AsyncWorker, ABC):
    def __init__(self) -> None:
        self._task: Optional[asyncio.Task[None]] = None
        self._stop_event = asyncio.Event()

    def start(self) -> None:
        if self._task is not None and not self._task.done():
            return

        self._stop_event.clear()
        self._task = asyncio.create_task(self._run_guarded())

    async def stop(self) -> None:
        self._stop_event.set()

        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    @property
    def stopping(self) -> bool:
        return self._stop_event.is_set()

    async def _run_guarded(self) -> None:
        try:
            await self.run()
        finally:
            await self.cleanup()

    @abstractmethod
    async def run(self) -> None:
        ...

    async def cleanup(self) -> None:
        pass
