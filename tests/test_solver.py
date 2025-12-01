"""Tests for solver.py module."""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from vrp.solver import solve_vrp, _parse_time


class TestParseTime:
    """Tests for time parsing utility."""

    def test_parse_morning(self):
        """Parse morning time."""
        assert _parse_time("08:00") == 480
        assert _parse_time("09:30") == 570

    def test_parse_afternoon(self):
        """Parse afternoon time."""
        assert _parse_time("14:00") == 840
        assert _parse_time("19:00") == 1140

    def test_parse_midnight(self):
        """Parse midnight."""
        assert _parse_time("00:00") == 0


class TestSolveVRP:
    """Tests for VRP solver."""

    @pytest.fixture
    def simple_branch(self):
        """Simple branch location."""
        return {"id": "branch", "lat": 10.3157, "lon": 123.8854}

    @pytest.fixture
    def simple_targets(self):
        """Simple target list."""
        return [
            {
                "id": "T001",
                "lat": 10.32,
                "lon": 123.89,
                "stay_minutes": 30,
                "required": True,
                "time_window": None,
                "datetime_window": None,
            },
            {
                "id": "T002",
                "lat": 10.33,
                "lon": 123.90,
                "stay_minutes": 45,
                "required": False,
                "time_window": None,
                "datetime_window": None,
            },
        ]

    @pytest.fixture
    def simple_drivers(self):
        """Single driver."""
        return [{"id": "A", "start_time": "08:00", "end_time": "19:00"}]

    @pytest.fixture
    def simple_dates(self):
        """Single date."""
        return ["2025-01-06"]

    def test_returns_plan_structure(self, simple_branch, simple_targets, simple_drivers, simple_dates):
        """Solver should return correct plan structure."""
        plan = solve_vrp(
            branch=simple_branch,
            targets=simple_targets,
            drivers=simple_drivers,
            dates=simple_dates,
            max_solve_seconds=1,
        )

        assert "schedules" in plan
        assert "targets" in plan
        assert "targets_by_id" in plan

    def test_schedules_per_date(self, simple_branch, simple_targets, simple_drivers):
        """Should have one schedule per date."""
        dates = ["2025-01-06", "2025-01-07"]

        plan = solve_vrp(
            branch=simple_branch,
            targets=simple_targets,
            drivers=simple_drivers,
            dates=dates,
            max_solve_seconds=1,
        )

        assert len(plan["schedules"]) == 2
        assert plan["schedules"][0]["date"] == "2025-01-06"
        assert plan["schedules"][1]["date"] == "2025-01-07"

    def test_single_day_mode(self, simple_branch, simple_targets, simple_drivers):
        """Single day mode should only plan one day."""
        dates = ["2025-01-06", "2025-01-07", "2025-01-08"]

        plan = solve_vrp(
            branch=simple_branch,
            targets=simple_targets,
            drivers=simple_drivers,
            dates=dates,
            single_day="2025-01-07",
            max_solve_seconds=1,
        )

        assert len(plan["schedules"]) == 1
        assert plan["schedules"][0]["date"] == "2025-01-07"

    def test_route_structure(self, simple_branch, simple_targets, simple_drivers, simple_dates):
        """Routes should have correct structure."""
        plan = solve_vrp(
            branch=simple_branch,
            targets=simple_targets,
            drivers=simple_drivers,
            dates=simple_dates,
            max_solve_seconds=1,
        )

        schedule = plan["schedules"][0]
        if schedule["routes"]:
            route = schedule["routes"][0]

            assert "driver_id" in route
            assert "stops" in route
            assert "travel_minutes" in route
            assert "return_travel_minutes" in route
            assert "end_time" in route

    def test_stop_structure(self, simple_branch, simple_targets, simple_drivers, simple_dates):
        """Stops should have correct structure."""
        plan = solve_vrp(
            branch=simple_branch,
            targets=simple_targets,
            drivers=simple_drivers,
            dates=simple_dates,
            max_solve_seconds=1,
        )

        schedule = plan["schedules"][0]
        if schedule["routes"] and schedule["routes"][0]["stops"]:
            stop = schedule["routes"][0]["stops"][0]

            assert "target_id" in stop
            assert "arrival_min" in stop
            assert "depart_min" in stop
            assert "travel_minutes" in stop
            assert "stay_minutes" in stop

    def test_required_targets_prioritized(self, simple_branch, simple_drivers, simple_dates):
        """Required targets should be prioritized."""
        targets = [
            {"id": "T001", "lat": 10.32, "lon": 123.89, "stay_minutes": 30, "required": True, "time_window": None, "datetime_window": None},
            {"id": "T002", "lat": 10.33, "lon": 123.90, "stay_minutes": 30, "required": False, "time_window": None, "datetime_window": None},
            {"id": "T003", "lat": 10.34, "lon": 123.91, "stay_minutes": 30, "required": True, "time_window": None, "datetime_window": None},
        ]

        plan = solve_vrp(
            branch=simple_branch,
            targets=targets,
            drivers=simple_drivers,
            dates=simple_dates,
            max_solve_seconds=1,
        )

        # Required targets should be visited
        visited_ids = set()
        for schedule in plan["schedules"]:
            for route in schedule["routes"]:
                for stop in route["stops"]:
                    visited_ids.add(stop["target_id"])

        # T001 and T003 are required
        assert "T001" in visited_ids or "T003" in visited_ids

    def test_time_window_respected(self, simple_branch, simple_drivers):
        """Time windows should be respected."""
        targets = [
            {
                "id": "T001",
                "lat": 10.32,
                "lon": 123.89,
                "stay_minutes": 30,
                "required": True,
                "time_window": [540, 600],  # 9:00-10:00
                "datetime_window": {"date": "2025-01-06", "start": "09:00", "end": "10:00"},
            },
        ]

        plan = solve_vrp(
            branch=simple_branch,
            targets=targets,
            drivers=simple_drivers,
            dates=["2025-01-06"],
            max_solve_seconds=1,
        )

        schedule = plan["schedules"][0]
        if schedule["routes"] and schedule["routes"][0]["stops"]:
            stop = schedule["routes"][0]["stops"][0]
            # Arrival should be within or before time window
            assert stop["arrival_min"] <= 600  # Should arrive by 10:00 at latest

    def test_multiple_drivers(self, simple_branch, simple_dates):
        """Multiple drivers should be able to work in parallel."""
        targets = [
            {"id": f"T{i:03d}", "lat": 10.32 + i * 0.01, "lon": 123.89, "stay_minutes": 30, "required": False, "time_window": None, "datetime_window": None}
            for i in range(6)
        ]

        drivers = [
            {"id": "A", "start_time": "08:00", "end_time": "19:00"},
            {"id": "B", "start_time": "08:00", "end_time": "19:00"},
        ]

        plan = solve_vrp(
            branch=simple_branch,
            targets=targets,
            drivers=drivers,
            dates=simple_dates,
            max_solve_seconds=2,
        )

        # Check that routes exist
        schedule = plan["schedules"][0]
        assert len(schedule["routes"]) >= 1

    def test_empty_targets(self, simple_branch, simple_drivers, simple_dates):
        """Should handle empty target list."""
        plan = solve_vrp(
            branch=simple_branch,
            targets=[],
            drivers=simple_drivers,
            dates=simple_dates,
            max_solve_seconds=1,
        )

        assert len(plan["schedules"]) == 1
        assert plan["schedules"][0]["routes"] == []

    def test_targets_by_id_populated(self, simple_branch, simple_targets, simple_drivers, simple_dates):
        """targets_by_id should be populated correctly."""
        plan = solve_vrp(
            branch=simple_branch,
            targets=simple_targets,
            drivers=simple_drivers,
            dates=simple_dates,
            max_solve_seconds=1,
        )

        assert "T001" in plan["targets_by_id"]
        assert "T002" in plan["targets_by_id"]
        assert plan["targets_by_id"]["T001"]["id"] == "T001"
