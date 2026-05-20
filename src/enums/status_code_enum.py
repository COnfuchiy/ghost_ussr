from enum import Enum

class StatusCode(str, Enum):
    """Example status codes; keep in sync with status_codes table."""
    ACTIVE = "active"
    ABANDONED = "abandoned"
    DESTROYED = "destroyed"
    EVACUATED = "evacuated"
    RESTRICTED = "restricted"
    ISOLATED = "isolated"
    VANISHED = "vanished"
    NO_DATA = "silent" 