from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Protocol



"""Simple Interfasese for future DataBroker implementations"""


@dataclass(frozen=True)
class DumpResult:
    path: str

class CarParser(Protocol):
    async def parse(self, url: str) -> dict:
        ...

class DataBroker(ABC):
    @abstractmethod
    def dump(self) -> DumpResult:
        raise NotImplementedError

    def dumb(self) -> DumpResult:
        return self.dump()

    @abstractmethod
    def load_new(self, dump_path: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def create_new_db(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def remove_old(self, older_than_days: int) -> int:
        """Delete old records from main DB. Returns deleted rows count."""
        raise NotImplementedError

    @abstractmethod
    async def create_new_record(self, parser: CarParser, url: str) -> None:
        raise NotImplementedError