import math
from typing import Tuple

EARTH_RADIUS_KM = 6371.0088


def validate_coordinates(lat: float, lng: float) -> Tuple[bool, str]:
    """Reject out-of-range or null-island (0,0) GPS coordinates."""
    if not (-90.0 <= lat <= 90.0):
        return False, "Latitude must be between -90 and 90 degrees."
    if not (-180.0 <= lng <= 180.0):
        return False, "Longitude must be between -180 and 180 degrees."
    if abs(lat) < 1e-6 and abs(lng) < 1e-6:
        return False, "Coordinates (0, 0) are invalid (null island); please provide GPS or select location manually."
    return True, "ok"


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute great-circle distance in kilometers between two WGS84 points."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * EARTH_RADIUS_KM * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def bounding_box(lat: float, lng: float, radius_km: float) -> Tuple[float, float, float, float]:
    """Fast lat/lng bounding box pre-filter (min_lat, max_lat, min_lng, max_lng)."""
    lat_delta = radius_km / 111.32
    cos_lat = max(0.01, math.cos(math.radians(lat)))
    lng_delta = radius_km / (111.32 * cos_lat)
    return (lat - lat_delta, lat + lat_delta, lng - lng_delta, lng + lng_delta)
