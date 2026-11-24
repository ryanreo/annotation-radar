from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Iterable

TAXONOMY_ORDER: tuple[str, ...] = ("video", "image", "audio", "text", "3d", "multimodal")

DEFAULT_TAXONOMY: list[dict[str, str]] = [
    {"id": "video", "label": "Video", "note": "Frame-by-frame, tracking, action/event labeling, VLA."},
    {"id": "image", "label": "Image", "note": "Boxes, polygons, segmentation, keypoints, OCR."},
    {"id": "audio", "label": "Audio", "note": "Transcription, diarization, speech, sound events."},
    {"id": "text", "label": "Text", "note": "NER, classification, ranking, RLHF, moderation."},
    {"id": "3d", "label": "3D / LiDAR", "note": "Point clouds, cuboids, 3D tracking, sensor fusion."},
    {"id": "multimodal", "label": "Multimodal", "note": "Video+text, audio+text, sensor fusion, agent traces."},
]


class ShortlistError(ValueError):
    """Raised when the curated shortlist file is malformed or incomplete."""


@dataclass(frozen=True)
class ShortlistSite:
    rank: int
    name: str
    url: str
    apply_url: str
    type: str
    kenya: str
    pay: str
    quality: int
    annotation_types: tuple[str, ...]
    why: str
    coverage_note: str
    kenya_note: str
    evidence: str
    caveat: str = ""

    @property
    def coverage_count(self) -> int:
        return len(self.annotation_types)

    def covers(self, type_id: str) -> bool:
        return type_id in self.annotation_types

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "name": self.name,
            "url": self.url,
            "apply_url": self.apply_url,
            "type": self.type,
            "kenya": self.kenya,
            "pay": self.pay,
            "quality": self.quality,
            "annotation_types": list(self.annotation_types),
            "coverage_count": self.coverage_count,
            "why": self.why,
            "coverage_note": self.coverage_note,
            "kenya_note": self.kenya_note,
            "evidence": self.evidence,
            "caveat": self.caveat,
        }


@dataclass
class Shortlist:
    title: str
    generated_at: str
    criteria: str
    taxonomy: list[dict[str, str]]
    sites: list[ShortlistSite]

    @property
    def type_ids(self) -> tuple[str, ...]:
        return tuple(item["id"] for item in self.taxonomy)

    def select(self, limit: int = 10, types: Iterable[str] | None = None) -> list[ShortlistSite]:
        wanted = tuple(types or ())
        if wanted:
            candidates = [site for site in self.sites if all(site.covers(item) for item in wanted)]
        else:
            candidates = list(self.sites)
        return sorted(candidates, key=lambda site: (-site.quality, site.rank))[:limit]

    def coverage(self, sites: list[ShortlistSite] | None = None) -> dict[str, list[str]]:
        selected = sites if sites is not None else self.sites
        return {
            type_id: [site.name for site in selected if site.covers(type_id)]
            for type_id in self.type_ids
        }

    def missing_types(self, sites: list[ShortlistSite] | None = None) -> list[str]:
        coverage = self.coverage(sites)
        return [type_id for type_id in self.type_ids if not coverage[type_id]]

    def to_dict(self, sites: list[ShortlistSite] | None = None) -> dict[str, Any]:
        selected = sites if sites is not None else self.sites
        coverage = self.coverage(selected)
        return {
            "title": self.title,
            "generated_at": self.generated_at,
            "criteria": self.criteria,
            "taxonomy": self.taxonomy,
            "coverage": {
                type_id: {"count": len(names), "sites": names}
                for type_id, names in coverage.items()
            },
            "sites": [site.to_dict() for site in selected],
        }


