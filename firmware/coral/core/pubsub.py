from abc import ABC, abstractmethod
from collections import defaultdict
from typing import Generic, TypeVar, cast, Dict, List, Type, Set
import asyncio
import logging

from .events import Event


E = TypeVar("E", bound=Event)


logger = logging.getLogger(__name__)


class AsyncSubscriber(ABC, Generic[E]):
    @abstractmethod
    async def handle(self, event: E) -> None:
        ...


class SyncSubscriber(ABC, Generic[E]):
    @abstractmethod
    def handle(self, event: E) -> None:
        ...


class Publisher(ABC):
    @abstractmethod
    def publish(self, event: Event) -> None:
        ...


class EventBus(Publisher):
    def __init__(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop
        self._sync_subscribers: Dict[Type[Event], List[SyncSubscriber[Event]]] = defaultdict(list)
        self._async_subscribers: Dict[Type[Event], List[AsyncSubscriber[Event]]] = defaultdict(list)
        self._tasks: Set[asyncio.Task[None]] = set()

    def subscribe_sync(self, event_type: Type[E], subscriber: SyncSubscriber[E]) -> None:
        self._sync_subscribers[event_type].append(cast(SyncSubscriber[Event], subscriber))

    def subscribe_async(self, event_type: Type[E], subscriber: AsyncSubscriber[E]) -> None:
        self._async_subscribers[event_type].append(cast(AsyncSubscriber[Event], subscriber))

    def unsubscribe_sync(self, event_type: Type[E], subscriber: SyncSubscriber[E]) -> None:
        subscribers = self._sync_subscribers.get(event_type)
        if not subscribers:
            return
        try:
            subscribers.remove(cast(SyncSubscriber[Event], subscriber))
        except ValueError:
            pass

    def unsubscribe_async(self, event_type: Type[E], subscriber: AsyncSubscriber[E]) -> None:
        subscribers = self._async_subscribers.get(event_type)
        if not subscribers:
            return
        try:
            subscribers.remove(cast(AsyncSubscriber[Event], subscriber))
        except ValueError:
            pass

    def publish(self, event: Event) -> None:
        self._loop.call_soon_threadsafe(self._publish_on_loop, event)

    def _publish_on_loop(self, event: Event) -> None:
        event_types = type(event).mro()

        for event_type in event_types:
            if not issubclass(event_type, Event):
                continue

            for subscriber in self._sync_subscribers.get(event_type, []):
                task = asyncio.create_task(self._safe_handle_sync(subscriber, event))
                self._tasks.add(task)
                task.add_done_callback(self._tasks.discard)

            for subscriber in self._async_subscribers.get(event_type, []):
                task = asyncio.create_task(self._safe_handle_async(subscriber, event))
                self._tasks.add(task)
                task.add_done_callback(self._tasks.discard)

    async def shutdown(self) -> None:
        if not self._tasks:
            return

        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()

        await asyncio.gather(*tasks, return_exceptions=True)
        self._tasks.clear()

    async def _safe_handle_sync(
        self,
        subscriber: SyncSubscriber[Event],
        event: Event,
    ) -> None:
        try:
            await self._loop.run_in_executor(None, subscriber.handle, event)
        except Exception as exc:
            logger.error(f"Sync subscriber failed: {exc!r}")

    async def _safe_handle_async(
        self,
        subscriber: AsyncSubscriber[Event],
        event: Event,
    ) -> None:
        try:
            await subscriber.handle(event)
        except Exception as exc:
            logger.error(f"Async subscriber failed: {exc!r}")
