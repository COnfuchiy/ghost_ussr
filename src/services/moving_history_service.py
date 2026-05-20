"""Service for recording and querying movement history."""

from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Any, List, Optional, Tuple

from ..db.sqlite import Database
from ..models.moving_history import MovingHistory
from ..models.locations import Location
from ..services.locations_validator import LocationValidator

class MovingHistoryService:
    """Service for recording and querying movement history."""

    def __init__(self, db: Database):
        self.db = db
        self._location_validator = LocationValidator(db)

    # ------------------------------------------------------------------
    # record_position
    # ------------------------------------------------------------------
    def record_position(
        self,
        location_id: int,
        lat: float,
        lon: float,
        in_world_ts: Optional[str] = None,
        near_location_id: Optional[int] = None,
        note: Optional[str] = None,
        source_event_id: Optional[str] = None,
    ) -> int:
        """
        Validate coordinates, insert a row into moving_history,
        update the location's current lat/lon, and return the new row id.
        Raises ValueError on invalid coordinates.
        """
        # 1. Validate coordinates
        errors = self._location_validator.validate_coordinates(lat, lon)
        if errors:
            raise ValueError("Invalid coordinates: " + "; ".join(errors))

        # 2. Insert into moving_history
        history = MovingHistory(
            location_id=location_id,
            lat=lat,
            lon=lon,
            recorded_ts=datetime.now(timezone.utc).isoformat(),  
            in_world_ts=in_world_ts,
            near_location_id=near_location_id,
            note=note,
            source_event_id=source_event_id,
        )
        self.db.insert_one(history)

        # 3. Update the master location record with the new position
        location = self.db.find_one(Location, {"id": location_id})
        if location is not None:
            location.lat = lat
            location.lon = lon
            self.db.update_one(location)

        return history.id 

    # ------------------------------------------------------------------
    # get_movement_history
    # ------------------------------------------------------------------
    def get_movement_history(
        self,
        location_id: int,
        limit: int = 100,
    ) -> List[MovingHistory]:
        return self.db.find_all(MovingHistory,{"location_id":location_id}, limit=limit)