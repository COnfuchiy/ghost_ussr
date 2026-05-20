from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Optional

from ..models.status_history import StatusHistory
from ..enums.status_code_enum import StatusCode
from ..db.sqlite import Database


class StatusHistoryService:
    """Service for managing location status history.

    Relies on an existing SQLite connection.
    All modifications are performed atomically per method call.
    """

    def __init__(self, db: Database):
        self.db = db

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_status(
        self,
        location_id: int,
        status: StatusCode,
        reason: Optional[str] = None,
        in_world_ts: Optional[str] = None,
        source_event_id: Optional[str] = None,
    ) -> int:
        """Close the currently open status period and create a new one.

        * Closes the current open record (``valid_to_ts IS NULL``) by
          setting ``valid_to_ts`` to the current timestamp.
        * Inserts a fresh record with ``valid_from_ts`` set to now.
        * Optionally propagates *in_world_ts* into both the closed
          record's ``in_world_to`` and the new record's ``in_world_from``.
        * Returns the ``id`` of the newly inserted row.
        """
        now: str = datetime.now(timezone.utc).isoformat()

        last_status: StatusHistory = self._db.find_one(
                StatusHistory,
                filters={"location_id": location_id},
                order_by="valid_from_ts",
                order_directiion=False
            )
        
        if last_status and last_status.valid_to_ts is None:
            last_status.valid_to_ts = now
            if in_world_ts is not None:
                last_status.in_world_to = in_world_ts
            self.db.update_one(last_status)

        new_record = StatusHistory(
            location_id=location_id,
            status=status,
            valid_from_ts=now,
            in_world_from=in_world_ts,
            reason=reason,
            source_event_id=source_event_id,
        )

        new_record = self.db.insert_one(new_record)
        return new_record.id

    def get_current_status(self, location_id: int) -> Optional[StatusCode]:
        """Return the currently active status for *location_id*.

        Returns ``None`` if there is no open period (status never set).
        """

        status_history: StatusHistory = self.db.find_one_by_raw_where(
            StatusHistory,
            "location_id = ? AND valid_to_ts IS NULL",
            (location_id,)
        )

        if status_history is None:
            return None
        return status_history.status

    def get_status_history(self, location_id: int, limit: int = 100) -> list[StatusHistory]:
        """Return all status records for *location_id* ordered by
        ``valid_from_ts`` ascending (oldest first)."""

        return self.db.find_all(
            StatusHistory,
            filters={"location_id":location_id},
            order_by="valid_from_ts",
            limit=limit
        )