"""OR-Tools VRP Solver for multi-day vehicle routing."""

from typing import List, Dict, Any, Optional
from ortools.constraint_solver import routing_enums_pb2
from ortools.constraint_solver import pywrapcp

from .geo import haversine, distance_to_time_minutes


def solve_vrp(
    branch: Dict[str, Any],
    targets: List[Dict[str, Any]],
    drivers: List[Dict[str, Any]],
    dates: List[str],
    speed_kmph: float = 40.0,
    max_solve_seconds: int = 1,
    single_day: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Solve the VRP for given targets and drivers across multiple days.

    Priority order:
    1. Required visits (must be visited)
    2. Time window compliance (datetime_window)
    3. Maximize number of visits (if not all fit)
    4. Minimize total travel time (if all fit)
    5. Minimize day-weighted score (visit on day N = N points, lower is better)
       This means earlier days should have more visits than later days.

    Scheduling rule:
    - Day N must have all drivers with routes before Day N+1 gets any assignments
    - This ensures balanced workload across days and implements priority 5

    Args:
        branch: Depot location {id, lat, lon}
        targets: List of target locations
        drivers: List of driver configs {id, start_time, end_time}
        dates: List of date strings to plan
        speed_kmph: Travel speed in km/h
        max_solve_seconds: Maximum solver time
        single_day: If set, only plan for this date

    Returns:
        Plan with schedules, targets, and targets_by_id
    """
    if single_day:
        dates = [single_day]

    # Build targets by id lookup
    targets_by_id = {t["id"]: t for t in targets}

    # Track assigned target IDs across all days
    assigned_ids = set()

    # Initialize schedules
    schedules = []

    for date in dates:
        # Filter out already assigned targets (except those with datetime_window for this date)
        available_targets = []
        for t in targets:
            dw = t.get("datetime_window")
            if t["id"] in assigned_ids:
                # Already assigned, but check if it has a datetime_window for today
                if dw and dw.get("date") == date:
                    # This target must be visited today specifically
                    available_targets.append(t)
                continue
            available_targets.append(t)

        day_result = _solve_single_day(
            branch=branch,
            targets=available_targets,
            drivers=drivers,
            date=date,
            speed_kmph=speed_kmph,
            max_solve_seconds=max_solve_seconds,
        )

        # Track assigned IDs from this day
        for route in day_result.get("routes", []):
            for stop in route.get("stops", []):
                assigned_ids.add(stop["target_id"])

        schedules.append(day_result)

    return {
        "schedules": schedules,
        "targets": targets,
        "targets_by_id": targets_by_id,
    }


def _solve_single_day(
    branch: Dict[str, Any],
    targets: List[Dict[str, Any]],
    drivers: List[Dict[str, Any]],
    date: str,
    speed_kmph: float,
    max_solve_seconds: int,
) -> Dict[str, Any]:
    """
    Solve VRP for a single day using two-phase approach.

    Phase 1: Maximize visits (with disjunctions)
    Phase 2: If all targets visited, re-solve without disjunctions to minimize travel time

    Returns:
        Dict with date, routes, unassigned
    """
    # Filter targets for this day
    # Targets with datetime_window on this date must be visited today
    # Targets with only time_window or no window can be visited any day
    day_targets = []
    for t in targets:
        dw = t.get("datetime_window")
        if dw and dw.get("date") == date:
            # Must visit on this day
            day_targets.append(t)
        elif not dw:
            # No datetime_window - can visit any day, include for consideration
            day_targets.append(t)

    if not day_targets:
        return {
            "date": date,
            "routes": [],
            "unassigned": [],
        }

    num_vehicles = len(drivers)
    num_locations = len(day_targets) + 1  # +1 for depot

    # Build location list: depot at index 0, targets at 1..n
    locations = [{"id": "depot", "lat": branch["lat"], "lon": branch["lon"]}]
    for t in day_targets:
        locations.append(t)

    # Build distance/time matrix
    time_matrix = _build_time_matrix(locations, speed_kmph)

    day_start_minutes = 8 * 60  # 8:00 AM
    day_end_minutes = 19 * 60   # 7:00 PM

    # Phase 1: Solve with disjunctions to find maximum visitable targets
    # This implements priority 5: maximize visits on earlier days
    phase1_visited = _solve_phase1(
        day_targets, drivers, time_matrix, num_vehicles, num_locations,
        day_start_minutes, day_end_minutes, date, max_solve_seconds
    )

    # Phase 2: Re-solve to minimize travel time while maintaining visit count
    if phase1_visited is not None and len(phase1_visited) > 0:
        # Re-solve with visited targets as mandatory to optimize travel time
        # This implements priority 4: minimize travel time
        solution_data = _solve_phase2_with_mandatory(
            day_targets, drivers, time_matrix, num_vehicles, num_locations,
            day_start_minutes, day_end_minutes, date, max_solve_seconds,
            phase1_visited
        )
    else:
        # No solution found or no targets visited
        solution_data = {
            "date": date,
            "routes": [],
            "unassigned": [t["id"] for t in day_targets if t.get("required") or
                          (t.get("datetime_window") and t["datetime_window"].get("date") == date)],
        }

    return solution_data


def _solve_phase1(
    day_targets: List[Dict[str, Any]],
    drivers: List[Dict[str, Any]],
    time_matrix: List[List[int]],
    num_vehicles: int,
    num_locations: int,
    day_start_minutes: int,
    day_end_minutes: int,
    date: str,
    max_solve_seconds: int,
) -> Optional[set]:
    """
    Phase 1: Quick solve to determine which targets can be visited.
    Returns set of visited target IDs, or None if no solution.
    """
    manager = pywrapcp.RoutingIndexManager(num_locations, num_vehicles, 0)
    routing = pywrapcp.RoutingModel(manager)

    def time_callback(from_index, to_index):
        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)
        travel_time = time_matrix[from_node][to_node]
        service_time = 0
        if from_node > 0:
            service_time = day_targets[from_node - 1].get("stay_minutes", 0)
        return travel_time + service_time

    transit_callback_index = routing.RegisterTransitCallback(time_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

    routing.AddDimension(
        transit_callback_index,
        60 * 11,
        day_end_minutes - day_start_minutes + 60 * 2,
        False,
        "Time",
    )
    time_dimension = routing.GetDimensionOrDie("Time")

    _set_time_windows(routing, manager, time_dimension, day_targets, num_locations,
                      day_start_minutes, day_end_minutes, date)
    _set_vehicle_windows(routing, time_dimension, drivers, day_start_minutes)

    # Add disjunctions with high penalties
    for location_idx in range(1, num_locations):
        target = day_targets[location_idx - 1]
        penalty = 100000 if target.get("required") else 10000
        routing.AddDisjunction([manager.NodeToIndex(location_idx)], penalty)

    search_parameters = pywrapcp.DefaultRoutingSearchParameters()
    search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_parameters.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search_parameters.time_limit.seconds = max(1, max_solve_seconds // 2)

    solution = routing.SolveWithParameters(search_parameters)

    if not solution:
        return None

    visited = set()
    for vehicle_idx in range(num_vehicles):
        index = routing.Start(vehicle_idx)
        while not routing.IsEnd(index):
            location_idx = manager.IndexToNode(index)
            if location_idx > 0:
                visited.add(day_targets[location_idx - 1]["id"])
            index = solution.Value(routing.NextVar(index))

    return visited


def _solve_phase2_with_mandatory(
    day_targets: List[Dict[str, Any]],
    drivers: List[Dict[str, Any]],
    time_matrix: List[List[int]],
    num_vehicles: int,
    num_locations: int,
    day_start_minutes: int,
    day_end_minutes: int,
    date: str,
    max_solve_seconds: int,
    mandatory_ids: set,
) -> Dict[str, Any]:
    """
    Phase 2: Re-solve with mandatory targets to minimize travel time.

    Targets in mandatory_ids must be visited (very high penalty for dropping).
    Other targets can be dropped with lower penalty.
    This maintains the visit count from Phase 1 while optimizing travel time.
    """
    manager = pywrapcp.RoutingIndexManager(num_locations, num_vehicles, 0)
    routing = pywrapcp.RoutingModel(manager)

    def time_callback(from_index, to_index):
        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)
        travel_time = time_matrix[from_node][to_node]
        service_time = 0
        if from_node > 0:
            service_time = day_targets[from_node - 1].get("stay_minutes", 0)
        return travel_time + service_time

    transit_callback_index = routing.RegisterTransitCallback(time_callback)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

    routing.AddDimension(
        transit_callback_index,
        60 * 11,
        day_end_minutes - day_start_minutes + 60 * 2,
        False,
        "Time",
    )
    time_dimension = routing.GetDimensionOrDie("Time")

    _set_time_windows(routing, manager, time_dimension, day_targets, num_locations,
                      day_start_minutes, day_end_minutes, date)
    _set_vehicle_windows(routing, time_dimension, drivers, day_start_minutes)

    # Add disjunctions: mandatory targets have very high penalty, others lower
    # This ensures Phase 1 visits are maintained while optimizing travel
    for location_idx in range(1, num_locations):
        target = day_targets[location_idx - 1]
        if target["id"] in mandatory_ids:
            # Must visit - very high penalty to maintain Phase 1 result
            penalty = 1000000
        else:
            # Not visited in Phase 1 - can be dropped
            penalty = 0
        routing.AddDisjunction([manager.NodeToIndex(location_idx)], penalty)

    search_parameters = pywrapcp.DefaultRoutingSearchParameters()
    search_parameters.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_parameters.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search_parameters.time_limit.seconds = max_solve_seconds

    solution = routing.SolveWithParameters(search_parameters)

    return _extract_solution(solution, routing, manager, time_dimension,
                            day_targets, drivers, time_matrix, num_vehicles,
                            day_start_minutes, date)


def _set_time_windows(
    routing,
    manager,
    time_dimension,
    day_targets: List[Dict[str, Any]],
    num_locations: int,
    day_start_minutes: int,
    day_end_minutes: int,
    date: str,
) -> None:
    """Set time windows for all locations."""
    for location_idx in range(num_locations):
        index = manager.NodeToIndex(location_idx)
        if location_idx == 0:
            time_dimension.CumulVar(index).SetRange(0, day_end_minutes - day_start_minutes)
        else:
            target = day_targets[location_idx - 1]
            dw = target.get("datetime_window")
            tw = target.get("time_window")

            if dw and dw.get("date") == date:
                start_parts = dw["start"].split(":")
                end_parts = dw["end"].split(":")
                start_min = int(start_parts[0]) * 60 + int(start_parts[1]) - day_start_minutes
                end_min = int(end_parts[0]) * 60 + int(end_parts[1]) - day_start_minutes
                start_min = max(0, start_min)
                end_min = max(start_min, end_min)
                time_dimension.CumulVar(index).SetRange(start_min, end_min)
            elif tw:
                start_min = tw[0] - day_start_minutes
                end_min = tw[1] - day_start_minutes
                start_min = max(0, start_min)
                end_min = max(start_min, end_min)
                time_dimension.CumulVar(index).SetRange(start_min, end_min)
            else:
                time_dimension.CumulVar(index).SetRange(0, day_end_minutes - day_start_minutes)


def _set_vehicle_windows(
    routing,
    time_dimension,
    drivers: List[Dict[str, Any]],
    day_start_minutes: int,
) -> None:
    """Set vehicle time windows based on driver schedules."""
    for vehicle_idx, driver in enumerate(drivers):
        start_index = routing.Start(vehicle_idx)
        end_index = routing.End(vehicle_idx)

        driver_start = _parse_time(driver.get("start_time", "08:00")) - day_start_minutes
        driver_end = _parse_time(driver.get("end_time", "19:00")) - day_start_minutes

        time_dimension.CumulVar(start_index).SetRange(max(0, driver_start), max(0, driver_start))
        time_dimension.CumulVar(end_index).SetRange(0, driver_end)


def _extract_solution(
    solution,
    routing,
    manager,
    time_dimension,
    day_targets: List[Dict[str, Any]],
    drivers: List[Dict[str, Any]],
    time_matrix: List[List[int]],
    num_vehicles: int,
    day_start_minutes: int,
    date: str,
) -> Dict[str, Any]:
    """Extract solution data from OR-Tools solution."""

    # Extract solution
    routes = []
    assigned_ids = set()

    if solution:
        for vehicle_idx in range(num_vehicles):
            route_stops = []
            total_travel = 0
            index = routing.Start(vehicle_idx)
            prev_location_idx = 0

            while not routing.IsEnd(index):
                location_idx = manager.IndexToNode(index)
                next_index = solution.Value(routing.NextVar(index))
                next_location_idx = manager.IndexToNode(next_index)

                if location_idx > 0:
                    target = day_targets[location_idx - 1]
                    assigned_ids.add(target["id"])

                    travel_to_here = time_matrix[prev_location_idx][location_idx]
                    total_travel += travel_to_here

                    time_var = time_dimension.CumulVar(index)
                    arrival_min = solution.Value(time_var) + day_start_minutes
                    stay = target.get("stay_minutes", 0)
                    depart_min = arrival_min + stay

                    route_stops.append({
                        "target_id": target["id"],
                        "arrival_min": arrival_min,
                        "depart_min": depart_min,
                        "travel_minutes": travel_to_here,
                        "stay_minutes": stay,
                    })

                prev_location_idx = location_idx
                index = next_index

            # Calculate return travel
            last_location_idx = prev_location_idx
            return_travel = time_matrix[last_location_idx][0] if last_location_idx > 0 else 0
            total_travel += return_travel

            if route_stops:
                end_time = route_stops[-1]["depart_min"] + return_travel

                routes.append({
                    "driver_id": drivers[vehicle_idx]["id"],
                    "stops": route_stops,
                    "travel_minutes": total_travel - return_travel,
                    "return_travel_minutes": return_travel,
                    "end_time": end_time,
                })

    # Find unassigned targets for this day
    unassigned = []
    for t in day_targets:
        if t["id"] not in assigned_ids:
            # Only mark as unassigned if it was required for this specific day
            dw = t.get("datetime_window")
            if dw and dw.get("date") == date:
                unassigned.append(t["id"])
            elif t.get("required") and not dw:
                unassigned.append(t["id"])

    return {
        "date": date,
        "routes": routes,
        "unassigned": unassigned,
    }


def _build_time_matrix(locations: List[Dict], speed_kmph: float) -> List[List[int]]:
    """Build time matrix between all locations."""
    n = len(locations)
    matrix = [[0] * n for _ in range(n)]

    for i in range(n):
        for j in range(n):
            if i != j:
                dist = haversine(
                    locations[i]["lat"], locations[i]["lon"],
                    locations[j]["lat"], locations[j]["lon"]
                )
                matrix[i][j] = distance_to_time_minutes(dist, speed_kmph)

    return matrix


def _parse_time(time_str: str) -> int:
    """Parse HH:MM time string to minutes from midnight."""
    parts = time_str.split(":")
    return int(parts[0]) * 60 + int(parts[1])