def _require_text(value: Any, field: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise ShortlistError(f"shortlist field '{field}' is empty")
    return text


def _load_site(raw: dict[str, Any], valid_types: set[str]) -> ShortlistSite:
    if not isinstance(raw, dict):
        raise ShortlistError("each shortlist site must be an object")
    annotation_types = raw.get("annotation_types") or []
    if isinstance(annotation_types, str):
        annotation_types = [annotation_types]
    clean_types: list[str] = []
    for item in annotation_types:
        type_id = str(item).strip().lower()
        if type_id not in valid_types:
            raise ShortlistError(f"{raw.get('name', '?')}: unknown annotation type '{type_id}'")
        if type_id not in clean_types:
            clean_types.append(type_id)
    if len(clean_types) < 4:
        raise ShortlistError(f"{raw.get('name', '?')}: needs at least four annotation types")

    quality = int(raw.get("quality", 0))
    if not 0 <= quality <= 100:
        raise ShortlistError(f"{raw.get('name', '?')}: quality must be 0–100")

    url = _require_text(raw.get("url"), "url")
    apply_url = str(raw.get("apply_url") or url).strip()
    if not url.startswith(("http://", "https://")):
        raise ShortlistError(f"{raw.get('name', '?')}: url must start with http")

    return ShortlistSite(
        rank=int(raw.get("rank", 0)),
        name=_require_text(raw.get("name"), "name"),
        url=url,
        apply_url=apply_url,
        type=_require_text(raw.get("type"), "type"),
        kenya=_require_text(raw.get("kenya"), "kenya"),
        pay=_require_text(raw.get("pay"), "pay"),
        quality=quality,
        annotation_types=tuple(clean_types),
        why=_require_text(raw.get("why"), "why"),
        coverage_note=_require_text(raw.get("coverage_note"), "coverage_note"),
        kenya_note=_require_text(raw.get("kenya_note"), "kenya_note"),
        evidence=_require_text(raw.get("evidence"), "evidence"),
        caveat=str(raw.get("caveat") or "").strip(),
    )


def load_shortlist(path: str) -> Shortlist:
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise ShortlistError(f"could not read shortlist {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ShortlistError("shortlist root must be an object")

    taxonomy = data.get("taxonomy") or DEFAULT_TAXONOMY
    if not isinstance(taxonomy, list):
        raise ShortlistError("taxonomy must be a list")
    cleaned_taxonomy: list[dict[str, str]] = []
    for item in taxonomy:
        if not isinstance(item, dict):
            raise ShortlistError("each taxonomy item must be an object")
        type_id = str(item.get("id") or "").strip().lower()
        if type_id not in TAXONOMY_ORDER:
            raise ShortlistError(f"unknown taxonomy id '{type_id}'")
        cleaned_taxonomy.append(
            {
                "id": type_id,
                "label": str(item.get("label") or type_id),
                "note": str(item.get("note") or ""),
            }
        )
    ordered = sorted(cleaned_taxonomy, key=lambda item: TAXONOMY_ORDER.index(item["id"]))
    valid_types = {item["id"] for item in ordered}

    raw_sites = data.get("sites") or []
    if not isinstance(raw_sites, list) or not raw_sites:
        raise ShortlistError("shortlist needs at least one site")
    sites = [_load_site(item, valid_types) for item in raw_sites]
    if len({site.name for site in sites}) != len(sites):
        raise ShortlistError("shortlist site names must be unique")
    covered = {type_id for site in sites for type_id in site.annotation_types}
    missing = [type_id for type_id in ordered if type_id["id"] not in covered]
    if missing:
        raise ShortlistError(
            "shortlist does not cover every annotation type: " + ", ".join(item["id"] for item in missing)
        )

    return Shortlist(
        title=str(data.get("title") or "High-quality annotation shortlist"),
        generated_at=str(data.get("generated_at") or ""),
        criteria=str(data.get("criteria") or ""),
        taxonomy=ordered,
        sites=sorted(sites, key=lambda site: (site.rank, -site.quality)),
    )


def type_labels(taxonomy: list[dict[str, str]]) -> dict[str, str]:
    return {item["id"]: item["label"] for item in taxonomy}
