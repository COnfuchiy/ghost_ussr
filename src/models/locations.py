from __future__ import annotations

import sqlite3
from ..enums.location_kind_enum import LocationKind
from dataclasses import dataclass,field

@dataclass
class Location:
    __tablename__: str = "locations"
    id: int | None = None  # None for unsaved objects
    kind: LocationKind | None = None
    name: str = ""
    name_alt: list[str] = field(default_factory=list)  # stored as JSON in name_alt_json
    parent_id: int | None = None
    lat: float | None = None
    lon: float | None = None
    bbox_min_lat: float | None = None
    bbox_max_lat: float | None = None
    bbox_min_lon: float | None = None
    bbox_max_lon: float | None = None
    is_canonical: bool = True
    population: int | None = None
    notes: str | None = None
    tags: list[str] = field(default_factory=list)  # stored as JSON in tags_json
    created_at: str | None = None
    updated_at: str | None = None

    @property
    def bbox(self) -> tuple | None:
        """Returns bbox as (min_lat, max_lat, min_lon, max_lon) tuple or None."""
        if self.bbox_min_lat is None:
            return None
        return (
            self.bbox_min_lat,
            self.bbox_max_lat,
            self.bbox_min_lon,
            self.bbox_max_lon,
        )

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> Location:
        return cls(
            id=row["id"],
            kind=LocationKind(row["kind"]),
            name=row["name"],
            name_alt=row["name_alt_json"],
            parent_id=row["parent_id"],
            lat=row["lat"],
            lon=row["lon"],
            bbox_min_lat=row["bbox_min_lat"],
            bbox_max_lat=row["bbox_max_lat"],
            bbox_min_lon=row["bbox_min_lon"],
            bbox_max_lon=row["bbox_max_lon"],
            is_canonical=bool(row["is_canonical"]),
            population=row["population"],
            tags=row["tags_json"],
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def to_db_dict(self) -> dict:
        """Convert location to dict for database operations."""
        return {
            "id": self.id,
            "kind": self.kind.value if self.kind else None,
            "name": self.name,
            "name_alt_json": ",".join(self.name_alt) if self.name_alt else None,
            "parent_id": self.parent_id,
            "lat": self.lat,
            "lon": self.lon,
            "bbox_min_lat": self.bbox_min_lat,
            "bbox_max_lat": self.bbox_max_lat,
            "bbox_min_lon": self.bbox_min_lon,
            "bbox_max_lon": self.bbox_max_lon,
            "is_canonical": self.is_canonical,
            "population": self.population,
            "tags_json": ",".join(self.tags) if self.tags else None,
            "notes": self.notes,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }