from __future__ import annotations

import datetime
from typing import Optional, Type
from ..db.sqlite import Database
from ..models.rumor import Rumor
from ..models.locations import Location
from ..enums.location_kind_enum import LocationKind

class RumorService:
    def __init__(self, db: Database):
        self.db = db

    def add_or_bump_rumor(
        self,
        name: str,
        event_id: str | None = None,
        suspected_kind: LocationKind | None = None,
        suspected_parent_id: int | None = None,
        suspected_lat: float | None = None,
        suspected_lon: float | None = None,
    ) -> int:
        """Adds new rumor or bumps existing one by name (case-insensitive)."""
        # Search for existing rumor (case-insensitive)
        existing = self.find_rumor_by_name(name)
        now = datetime.datetime.now().isoformat()

        if existing:
            # Update existing rumor
            existing.mention_count += 1
            existing.last_mention_event_id = event_id
            existing.last_mention_at = now
            self.db.update_one(existing)
            return existing.id
        else:
            # Create new rumor
            new_rumor = Rumor(
                name=name,
                suspected_kind=suspected_kind,
                suspected_parent_id=suspected_parent_id,
                suspected_lat=suspected_lat,
                suspected_lon=suspected_lon,
                mention_count=1,
                first_mention_event_id=event_id,
                last_mention_event_id=event_id,
                first_mention_at=now,
                last_mention_at=now,
            )
            self.db.insert_one(new_rumor)
            return new_rumor.id

    def get_rumor(self, rumor_id: int) -> Rumor | None:
        """Retrieves a rumor by its ID."""
        return self.db.find_one(Rumor, {"id": rumor_id})

    def find_rumor_by_name(self, name: str) -> Rumor | None:
        """Finds rumor by name (case-insensitive)."""
        return self.db.find_one_by_raw_where(
            Rumor,
            "LOWER(name) = LOWER(?)",
            [name]
        )

    def list_rumors(
        self, 
        min_mentions: int = 1, 
        only_unpromoted: bool = True,
        limit: int = 100
    ) -> list[Rumor]:
        """Lists rumors with optional filters."""
        filters = {"mention_count": min_mentions}
        
        if only_unpromoted:
            filters["promoted_to_location_id"] = None
            
        return self.db.find_all(Rumor, filters, limit=limit)

    def promote_rumor(
        self,
        rumor_id: int,
        override_parent_id: int | None = None,
        override_kind: LocationKind | None = None,
        override_coords: tuple[float, float] | None = None,
    ) -> int:
        """Promotes rumor to location and returns new location ID."""
        rumor = self.get_rumor(rumor_id)
        if not rumor:
            raise ValueError(f"Rumor with ID {rumor_id} not found")
            
        if rumor.is_promoted():
            raise ValueError(f"Rumor {rumor_id} is already promoted")

        # Use override values or fall back to suspected values
        kind = override_kind or rumor.suspected_kind
        parent_id = override_parent_id or rumor.suspected_parent_id
        
        lat, lon = override_coords or (rumor.suspected_lat, rumor.suspected_lon)
        
        if not kind:
            raise ValueError("Cannot promote rumor without location kind")
            
        if lat is None or lon is None:
            raise ValueError("Cannot promote rumor without coordinates")

        # Create new location
        new_location = Location(
            kind=kind,
            name=rumor.name,
            parent_id=parent_id,
            lat=lat,
            lon=lon,
            is_canonical=False,
        )
        
        # Add to database
        self.db.insert_one(new_location)
        
        # Update rumor promotion status
        rumor.promoted_to_location_id = new_location.id
        self.db.update_one(rumor)
        
        return new_location.id

    def try_auto_promote_rumor(
        self, 
        rumor_id: int, 
        threshold: int = 3
    ) -> int | None:
        """Auto-promotes rumor if conditions are met."""
        rumor = self.get_rumor(rumor_id)
        if not rumor:
            return None
            
        # Check promotion conditions
        if (rumor.mention_count < threshold or 
            rumor.suspected_kind not in {LocationKind.SETTLEMENT, LocationKind.OBJECT, LocationKind.LIMINAL}):
            return None
            
        # Skip manual promotion types
        if rumor.suspected_kind in {LocationKind.REPUBLIC, LocationKind.REGION}:
            return None
            
        return self.promote_rumor(rumor_id)