from __future__ import annotations

from ..models import SourceMeta
from . import aitrainer, arbeitnow, freehire, himalayas, jobicy, remoteok, remotive, techstars

SOURCES: dict[str, tuple[SourceMeta, object]] = {
    aitrainer.META.name: (aitrainer.META, aitrainer.fetch),
    freehire.META.name: (freehire.META, freehire.fetch),
    techstars.META.name: (techstars.META, techstars.fetch),
    remotive.META.name: (remotive.META, remotive.fetch),
    remoteok.META.name: (remoteok.META, remoteok.fetch),
    jobicy.META.name: (jobicy.META, jobicy.fetch),
    himalayas.META.name: (himalayas.META, himalayas.fetch),
    arbeitnow.META.name: (arbeitnow.META, arbeitnow.fetch),
}


def source_names() -> list[str]:
    return list(SOURCES)


def source_meta() -> list[SourceMeta]:
    return [meta for meta, _ in SOURCES.values()]
