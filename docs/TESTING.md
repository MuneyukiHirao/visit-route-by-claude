# Testing Guide

## Overview

This project uses two testing frameworks:
- **pytest**: Backend Python tests
- **Jest**: Frontend JavaScript tests

## Backend Tests (pytest)

### Setup

```bash
pip install -r requirements.txt
pip install pytest
```

### Running Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_geo.py

# Run specific test class
pytest tests/test_data.py::TestGenerateBranch

# Run specific test
pytest tests/test_solver.py::TestSolveVRP::test_returns_plan_structure
```

### Test Structure

```
tests/
├── __init__.py
├── test_geo.py      # Geographic utility tests
├── test_data.py     # Data generation tests
└── test_solver.py   # VRP solver tests
```

### Test Categories

#### test_geo.py
- `TestHaversine`: Distance calculation accuracy
- `TestPointInPolygon`: Polygon containment checks
- `TestDistanceToTime`: Time conversion
- `TestOffsetPoint`: Coordinate offset calculations

#### test_data.py
- `TestDefaultDates`: Weekday generation
- `TestGenerateBranch`: Branch location generation
- `TestGenerateTargets`: Target generation with time windows
- `TestIsInCebu`: Cebu polygon validation

#### test_solver.py
- `TestParseTime`: Time string parsing
- `TestSolveVRP`: VRP solution validation
  - Plan structure
  - Route structure
  - Stop structure
  - Required target prioritization
  - Time window compliance
  - Multiple drivers

### Configuration

pytest.ini:
```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_functions = test_*
addopts = -v
```

## Frontend Tests (Jest)

### Setup

```bash
npm install
```

### Running Tests

```bash
# Run all tests
npm test

# Watch mode
npx jest --watch

# Specific test file
npx jest frontend/test/app.test.js

# Coverage report
npx jest --coverage
```

### Test Structure

```
frontend/
└── test/
    └── app.test.js   # Main application tests
```

### Test Categories

#### Utility Functions
- `buildWeekDates`: Weekday date generation
- `formatTime`: Time formatting
- `formatTimeWindow`: Time window display
- `parseTimeToMinutes`: Time parsing

#### DOM Rendering
- Schedule table rendering
- Summary display
- Target table with editable fields

#### Filters
- Date filter checkbox behavior
- Select all / deselect all
- Driver filter behavior

#### User Interactions
- Time window editing
- Fallback message display
- Target count limits

### Mocking Strategy

#### Leaflet Mock
```javascript
global.L = {
    map: jest.fn().mockReturnValue(mockMap),
    marker: jest.fn().mockReturnValue(mockMarker),
    polyline: jest.fn().mockReturnValue(mockPolyline),
    tileLayer: jest.fn().mockReturnValue(mockTileLayer),
    divIcon: jest.fn().mockReturnValue({}),
};
```

#### Fetch Mock
```javascript
global.fetch = jest.fn();
```

#### DOM Setup
```javascript
function setupDOM() {
    document.body.innerHTML = `...`;
}
```

### Configuration

package.json:
```json
{
  "jest": {
    "testEnvironment": "jsdom",
    "testMatch": ["**/frontend/test/**/*.test.js"],
    "verbose": true
  }
}
```

## Test Coverage Goals

### Backend
- Geo utilities: 90%+ coverage
- Data generation: 85%+ coverage
- Solver: 75%+ coverage (OR-Tools integration limits unit testing)

### Frontend
- Utility functions: 100% coverage
- DOM rendering: 80%+ coverage
- User interactions: 70%+ coverage

## Continuous Integration

Example GitHub Actions workflow:

```yaml
name: Tests

on: [push, pull_request]

jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - run: pip install -r requirements.txt pytest
      - run: pytest

  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
      - run: npm install
      - run: npm test
```

## Writing New Tests

### Backend Test Template

```python
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from vrp.module import function_to_test


class TestFunctionName:
    """Tests for function_name."""

    def test_basic_case(self):
        """Test description."""
        result = function_to_test(input)
        assert result == expected

    @pytest.fixture
    def fixture_name(self):
        """Reusable test data."""
        return {"key": "value"}

    def test_with_fixture(self, fixture_name):
        """Test using fixture."""
        result = function_to_test(fixture_name)
        assert result is not None
```

### Frontend Test Template

```javascript
describe('FunctionName', () => {
    beforeEach(() => {
        setupDOM();
    });

    test('basic case', () => {
        const result = functionToTest(input);
        expect(result).toBe(expected);
    });

    test('edge case', () => {
        expect(() => functionToTest(null)).toThrow();
    });
});
```

## Debugging Tests

### Backend
```bash
# Print output
pytest -s

# Stop on first failure
pytest -x

# Run last failed
pytest --lf
```

### Frontend
```bash
# Debug mode
node --inspect-brk node_modules/.bin/jest --runInBand

# Verbose
npx jest --verbose
```
