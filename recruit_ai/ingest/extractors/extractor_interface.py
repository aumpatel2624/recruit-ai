"""The adapter both extraction backends implement."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..resume_sections import Sections, split


@dataclass
class Document:
    file: str
    text: str
    sections: Sections

    @classmethod
    def of(cls, file, text):
        return cls(file, text, split(text))


class Extractor(ABC):
    name = ""

    @abstractmethod
    def extract(self, document, emit=lambda *args, **kwargs: None):
        """Return a Profile. `emit` takes trace events: emit(step, message, **data)."""
