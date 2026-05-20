from __future__ import annotations

import math
import sqlite3

from ..db.sqlite import Database
from ..enums.location_kind_enum import LocationKind
from ..models.locations import Location
from ..services.locations_validator import LocationValidator


class GeoStore:
    """Convenience wrapper providing CRUD / search helpers for the USSR-style schema."""

    def __init__(self, db: Database):
        self.db = db
        self.validator = LocationValidator(db)

    # --------------------------------------------------------------------- #
    # CRUD & lookup methods
    # --------------------------------------------------------------------- #

    def add_location(self, loc: Location) -> int:
        """Validate and insert a new location. Returns the new primary key."""
        errors = self.validator.validate_location(loc)
        if errors:
            raise ValueError(errors)

        loc.id = self.db.insert_one(loc)
        return loc.id

    def get_location(self, location_id: int) -> Location | None:
        return self.db.find_one(Location, {"id": location_id})
        
    def get_locations(self, ids: list[int]) -> list[Location]:
        if not ids:
            return []
        return self.db.find_all(Location, {"id": ids})
        
    def update_location(self, loc: Location) -> None:
        if loc.id is None:
            raise ValueError("Cannot update location without id.")

        existing = self.get_location(loc.id)
        if existing is None:
            raise ValueError(f"Location with id {loc.id} does not exist.")

        errors = self.validator.validate_location(loc)
        if errors:
            raise ValueError(errors)

        self.db.update_one(loc)

    def delete_location(self, loc: Location) -> None:
        self.db.delete_one(loc)

    def find_locations_by_name(
        self,
        name: str,
        kind: LocationKind | None = None,
        limit: int = 100
    ) -> list[Location]:
        filters = {"name":name}

        if kind is not None:
            filters["kind"] = kind.value

        return self.db.find_all(Location,filters, limit=limit)
        
    def list_children(
        self, parent_id: int, 
        kind: LocationKind | None = None,
        limit: int = 100
    ) -> list[Location]:
        filters = {"id":parent_id}

        if kind is not None:
            filters["kind"] = kind.value

        return self.db.find_all(Location,filters, limit=limit)

    def list_ancestors(self, location_id: int,  limit: int = 100) -> list[Location]:
        ancestors: list[Location] = []
        current_id = location_id
        visited = set()
        for _ in range(20):
            if len(ancestors) > limit:
                break

            if current_id is None or current_id in visited:
                break
            visited.add(current_id)

            loc = self.get_location(current_id)
            if loc is None:
                break
            
            if loc.parent_id is not None:
                parent = self.get_location(loc.parent_id)
                if parent is not None:
                    ancestors.append(parent)
                    current_id = parent.id
                else:
                    break
            else:
                break
        return ancestors

    def list_descendants(self, root_id: int, max_depth: int = 10,  limit: int = 100) -> list[Location]:
        descendants: list[Location] = []
        frontier = [root_id]
        visited = {root_id}

        for _ in range(max_depth):
            if len(descendants) > limit:
                break
            if not frontier:
                break
            parentsLocs = self.db.find_all(Location, {"parent_id": frontier})
            next_frontier: list[int] = []
            for loc in parentsLocs:
                if loc.id not in visited:
                    visited.add(loc.id)
                    descendants.append(loc)
                    next_frontier.append(loc.id)
            frontier = next_frontier

        return descendants

    def list_by_kind(
        self, kind: LocationKind, only_canonical: bool = True,  limit: int = 100
    ) -> list[Location]:
        filters = {"kind":kind.value}

        if only_canonical:
            filters["is_canonical"] = 1
        return self.db.find_all(Location,filters, limit=limit)
        

    def is_within(self, child_id: int, ancestor_id: int) -> bool:
        ancestors = self.list_ancestors(child_id)
        return any(a.id == ancestor_id for a in ancestors)

    def find_in_bbox(
        self,
        bbox: tuple[float, float, float, float],
        kinds: list[LocationKind] | None = None,\
        limit: int = 100
    ) -> list[Location]:
        min_lat, max_lat, min_lon, max_lon = bbox
        query = """lat IS NOT NULL AND lon IS NOT NULL AND lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?"""
        params: list = [min_lat, max_lat, min_lon, max_lon]

        if kinds is not None:
            placeholders = ",".join("?" for _ in kinds)
            query += f" AND kind IN ({placeholders})"
            params.extend(k.value for k in kinds)

        return self.db.find_all_by_raw_where(Location, query, params,limit=limit)

    def find_nearby(
        self,
        lat: float,
        lon: float,
        radius_km: float,
        kinds: list[LocationKind] | None = None,
        limit: int = 100
    ) -> list[tuple[Location, float]]:
        delta = radius_km / 111.0
        rough = self.find_in_bbox(
            (lat - delta, lat + delta, lon - delta, lon + delta),
            kinds=kinds,
            limit=limit
        )

        results: list[tuple[Location, float]] = []
        for loc in rough:
            if loc.lat is None or loc.lon is None:
                continue
            dist = self._haversine(lat, lon, loc.lat, loc.lon)
            if dist <= radius_km:
                results.append((loc, dist))

        results.sort(key=lambda x: x[1])
        return results

    @staticmethod
    def _haversine(
        lat1: float, lon1: float, lat2: float, lon2: float
    ) -> float:
        """Return distance in km between two (lat, lon) points."""
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(math.radians(lat1))
            * math.cos(math.radians(lat2))
            * math.sin(dlon / 2) ** 2
        )
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))