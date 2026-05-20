from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from ..enums.location_kind_enum import LocationKind

# --------------------------------------------------------------------------- #
# Dataclass representing a row from the `rumors` table
# --------------------------------------------------------------------------- #
@dataclass
class Rumor:
    __tablename__: str = "rumors"
    id: int | None = None
    name: str = ""
    suspected_kind: LocationKind | None = None
    suspected_parent_id: int | None = None
    suspected_lat: float | None = None
    suspected_lon: float | None = None
    mention_count: int = 1
    first_mention_event_id: str | None = None
    last_mention_event_id: str | None = None
    first_mention_at: str | None = None
    last_mention_at: str | None = None
    promoted_to_location_id: int | None = None
    notes: str | None = None

    # --------------------------------------------------------------------- #
    # Class methods & helpers
    # --------------------------------------------------------------------- #
    @classmethod
    def from_row(cls, row: sqlite3.Row) -> Rumor:
        """Instantiate a Rumor from a sqlite3.Row."""
        return cls(
            id=row["id"],
            name=row["name"],
            suspected_kind=LocationKind(row["suspected_kind"])
            if row["suspected_kind"] is not None
            else None,
            suspected_parent_id=row["suspected_parent_id"],
            suspected_lat=row["suspected_lat"],
            suspected_lon=row["suspected_lon"],
            mention_count=row["mention_count"],
            first_mention_event_id=row["first_mention_event_id"],
            last_mention_event_id=row["last_mention_event_id"],
            first_mention_at=row["first_mention_at"],
            last_mention_at=row["last_mention_at"],
            promoted_to_location_id=row["promoted_to_location_id"],
            notes=row["notes"],
        )

    def to_db_dict(self) -> dict:
        """Serialize for INSERT/UPDATE (excluding `id`)."""
        return {
            "name": self.name,
            "suspected_kind": self.suspected_kind.value if self.suspected_kind else None,
            "suspected_parent_id": self.suspected_parent_id,
            "suspected_lat": self.suspected_lat,
            "suspected_lon": self.suspected_lon,
            "mention_count": self.mention_count,
            "first_mention_event_id": self.first_mention_event_id,
            "last_mention_event_id": self.last_mention_event_id,
            "first_mention_at": self.first_mention_at,
            "last_mention_at": self.last_mention_at,
            "promoted_to_location_id": self.promoted_to_location_id,
            "notes": self.notes,
        }

    def is_promoted(self) -> bool:
        """Return True if the rumor has been promoted to a location."""
        return self.promoted_to_location_id is not None