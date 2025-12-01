"""Report generation utilities for VRP solutions."""

from typing import Dict, Any, List


def generate_report(plan: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate a summary report from a VRP plan.

    Args:
        plan: VRP solution with schedules

    Returns:
        Report with totals and per-driver summaries
    """
    schedules = plan.get("schedules", [])

    total_visits = 0
    total_travel_minutes = 0
    total_unassigned = 0
    driver_stats: Dict[str, Dict[str, int]] = {}

    for day_schedule in schedules:
        routes = day_schedule.get("routes", [])
        unassigned = day_schedule.get("unassigned", [])
        total_unassigned += len(unassigned)

        for route in routes:
            driver_id = route.get("driver_id", "unknown")
            stops = route.get("stops", [])
            travel = route.get("travel_minutes", 0) + route.get("return_travel_minutes", 0)

            if driver_id not in driver_stats:
                driver_stats[driver_id] = {
                    "visits": 0,
                    "travel_minutes": 0,
                    "days_worked": 0,
                }

            driver_stats[driver_id]["visits"] += len(stops)
            driver_stats[driver_id]["travel_minutes"] += travel
            if stops:
                driver_stats[driver_id]["days_worked"] += 1

            total_visits += len(stops)
            total_travel_minutes += travel

    return {
        "total_visits": total_visits,
        "total_travel_minutes": total_travel_minutes,
        "total_unassigned": total_unassigned,
        "days_planned": len(schedules),
        "driver_stats": driver_stats,
    }


def format_time(minutes: int) -> str:
    """
    Format minutes as HH:MM string.

    Args:
        minutes: Minutes from midnight

    Returns:
        Formatted time string
    """
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"


def format_duration(minutes: int) -> str:
    """
    Format duration in minutes as human-readable string.

    Args:
        minutes: Duration in minutes

    Returns:
        Formatted duration string (e.g., "2h 30m")
    """
    if minutes < 60:
        return f"{minutes}m"
    hours = minutes // 60
    mins = minutes % 60
    if mins == 0:
        return f"{hours}h"
    return f"{hours}h {mins}m"
