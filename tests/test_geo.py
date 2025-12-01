"""Tests for geo.py module."""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from vrp.geo import haversine, point_in_polygon, distance_to_time_minutes, offset_point


class TestHaversine:
    """Tests for haversine distance calculation."""

    def test_same_point(self):
        """Distance between same point is 0."""
        dist = haversine(10.0, 123.0, 10.0, 123.0)
        assert dist == 0.0

    def test_known_distance(self):
        """Test with known distance (Cebu City to Manila ~570km)."""
        # Cebu City
        lat1, lon1 = 10.3157, 123.8854
        # Manila
        lat2, lon2 = 14.5995, 120.9842

        dist = haversine(lat1, lon1, lat2, lon2)
        # Should be approximately 570 km
        assert 550 < dist < 600

    def test_short_distance(self):
        """Test short distance within Cebu."""
        lat1, lon1 = 10.3157, 123.8854
        lat2, lon2 = 10.3257, 123.8954

        dist = haversine(lat1, lon1, lat2, lon2)
        # Should be a few km
        assert 0 < dist < 10

    def test_symmetry(self):
        """Distance should be symmetric."""
        lat1, lon1 = 10.3157, 123.8854
        lat2, lon2 = 10.5, 124.0

        dist1 = haversine(lat1, lon1, lat2, lon2)
        dist2 = haversine(lat2, lon2, lat1, lon1)

        assert abs(dist1 - dist2) < 0.001


class TestPointInPolygon:
    """Tests for point-in-polygon calculation."""

    def test_point_inside_square(self):
        """Point inside a simple square."""
        # Square from (0,0) to (10,10) in lon/lat
        polygon = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        assert point_in_polygon(5, 5, polygon) is True

    def test_point_outside_square(self):
        """Point outside a simple square."""
        polygon = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        assert point_in_polygon(15, 5, polygon) is False

    def test_point_on_edge(self):
        """Point on edge may be inside or outside depending on implementation."""
        polygon = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        # On edge - implementation dependent
        result = point_in_polygon(0, 5, polygon)
        assert isinstance(result, bool)


class TestDistanceToTime:
    """Tests for distance to time conversion."""

    def test_zero_distance(self):
        """Zero distance should take 0 minutes."""
        assert distance_to_time_minutes(0, 40) == 0

    def test_known_conversion(self):
        """40 km at 40 km/h = 1 hour = 60 minutes."""
        assert distance_to_time_minutes(40, 40) == 60

    def test_rounding_up(self):
        """Should round up to next minute."""
        # 10 km at 40 km/h = 0.25 hours = 15 minutes
        assert distance_to_time_minutes(10, 40) == 15

        # 1 km at 40 km/h = 0.025 hours = 1.5 minutes -> 2 minutes
        assert distance_to_time_minutes(1, 40) == 2

    def test_zero_speed(self):
        """Zero speed should return 0 (avoid division by zero)."""
        assert distance_to_time_minutes(10, 0) == 0


class TestOffsetPoint:
    """Tests for offset point calculation."""

    def test_offset_north(self):
        """Offset north should increase latitude."""
        lat, lon = 10.0, 123.0
        new_lat, new_lon = offset_point(lat, lon, 10, 0)  # 10 km north

        assert new_lat > lat
        assert abs(new_lon - lon) < 0.01  # Longitude should be similar

    def test_offset_east(self):
        """Offset east should increase longitude."""
        lat, lon = 10.0, 123.0
        new_lat, new_lon = offset_point(lat, lon, 10, 90)  # 10 km east

        assert abs(new_lat - lat) < 0.01  # Latitude should be similar
        assert new_lon > lon

    def test_offset_distance(self):
        """Offset distance should be approximately correct."""
        lat, lon = 10.0, 123.0
        new_lat, new_lon = offset_point(lat, lon, 10, 45)

        dist = haversine(lat, lon, new_lat, new_lon)
        assert abs(dist - 10) < 1  # Within 1 km tolerance
