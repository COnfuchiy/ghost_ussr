from __future__ import annotations

import sqlite3
from ..enums.location_kind_enum import LocationKind
from ..models.locations import Location
from ..db.sqlite import Database


class LocationValidator:
    """Validates Location objects against schema and business rules."""

    def __init__(self, db: Database):
        self.db = db

    def _validate_coords(self, lat: float | None, lon: float | None) -> list[str]:
        """Check that lat ∈ [-90, 90] and lon ∈ [-180, 180]."""
        errors: list[str] = []
        if lat is not None and not (-90 <= lat <= 90):
            errors.append(f"lat out of range: {lat}")
        if lon is not None and not (-180 <= lon <= 180):
            errors.append(f"lon out of range: {lon}")
        return errors

    def _validate_bbox(self, bbox_tuple: tuple | None) -> list[str]:
        """Check min ≤ max for lat/lon and global bounds."""
        errors: list[str] = []
        if bbox_tuple is None:
            return errors
        min_lat, max_lat, min_lon, max_lon = bbox_tuple
        if not (-90 <= min_lat <= 90 and -90 <= max_lat <= 90):
            errors.append("bbox lat bounds must be within -90..90")
        if not (-180 <= min_lon <= 180 and -180 <= max_lon <= 180):
            errors.append("bbox lon bounds must be within -180..180")
        if min_lat > max_lat or min_lon > max_lon:
            errors.append("bbox min values must be <= max values")
        return errors

    def _validate_parent_exists(self, parent_id: int | None) -> list[str]:
        """If parent_id is set, verify the row exists in DB."""
        errors: list[str] = []
        if parent_id is not None:
            existing = self.db.find_one(Location, {"id": parent_id})
            if existing is None:
                errors.append(f"Parent id {parent_id} does not exist.")
        return errors

    def _validate_no_cycle(self, location_id: int | None, new_parent_id: int | None) -> list[str]:
        """Walk up the new parent chain; ensure we never encounter location_id."""
        errors: list[str] = []
        if new_parent_id is None or location_id is None:
            return errors
        current = new_parent_id
        visited = set()
        while current is not None:
            if current == location_id:
                errors.append("Reparenting would create a cycle.")
                break
            if current in visited:
                break
            visited.add(current)
            parent = self.db.find_one(Location, {"id": current})
            current = parent.parent_id if parent else None
        return errors

    def validate_location(self, loc: Location) -> list[str]:
        """Run all applicable checks and return a list of error messages."""
        errors: list[str] = []

        # Parent existence
        errors.extend(self._validate_parent_exists(loc.parent_id))

        # Cycle check (only if loc already has an id)
        if loc.id is not None and loc.parent_id is not None:
            errors.extend(self._validate_no_cycle(loc.id, loc.parent_id))

        kind = loc.kind
        if kind in {LocationKind.SETTLEMENT, LocationKind.OBJECT, LocationKind.MOVING}:
            if loc.lat is None or loc.lon is None:
                errors.append(f"{kind.value} must have lat/lon.")
            else:
                errors.extend(self._validate_coords(loc.lat, loc.lon))

        if kind in {LocationKind.REPUBLIC, LocationKind.REGION}:
            if loc.bbox is None:
                errors.append(f"{kind.value} must have bbox.")
            else:
                errors.extend(self._validate_bbox(loc.bbox))

        return errors