from abc import ABC, abstractmethod


class BaseExtension(ABC):
    @abstractmethod
    def should_handle(self, user_text: str) -> bool:
        """Return True when this extension should intercept the input."""

    @abstractmethod
    async def handle(self, user_text: str) -> str:
        """Process extension input and return a response string."""
