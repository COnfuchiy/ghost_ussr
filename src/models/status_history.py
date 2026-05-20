from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from ..enums.status_code_enum import StatusCode

# -------------------------------------------- #
# Dataclass representing a row from the `status_history` table
# -------------------------------------------- #
@dataclass
class StatusHistory:
    __tablename__: str = "location_status_history"
    id: int | None = None
    location_id: int = 0
    status: StatusCode | None = None
    valid_from_ts: str = ""
    valid_to_ts: str | None = None
    in_world_from: str | None = None
    in_world_to: str | None = None
    reason: str | None = None
    source_event_id: str | None = None
    created_at: str | None = None

    # -------------------------------------------- #
    # Class methods & helpers
    # -------------------------------------------- #
    @classmethod
    def from_row(cls, row: sqlite3.Row) -> StatusHistory:
        """Instantiate from a sqlite3.Row."""
        return cls(
            id=row["id"],
            location_id=row["location_id"],
            status=StatusCode(row["status"]) if row["status"] is not None else None,
            valid_from_ts=row["valid_from_ts"],
            valid_to_ts=row["valid_to_ts"],
            in_world_from=row["in_world_from"],
            in_world_to=row["in_world_to"],
            reason=row["reason"],
            source_event_id=row["source_event_id"],
            created_at=row["created_at"],
        )

    def to_db_dict(self) -> dict:
        """Serialize for INSERT/UPDATE (exclude id & created_at)."""
        return {
            "location_id": self.location_id,
            "status": self.status.value if self.status else None,
            "valid_from_ts": self.valid_from_ts,
            "valid_to_ts": self.valid_to_ts,
            "in_world_from": self.in_world_from,
            "in_world_to": self.in_world_to,
            "reason": self.reason,
            "source_event_id": self.source_event_id,
        }

    def is_open(self) -> bool:
        """Return True if the status period has not yet closed."""
        return self.valid_to_ts is None