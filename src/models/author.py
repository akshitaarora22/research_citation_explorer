from dataclasses import dataclass


@dataclass(frozen=True)
class Author:
    name: str
    author_id: str | None = None

    def display_name(self) -> str:
        return self.name.strip() if self.name else "Unknown Author"
