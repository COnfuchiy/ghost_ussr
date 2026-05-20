from __future__ import annotations

import sqlite3
from dataclasses import dataclass

# ---------------------------------------------------------- #
# Dataclass representing a row from the `moving_history` table
# ---------------------------------------------------------- #
@dataclass
class MovingHistory:
    __tablename__: str = "moving_history"
    id: int | None = None
    location_id: int = 0
    lat: float = 0.0
    lon: float = 0.0
    recorded_ts: str = ""
    in_world_ts: str | None = None
    near_location_id: int | None = None
    note: str | None = None
    source_event_id: str | None = None

    # --------------------- #
    # Class methods & helpers
    # --------------------- #
    @classmethod
    def from_row(cls, row: sqlite3.Row) -> MovingHistory:
        """Instantiate a MovingHistory from a sqlite3.Row."""
        return cls(
            id=row["id"],
            location_id=row["location_id"],
            lat=row["lat"],
            lon=row["lon"],
            recorded_ts=row["recorded_ts"],
            in_world_ts=row["in_world_ts"],
            near_location_id=row["near_location_id"],
            note=row["note"],
            source_event_id=row["source_event_id"],
        )

    def to_db_dict(self) -> dict:
        """Serialize for INSERT/UPDATE (exclude id)."""
        return {
            "location_id": self.location_id,
            "lat": self.lat,
            "lon": self.lon,
            "recorded_ts": self.recorded_ts,
            "in_world_ts": self.in_world_ts,
            "near_location_id": self.near_location_id,
            "note": self.note,
            "source_event_id": self.source_event_id,
        }