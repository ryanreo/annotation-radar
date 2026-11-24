from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Job:
    source: str
    source_id: str
    title: str
    company: str = ""
    location: str = ""
    description: str = ""
    url: str = ""
    apply_url: str = ""
    listing_url: str = ""
    posted_at: str = ""
    salary: str = ""
    work_mode: str = ""
    countries: list[str] = field(default_factory=list)
    regions: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    category: str = ""
    relevance: int = 0
    kenya_score: int = 0
    kenya_label: str = ""
    kenya_reason: str = ""
    first_seen: str = ""
    last_seen: str = ""
    is_new: int = 0
    id: str = ""
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data.pop("raw", None)
        return data

    def public_text(self) -> str:
        return " ".join(
            part
            for part in (
                self.title,
                self.company,
                self.location,
                self.description,
                " ".join(self.tags),
            )
            if part
        )


@dataclass
class SourceMeta:
    name: str
    kind: str
    url: str
    description: str
    enabled: bool = True
