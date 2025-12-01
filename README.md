# VRP Route Planner for Cebu

Vehicle Routing Problem (VRP) solver with Flask backend and Leaflet frontend.

## Project Structure

```
Project2/
├── scripts/
│   └── api_server.py        # Flask API server
├── src/vrp/
│   ├── __init__.py
│   ├── data.py              # Data generation (Cebu polygon, targets)
│   ├── geo.py               # Geographic utilities (Haversine, point-in-polygon)
│   ├── solver.py            # OR-Tools VRP solver
│   └── report.py            # Report generation
├── frontend/
│   ├── index.html           # Main UI
│   ├── style.css            # Styles
│   ├── app.js               # Application logic
│   ├── sample_data.json     # Fallback sample data
│   └── test/
│       └── app.test.js      # Jest tests
├── tests/                   # pytest tests
├── docs/
│   ├── UI_DESIGN.md
│   └── TESTING.md
├── requirements.txt
├── pytest.ini
├── package.json
└── README.md
```

## Setup

### Backend

```bash
pip install -r requirements.txt
python scripts/api_server.py
```

Server runs on http://localhost:5000

### Frontend

Serve `frontend/` with a local server (e.g., VSCode Live Server).

## API Endpoints

### GET /api/targets

Query parameters:
- `count`: Number of targets (default: 100)
- `start_date`: Start date YYYY-MM-DD (default: today)

Returns branch and targets for 5 weekdays starting from start_date.

### POST /api/plan

Request body:
```json
{
  "preset": "one" | "three",
  "speed_kmph": 40,
  "targets": [...],
  "branch": {...},
  "dates": ["YYYY-MM-DD", ...],
  "max_solve_seconds": 1,
  "drivers": [...]
}
```

Returns optimized schedule with routes per day.

## Testing

### Backend
```bash
pytest
```

### Frontend
```bash
npm install
npm test
```

## Default Values

- Solver time: 1 second
- Speed: 40 km/h
- Target count: 20
- Time windows: 8:00-19:00 weekdays
