from abc import ABC, abstractmethod


class Database(ABC):
    @abstractmethod
    def write(self, measurement: str, fields: dict, tags: dict | None = None) -> None:
        ...

    @abstractmethod
    def query(self, query_str: str) -> list:
        ...

    @abstractmethod
    def close(self) -> None:
        ...
