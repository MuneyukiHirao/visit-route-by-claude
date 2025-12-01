"""Tests for data.py module."""

import pytest
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from vrp.data import (
    generate_branch,
    generate_targets,
    default_dates,
    is_in_cebu,
    CEBU_CENTER_LAT,
    CEBU_CENTER_LON,
)


class TestDefaultDates:
    """Tests for default_dates function."""

    def test_returns_five_dates(self):
        """Should return exactly 5 dates."""
        dates = default_dates()
        assert len(dates) == 5

    def test_all_weekdays(self):
        """All dates should be weekdays (Mon-Fri)."""
        dates = default_dates()
        for date_str in dates:
            date = datetime.strptime(date_str, "%Y-%m-%d")
            assert date.weekday() < 5, f"{date_str} is not a weekday"

    def test_consecutive_weekdays(self):
        """Dates should be consecutive weekdays."""
        # Start from a Monday
        start = datetime(2025, 1, 6)  # Monday
        dates = default_dates(start)

        expected = ["2025-01-06", "2025-01-07", "2025-01-08", "2025-01-09", "2025-01-10"]
        assert dates == expected

    def test_skip_weekend(self):
        """Should skip weekend days."""
        # Start from Friday
        start = datetime(2025, 1, 3)  # Friday
        dates = default_dates(start)

        # Friday, skip Sat/Sun, then Mon-Thu
        assert dates[0] == "2025-01-03"  # Friday
        assert dates[1] == "2025-01-06"  # Monday (skipped weekend)

    def test_start_on_weekend(self):
        """Starting on weekend should shift to next weekday."""
        # Start from Saturday
        start = datetime(2025, 1, 4)  # Saturday
        dates = default_dates(start)

        # Should start from Monday
        assert dates[0] == "2025-01-06"


class TestGenerateBranch:
    """Tests for generate_branch function."""

    def test_returns_dict_with_required_keys(self):
        """Branch should have id, lat, lon."""
        branch = generate_branch(seed=42)

        assert "id" in branch
        assert "lat" in branch
        assert "lon" in branch
        assert branch["id"] == "branch"

    def test_reproducibility(self):
        """Same seed should produce same result."""
        branch1 = generate_branch(seed=42)
        branch2 = generate_branch(seed=42)

        assert branch1["lat"] == branch2["lat"]
        assert branch1["lon"] == branch2["lon"]

    def test_different_seeds_different_results(self):
        """Different seeds should produce different results."""
        branch1 = generate_branch(seed=42)
        branch2 = generate_branch(seed=123)

        # At least one coordinate should differ
        assert branch1["lat"] != branch2["lat"] or branch1["lon"] != branch2["lon"]

    def test_within_cebu_bounds(self):
        """Branch should be within Cebu bounds."""
        for seed in range(10):
            branch = generate_branch(seed=seed)

            # Check reasonable bounds for Cebu
            assert 9.0 < branch["lat"] < 12.0
            assert 123.0 < branch["lon"] < 125.0


class TestGenerateTargets:
    """Tests for generate_targets function."""

    def test_returns_correct_count(self):
        """Should return requested number of targets."""
        targets = generate_targets(seed=42, n=50)
        assert len(targets) == 50

    def test_target_structure(self):
        """Each target should have required fields."""
        targets = generate_targets(seed=42, n=10)

        for target in targets:
            assert "id" in target
            assert "lat" in target
            assert "lon" in target
            assert "stay_minutes" in target
            assert "required" in target
            assert "time_window" in target
            assert "datetime_window" in target

    def test_unique_ids(self):
        """All targets should have unique IDs."""
        targets = generate_targets(seed=42, n=100)
        ids = [t["id"] for t in targets]
        assert len(ids) == len(set(ids))

    def test_stay_minutes_range(self):
        """Stay minutes should be between 30 and 90."""
        targets = generate_targets(seed=42, n=100)

        for target in targets:
            assert 30 <= target["stay_minutes"] <= 90

    def test_required_ratio(self):
        """Approximately 30% should be required."""
        targets = generate_targets(seed=42, n=100)
        required_count = sum(1 for t in targets if t["required"])

        # Should be roughly 30% (allow 15-45% range for randomness)
        assert 15 < required_count < 45

    def test_time_windows_assigned(self):
        """Some targets should have time windows."""
        targets = generate_targets(seed=42, n=50, dates=["2025-01-06", "2025-01-07"])
        tw_count = sum(1 for t in targets if t["time_window"] is not None)

        # Should have some time windows (approx 2 per day per 10 targets)
        assert tw_count > 0

    def test_datetime_window_structure(self):
        """datetime_window should have correct structure."""
        targets = generate_targets(seed=42, n=50, dates=["2025-01-06"])

        for target in targets:
            if target["datetime_window"]:
                dw = target["datetime_window"]
                assert "date" in dw
                assert "start" in dw
                assert "end" in dw

                # Validate time format
                assert len(dw["start"]) == 5  # HH:MM
                assert len(dw["end"]) == 5

    def test_reproducibility(self):
        """Same seed should produce same targets."""
        targets1 = generate_targets(seed=42, n=20)
        targets2 = generate_targets(seed=42, n=20)

        for t1, t2 in zip(targets1, targets2):
            assert t1["id"] == t2["id"]
            assert t1["lat"] == t2["lat"]
            assert t1["lon"] == t2["lon"]

    def test_cluster_mode(self):
        """Cluster mode should generate points near center."""
        center = (10.35, 123.65)
        radius = 5  # 5 km

        targets = generate_targets(
            seed=42,
            n=20,
            center=center,
            cluster_radius_km=radius
        )

        from vrp.geo import haversine

        for target in targets:
            dist = haversine(center[0], center[1], target["lat"], target["lon"])
            # Allow some tolerance for fallback points
            assert dist < radius * 2, f"Target too far from center: {dist} km"


class TestIsInCebu:
    """Tests for is_in_cebu function."""

    def test_cebu_center_is_in_cebu(self):
        """Center of Cebu should be in Cebu."""
        assert is_in_cebu(CEBU_CENTER_LAT, CEBU_CENTER_LON) is True

    def test_manila_not_in_cebu(self):
        """Manila should not be in Cebu polygon."""
        assert is_in_cebu(14.5995, 120.9842) is False

    def test_ocean_not_in_cebu(self):
        """Points in the ocean should not be in Cebu."""
        assert is_in_cebu(10.0, 125.0) is False
