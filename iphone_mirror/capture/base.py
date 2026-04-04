"""Abstract base classes for capture sources and outputs."""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from types import TracebackType

import numpy as np


class CaptureSource(ABC):
    """Abstract base for frame capture sources (USB, WiFi, etc.)."""

    @abstractmethod
    def __enter__(self) -> "CaptureSource":
        ...

    @abstractmethod
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        ...

    @abstractmethod
    def frames(self) -> Iterator[np.ndarray]:
        """Yield BGR frames as numpy arrays."""
        ...


class Output(ABC):
    """Abstract base for frame output destinations."""

    @abstractmethod
    def __enter__(self) -> "Output":
        ...

    @abstractmethod
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        ...

    @abstractmethod
    def send(self, frame: np.ndarray) -> bool:
        """Send a BGR frame. Return False to signal stop."""
        ...
