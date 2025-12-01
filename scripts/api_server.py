"""Flask API server for VRP route planning."""

import sys
import os
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Frontend directory
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), '..', 'frontend')

from vrp.data import generate_branch, generate_targets, default_dates
from vrp.solver import solve_vrp
from vrp.report import generate_report

app = Flask(__name__)
CORS(app)

# Driver presets
PRESET_DRIVERS = {
    "one": [
        {"id": "A", "start_time": "08:00", "end_time": "19:00"},
    ],
    "three": [
        {"id": "A", "start_time": "08:00", "end_time": "19:00"},
        {"id": "B", "start_time": "08:00", "end_time": "19:00"},
        {"id": "C", "start_time": "08:00", "end_time": "19:00"},
    ],
}


@app.route('/api/targets', methods=['GET'])
def get_targets():
    """
    Generate branch and targets.

    Query params:
        count: Number of targets (default 100)
        start_date: Start date YYYY-MM-DD (default today)

    Returns:
        JSON with branch, targets, dates
    """
    count = request.args.get('count', 100, type=int)
    start_date_str = request.args.get('start_date')

    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        except ValueError:
            return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400
    else:
        start_date = datetime.now()

    # Skip weekends for start date
    while start_date.weekday() >= 5:
        from datetime import timedelta
        start_date += timedelta(days=1)

    dates = default_dates(start_date)
    seed = int(start_date.timestamp())

    branch = generate_branch(seed)
    targets = generate_targets(seed=seed, n=count, dates=dates, branch=branch)

    return jsonify({
        "branch": branch,
        "targets": targets,
        "dates": dates,
    })


@app.route('/api/plan', methods=['POST'])
def create_plan():
    """
    Create optimized route plan.

    Request body:
        preset: "one" or "three" (driver preset)
        speed_kmph: Travel speed (default 40)
        targets: Optional target list
        branch: Optional branch location
        target_count: Number of targets to generate if targets not provided
        dates: Optional date list
        max_solve_seconds: Solver time limit (default 1)
        drivers: Optional custom driver list
        single_day: Optional single day flag (date string)

    Returns:
        JSON with plan (schedules, targets, targets_by_id), branch, warnings
    """
    data = request.get_json() or {}

    # Get parameters
    preset = data.get('preset', 'one')
    speed_kmph = data.get('speed_kmph', 40)
    max_solve_seconds = data.get('max_solve_seconds', 1)
    single_day = data.get('single_day')

    # Get or generate dates
    dates = data.get('dates')
    if not dates:
        start_date_str = data.get('start_date')
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
            except ValueError:
                return jsonify({"error": "Invalid date format"}), 400
        else:
            start_date = datetime.now()

        # Skip weekends
        while start_date.weekday() >= 5:
            from datetime import timedelta
            start_date += timedelta(days=1)

        dates = default_dates(start_date)

    # Get or generate branch and targets
    branch = data.get('branch')
    targets = data.get('targets')

    if not branch or not targets:
        seed = int(datetime.now().timestamp())
        target_count = data.get('target_count', 100)

        if not branch:
            branch = generate_branch(seed)
        if not targets:
            targets = generate_targets(seed=seed, n=target_count, dates=dates, branch=branch)

    # Get drivers
    drivers = data.get('drivers')
    if not drivers:
        drivers = PRESET_DRIVERS.get(preset, PRESET_DRIVERS['one'])

    # Solve VRP
    warnings = []
    try:
        plan = solve_vrp(
            branch=branch,
            targets=targets,
            drivers=drivers,
            dates=dates,
            speed_kmph=speed_kmph,
            max_solve_seconds=max_solve_seconds,
            single_day=single_day,
        )

        # Check for unassigned required targets
        for schedule in plan.get('schedules', []):
            if schedule.get('unassigned'):
                warnings.append(f"Date {schedule['date']}: {len(schedule['unassigned'])} targets unassigned")

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    # Generate report
    report = generate_report(plan)

    return jsonify({
        "plan": plan,
        "branch": branch,
        "targets": targets,
        "targets_by_id": plan.get('targets_by_id', {}),
        "dates": dates,
        "report": report,
        "warnings": warnings,
    })


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "ok"})


@app.route('/')
def serve_index():
    """Serve the frontend index.html."""
    return send_from_directory(FRONTEND_DIR, 'index.html')


@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static frontend files."""
    return send_from_directory(FRONTEND_DIR, filename)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
