from enum import Enum

class LocationKind(str, Enum):
    """Supported location kinds (must match the CHECK in schema.sql)."""
    REPUBLIC   = "republic"
    REGION     = "region"
    SETTLEMENT = "settlement"
    OBJECT     = "object"
    MOVING     = "moving"
    LIMINAL    = "liminal"