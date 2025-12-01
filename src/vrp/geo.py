"""Geographic utilities: Haversine distance, point-in-polygon."""

import math
from typing import List, Tuple

EARTH_RADIUS_KM = 6371.0


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points on Earth.

    Args:
        lat1, lon1: Latitude and longitude of first point (degrees)
        lat2, lon2: Latitude and longitude of second point (degrees)

    Returns:
        Distance in kilometers
    """
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return EARTH_RADIUS_KM * c


def point_in_polygon(lat: float, lon: float, polygon: List[Tuple[float, float]]) -> bool:
    """
    Check if a point is inside a polygon using ray casting algorithm.

    Args:
        lat: Latitude of the point
        lon: Longitude of the point
        polygon: List of (lon, lat) tuples forming the polygon

    Returns:
        True if point is inside the polygon
    """
    n = len(polygon)
    inside = False

    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]  # lon, lat
        xj, yj = polygon[j]  # lon, lat

        if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / (yj - yi) + xi):
            inside = not inside
        j = i

    return inside


def distance_to_time_minutes(distance_km: float, speed_kmph: float) -> int:
    """
    Convert distance to travel time in minutes.

    Args:
        distance_km: Distance in kilometers
        speed_kmph: Speed in km/h

    Returns:
        Travel time in minutes (rounded up)
    """
    if speed_kmph <= 0:
        return 0
    hours = distance_km / speed_kmph
    return math.ceil(hours * 60)


def offset_point(lat: float, lon: float, distance_km: float, bearing_deg: float) -> Tuple[float, float]:
    """
    Calculate a new point at a given distance and bearing from start point.

    Args:
        lat, lon: Starting point coordinates
        distance_km: Distance to move
        bearing_deg: Bearing in degrees (0 = north, 90 = east)

    Returns:
        Tuple of (new_lat, new_lon)
    """
    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)
    bearing_rad = math.radians(bearing_deg)

    angular_dist = distance_km / EARTH_RADIUS_KM

    new_lat = math.asin(
        math.sin(lat_rad) * math.cos(angular_dist) +
        math.cos(lat_rad) * math.sin(angular_dist) * math.cos(bearing_rad)
    )

    new_lon = lon_rad + math.atan2(
        math.sin(bearing_rad) * math.sin(angular_dist) * math.cos(lat_rad),
        math.cos(angular_dist) - math.sin(lat_rad) * math.sin(new_lat)
    )

    return math.degrees(new_lat), math.degrees(new_lon)
