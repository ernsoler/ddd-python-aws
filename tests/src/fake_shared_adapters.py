from typing import List, Dict, Any, Type
from src.shared.adapters import event_publisher


class FakeEventBridgePublisher(
    event_publisher.EventBridgePublisher, event_publisher.EventPublisher
):
    """Captures published events in memory for test assertions."""

    def __init__(self) -> None:
        super().__init__()
        self.events_published: List[Dict[str, Any]] = []

    def publish(self, events: List[event_publisher.E]) -> None:
        super().publish(events=events)

    def _put_events(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        self.events_published.extend(events)
        return {"FailedEntryCount": 0, "Entries": []}

    def is_event_type_was_published(self, event_type: Type[event_publisher.E]) -> bool:
        return any(
            e["DetailType"] == event_type.__name__ for e in self.events_published
        )
