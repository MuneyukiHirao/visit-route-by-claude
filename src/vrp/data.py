"""Data generation for VRP: branch and targets within Cebu polygon."""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple, Any

from .geo import point_in_polygon, haversine, offset_point

# Simplified Cebu Island polygon (lon, lat pairs)
CEBU_POLYGON: List[Tuple[float, float]] = [
    (123.30, 11.25),
    (123.35, 11.20),
    (123.40, 11.00),
    (123.50, 10.80),
    (123.60, 10.50),
    (123.70, 10.30),
    (123.85, 10.00),
    (123.95, 9.80),
    (124.00, 9.60),
    (123.95, 9.45),
    (123.85, 9.50),
    (123.75, 9.70),
    (123.65, 9.90),
    (123.55, 10.10),
    (123.50, 10.30),
    (123.45, 10.50),
    (123.40, 10.70),
    (123.35, 10.90),
    (123.30, 11.10),
    (123.30, 11.25),
]

# Bounding box for Cebu
CEBU_MIN_LON = 123.30
CEBU_MAX_LON = 124.00
CEBU_MIN_LAT = 9.45
CEBU_MAX_LAT = 11.25

# Center of Cebu (approximate)
CEBU_CENTER_LAT = 10.35
CEBU_CENTER_LON = 123.65


def is_in_cebu(lat: float, lon: float) -> bool:
    """Check if a point is within the Cebu polygon."""
    return point_in_polygon(lat, lon, CEBU_POLYGON)


def default_dates(start_date: Optional[datetime] = None) -> List[str]:
    """
    Generate 5 weekdays starting from start_date (or today).
    Skips weekends.

    Args:
        start_date: Starting date (defaults to today)

    Returns:
        List of date strings in YYYY-MM-DD format
    """
    if start_date is None:
        start_date = datetime.now()
    elif isinstance(start_date, str):
        start_date = datetime.strptime(start_date, "%Y-%m-%d")

    dates = []
    current = start_date

    while len(dates) < 5:
        # Skip weekends (5 = Saturday, 6 = Sunday)
        if current.weekday() < 5:
            dates.append(current.strftime("%Y-%m-%d"))
        current += timedelta(days=1)

    return dates


def generate_branch(seed: Optional[int] = None) -> Dict[str, Any]:
    """
    Generate a branch (depot) location within Cebu polygon.

    Args:
        seed: Random seed for reproducibility

    Returns:
        Dict with id, lat, lon
    """
    if seed is not None:
        random.seed(seed)

    for _ in range(100):
        lat = random.uniform(CEBU_MIN_LAT, CEBU_MAX_LAT)
        lon = random.uniform(CEBU_MIN_LON, CEBU_MAX_LON)
        if is_in_cebu(lat, lon):
            return {
                "id": "branch",
                "lat": round(lat, 6),
                "lon": round(lon, 6),
            }

    # Fallback to center if no valid point found
    return {
        "id": "branch",
        "lat": CEBU_CENTER_LAT,
        "lon": CEBU_CENTER_LON,
    }


def generate_targets(
    seed: Optional[int] = None,
    n: int = 100,
    center: Optional[Tuple[float, float]] = None,
    cluster_radius_km: Optional[float] = None,
    dates: Optional[List[str]] = None,
    approx_per_day: int = 10,
    time_windows_per_day: int = 2,
    branch: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Generate target locations within Cebu polygon.

    Args:
        seed: Random seed for reproducibility
        n: Number of targets to generate
        center: (lat, lon) for cluster center
        cluster_radius_km: Radius in km for clustering
        dates: List of date strings for time windows
        approx_per_day: Approximate targets per day block
        time_windows_per_day: Number of targets with time windows per day
        branch: Branch location to cluster targets around

    Returns:
        List of target dicts with id, lat, lon, stay_minutes, required, time_window, datetime_window
    """
    if seed is not None:
        random.seed(seed)

    if dates is None:
        dates = default_dates()

    # If branch provided and no center specified, cluster around branch
    if branch and not center:
        center = (branch["lat"], branch["lon"])
        # Default radius: 30km to spread targets around branch
        if not cluster_radius_km:
            cluster_radius_km = 30.0

    targets = []
    existing_coords = set()

    for i in range(n):
        # Generate unique coordinate
        lat, lon = None, None

        for _ in range(20):
            if center and cluster_radius_km:
                # Generate within cluster with wider spread
                bearing = random.uniform(0, 360)
                # Use sqrt distribution for more even spread across area
                dist = cluster_radius_km * (random.random() ** 0.5)
                lat, lon = offset_point(center[0], center[1], dist, bearing)
            else:
                # Generate within full Cebu polygon
                lat = random.uniform(CEBU_MIN_LAT, CEBU_MAX_LAT)
                lon = random.uniform(CEBU_MIN_LON, CEBU_MAX_LON)

            lat = round(lat, 6)
            lon = round(lon, 6)

            coord_key = (lat, lon)
            if coord_key not in existing_coords and is_in_cebu(lat, lon):
                existing_coords.add(coord_key)
                break
        else:
            # Fallback: use slightly offset center with wider range
            base_lat = center[0] if center else CEBU_CENTER_LAT
            base_lon = center[1] if center else CEBU_CENTER_LON
            lat = base_lat + random.uniform(-0.2, 0.2)
            lon = base_lon + random.uniform(-0.2, 0.2)

        stay_minutes = random.randint(30, 90)
        required = random.random() < 0.3  # 30% required

        target = {
            "id": f"T{i + 1:03d}",
            "lat": lat,
            "lon": lon,
            "stay_minutes": stay_minutes,
            "required": required,
            "time_window": None,
            "datetime_window": None,
        }
        targets.append(target)

    # Assign time windows to targets
    _assign_time_windows(targets, dates, approx_per_day, time_windows_per_day)

    return targets


def _assign_time_windows(
    targets: List[Dict],
    dates: List[str],
    approx_per_day: int,
    time_windows_per_day: int,
) -> None:
    """
    Assign time windows to a subset of targets.

    Divides targets into day blocks and assigns time_windows_per_day
    targets in each block with time windows.
    """
    n = len(targets)
    num_days = len(dates)

    # Create day blocks
    block_size = approx_per_day
    blocks = []
    for i in range(0, n, block_size):
        blocks.append(targets[i:i + block_size])

    # Assign time windows per block
    for block_idx, block in enumerate(blocks):
        date_idx = block_idx % num_days
        date_str = dates[date_idx]

        # Select random targets for time windows
        tw_count = min(time_windows_per_day, len(block))
        tw_targets = random.sample(block, tw_count)

        for target in tw_targets:
            # Generate time window within 8:00-19:00
            # Window duration: 1-3 hours
            duration_hours = random.randint(1, 3)
            duration_minutes = duration_hours * 60

            # Start time: 8:00 (480 min) to (19:00 - duration)
            earliest_start = 8 * 60  # 480
            latest_start = 19 * 60 - duration_minutes

            if latest_start < earliest_start:
                latest_start = earliest_start

            start_minutes = random.randint(earliest_start, latest_start)
            end_minutes = start_minutes + duration_minutes

            start_hour = start_minutes // 60
            start_min = start_minutes % 60
            end_hour = end_minutes // 60
            end_min = end_minutes % 60

            target["time_window"] = [start_minutes, end_minutes]
            target["datetime_window"] = {
                "date": date_str,
                "start": f"{start_hour:02d}:{start_min:02d}",
                "end": f"{end_hour:02d}:{end_min:02d}",
            }
