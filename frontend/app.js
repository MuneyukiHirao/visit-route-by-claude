/**
 * VRP Route Planner Frontend Application
 */

// Global state
let map = null;
let branch = null;
let targets = [];
let plan = null;
let markers = {};
let routeLayers = [];
let dateVisibility = {};
let driverVisibility = {};
let labelsVisible = false;

// Date colors for routes
const DATE_COLORS = ['#e91e63', '#9c27b0', '#3f51b5', '#009688', '#ff9800'];

// DOM Elements
const elements = {};

/**
 * Initialize the application
 */
function init() {
    cacheElements();
    initMap();
    initEventListeners();
    setDefaultDate();
    loadInitialData();
}

/**
 * Cache DOM elements
 */
function cacheElements() {
    elements.spinner = document.getElementById('spinner');
    elements.status = document.getElementById('status');
    elements.targetCount = document.getElementById('targetCount');
    elements.startDate = document.getElementById('startDate');
    elements.solverSeconds = document.getElementById('solverSeconds');
    elements.speedKmph = document.getElementById('speedKmph');
    elements.preset = document.getElementById('preset');
    elements.singleDay = document.getElementById('singleDay');
    elements.solveBtn = document.getElementById('solveBtn');
    elements.applyTargetCount = document.getElementById('applyTargetCount');
    elements.clearTimeWindows = document.getElementById('clearTimeWindows');
    elements.driverFilter = document.getElementById('driverFilter');
    elements.dateFilter = document.getElementById('dateFilter');
    elements.selectAllDates = document.getElementById('selectAllDates');
    elements.deselectAllDates = document.getElementById('deselectAllDates');
    elements.showLabels = document.getElementById('showLabels');
    elements.scheduleTable = document.getElementById('scheduleTable').querySelector('tbody');
    elements.targetsTable = document.getElementById('targetsTable').querySelector('tbody');
    elements.scheduleSummary = document.getElementById('scheduleSummary');
    elements.rawJson = document.getElementById('rawJson');
    elements.clearTimeWindowsTab = document.getElementById('clearTimeWindowsTab');
    elements.calendarContainer = document.getElementById('calendarContainer');
    elements.listView = document.getElementById('listView');
    elements.calendarView = document.getElementById('calendarView');
}

/**
 * Initialize Leaflet map
 */
function initMap() {
    // Center on Cebu
    map = L.map('map').setView([10.35, 123.65], 10);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);
}

/**
 * Initialize event listeners
 */
function initEventListeners() {
    elements.solveBtn.addEventListener('click', solvePlan);
    elements.applyTargetCount.addEventListener('click', loadInitialData);
    elements.clearTimeWindows.addEventListener('click', clearAllTimeWindows);
    elements.clearTimeWindowsTab.addEventListener('click', clearAllTimeWindows);
    elements.selectAllDates.addEventListener('click', () => setAllDatesVisibility(true));
    elements.deselectAllDates.addEventListener('click', () => setAllDatesVisibility(false));
    elements.showLabels.addEventListener('change', toggleLabels);
    elements.startDate.addEventListener('change', loadInitialData);

    // Tab switching
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
            e.target.classList.add('active');
            document.getElementById(e.target.dataset.tab + 'Tab').classList.add('active');
        });
    });

    // Sub-tab switching (List / Calendar)
    document.querySelectorAll('.sub-tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.sub-tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.sub-tab-pane').forEach(p => p.classList.remove('active'));
            e.target.classList.add('active');
            const subtab = e.target.dataset.subtab;
            document.getElementById(subtab + 'View').classList.add('active');
            if (subtab === 'calendar') {
                renderCalendar();
            }
        });
    });

    // Calendar hours option
    document.querySelectorAll('input[name="calendarHours"]').forEach(radio => {
        radio.addEventListener('change', () => {
            renderCalendar();
        });
    });
}

/**
 * Set default start date to today (or next weekday)
 */
function setDefaultDate() {
    const today = new Date();
    // Skip to next weekday if weekend
    while (today.getDay() === 0 || today.getDay() === 6) {
        today.setDate(today.getDate() + 1);
    }
    elements.startDate.value = formatDateISO(today);
}

/**
 * Build weekdays from start date
 */
function buildWeekDates(startDateStr) {
    const dates = [];
    const current = new Date(startDateStr);

    // Skip to weekday if weekend
    while (current.getDay() === 0 || current.getDay() === 6) {
        current.setDate(current.getDate() + 1);
    }

    while (dates.length < 5) {
        if (current.getDay() !== 0 && current.getDay() !== 6) {
            dates.push(formatDateISO(current));
        }
        current.setDate(current.getDate() + 1);
    }

    return dates;
}

/**
 * Format date as YYYY-MM-DD
 */
function formatDateISO(date) {
    return date.toISOString().split('T')[0];
}

/**
 * Format minutes to HH:MM
 */
function formatTime(minutes) {
    const h = Math.floor(minutes / 60);
    const m = minutes % 60;
    return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}`;
}

/**
 * Load initial data from API or fallback
 */
async function loadInitialData() {
    const count = parseInt(elements.targetCount.value) || 20;
    const startDate = elements.startDate.value;

    showSpinner(true);
    setStatus('Loading targets...');

    try {
        const response = await fetch(`/api/targets?count=${count}&start_date=${startDate}`);
        if (!response.ok) throw new Error('API unavailable');

        const data = await response.json();
        branch = data.branch;
        targets = data.targets;

        initFilters(data.dates);
        renderMap();
        renderTargetsTable();
        setStatus(`Loaded ${targets.length} targets`);
    } catch (error) {
        console.warn('API unavailable, using sample data:', error);
        await loadSampleData();
    } finally {
        showSpinner(false);
    }
}

/**
 * Load sample data as fallback
 */
async function loadSampleData() {
    try {
        const response = await fetch('sample_data.json');
        const data = await response.json();

        branch = data.branch;
        targets = data.targets;
        plan = data.plan;

        const dates = data.dates || buildWeekDates(elements.startDate.value);
        initFilters(dates);
        renderMap();
        renderTargetsTable();
        if (plan) {
            renderSchedule();
            elements.rawJson.textContent = JSON.stringify(data, null, 2);
        }

        setStatus('Using local sample_data.json (backend unreachable)', true);
    } catch (e) {
        setStatus('Failed to load data', true);
    }
}

/**
 * Initialize date and driver filters
 */
function initFilters(dates) {
    // Date filter
    dateVisibility = {};
    elements.dateFilter.innerHTML = '';
    dates.forEach((date, idx) => {
        dateVisibility[date] = true;
        const label = document.createElement('label');
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.checked = true;
        checkbox.dataset.date = date;
        checkbox.addEventListener('change', () => {
            dateVisibility[date] = checkbox.checked;
            renderSchedule();
            renderMap();
        });
        label.appendChild(checkbox);
        label.appendChild(document.createTextNode(` ${date}`));

        // Add color indicator
        const colorDot = document.createElement('span');
        colorDot.style.cssText = `display:inline-block;width:10px;height:10px;background:${DATE_COLORS[idx % DATE_COLORS.length]};border-radius:50%;margin-left:5px;`;
        label.appendChild(colorDot);

        elements.dateFilter.appendChild(label);
    });

    // Driver filter (will be updated after solve)
    updateDriverFilter(['A', 'B', 'C']);
}

/**
 * Update driver filter checkboxes
 */
function updateDriverFilter(driverIds) {
    driverVisibility = {};
    elements.driverFilter.innerHTML = '';
    driverIds.forEach(id => {
        driverVisibility[id] = true;
        const label = document.createElement('label');
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.checked = true;
        checkbox.dataset.driver = id;
        checkbox.addEventListener('change', () => {
            driverVisibility[id] = checkbox.checked;
            renderSchedule();
            renderMap();
        });
        label.appendChild(checkbox);
        label.appendChild(document.createTextNode(` Driver ${id}`));
        elements.driverFilter.appendChild(label);
    });
}

/**
 * Set all dates visibility
 */
function setAllDatesVisibility(visible) {
    Object.keys(dateVisibility).forEach(date => {
        dateVisibility[date] = visible;
    });
    elements.dateFilter.querySelectorAll('input').forEach(cb => {
        cb.checked = visible;
    });
    renderSchedule();
    renderMap();
}

/**
 * Solve the VRP
 */
async function solvePlan() {
    showSpinner(true);
    setStatus('Solving...');

    const startDate = elements.startDate.value;
    const dates = buildWeekDates(startDate);

    // Rebase time windows to start date
    rebaseTargetWindows(startDate, dates);

    const payload = {
        preset: elements.preset.value,
        speed_kmph: parseFloat(elements.speedKmph.value) || 40,
        max_solve_seconds: parseInt(elements.solverSeconds.value) || 1,
        targets: targets,
        branch: branch,
        dates: dates,
        single_day: elements.singleDay.checked ? dates[0] : null,
    };

    try {
        const response = await fetch('/api/plan', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });

        if (!response.ok) throw new Error('API error');

        const data = await response.json();
        plan = data.plan;
        branch = data.branch;

        // Update driver filter based on response
        const driverIds = new Set();
        plan.schedules.forEach(s => s.routes.forEach(r => driverIds.add(r.driver_id)));
        updateDriverFilter([...driverIds]);

        initFilters(dates);
        renderMap();
        renderSchedule();
        elements.rawJson.textContent = JSON.stringify(data, null, 2);

        const totalVisits = plan.schedules.reduce((sum, s) =>
            sum + s.routes.reduce((rs, r) => rs + r.stops.length, 0), 0);
        setStatus(`Solved: ${totalVisits} visits planned`);

        if (data.warnings && data.warnings.length > 0) {
            setStatus(`Solved with warnings: ${data.warnings.join(', ')}`, true);
        }
    } catch (error) {
        console.error('Solve error:', error);
        setStatus('Solve failed - using fallback', true);
        await loadSampleData();
    } finally {
        showSpinner(false);
    }
}

/**
 * Rebase target time windows to start date
 */
function rebaseTargetWindows(startDate, dates) {
    targets.forEach((target, idx) => {
        if (target.datetime_window && target.datetime_window.date) {
            // Assign to a date in the new date range based on original day index
            const dayIdx = idx % dates.length;
            target.datetime_window.date = dates[dayIdx];
        }
    });
}

/**
 * Clear all time windows
 */
function clearAllTimeWindows() {
    targets.forEach(t => {
        t.time_window = null;
        t.datetime_window = null;
    });
    renderTargetsTable();
    setStatus('Cleared all time windows');
}

/**
 * Render the map with markers and routes
 */
function renderMap() {
    // Clear existing markers and routes
    Object.values(markers).forEach(m => map.removeLayer(m));
    markers = {};
    routeLayers.forEach(l => map.removeLayer(l));
    routeLayers = [];

    if (!branch) return;

    // Branch marker
    const branchIcon = L.divIcon({
        className: 'branch-marker',
        iconSize: [20, 20],
        iconAnchor: [10, 10],
    });

    markers['branch'] = L.marker([branch.lat, branch.lon], { icon: branchIcon })
        .addTo(map)
        .bindPopup('Branch (Depot)');

    // Target markers
    const targetsById = {};
    targets.forEach(t => {
        targetsById[t.id] = t;

        const icon = L.divIcon({
            className: `target-marker ${t.required ? 'target-required' : 'target-optional'}`,
            iconSize: [14, 14],
            iconAnchor: [7, 7],
        });

        const marker = L.marker([t.lat, t.lon], {
            icon: icon,
            draggable: true,
        }).addTo(map);

        marker.bindPopup(`${t.id}${t.required ? ' (Required)' : ''}`);

        // Drag handler
        marker.on('dragend', (e) => {
            const latlng = e.target.getLatLng();
            t.lat = parseFloat(latlng.lat.toFixed(6));
            t.lon = parseFloat(latlng.lng.toFixed(6));
            renderTargetsTable();
        });

        // Click handler for highlighting
        marker.on('click', () => highlightTarget(t.id));

        markers[t.id] = marker;

        // Add label if enabled
        if (labelsVisible) {
            addLabelToMarker(marker, t.id);
        }
    });

    // Draw routes if plan exists
    if (plan && plan.schedules) {
        const dates = Object.keys(dateVisibility);
        plan.schedules.forEach((daySchedule, dayIdx) => {
            if (!dateVisibility[daySchedule.date]) return;

            const color = DATE_COLORS[dayIdx % DATE_COLORS.length];

            daySchedule.routes.forEach(route => {
                if (!driverVisibility[route.driver_id]) return;

                const points = [[branch.lat, branch.lon]];

                route.stops.forEach(stop => {
                    const target = targetsById[stop.target_id];
                    if (target) {
                        points.push([target.lat, target.lon]);
                    }
                });

                // Return to branch
                points.push([branch.lat, branch.lon]);

                // Draw polyline
                const polyline = L.polyline(points, {
                    color: color,
                    weight: 3,
                    opacity: 0.7,
                }).addTo(map);

                routeLayers.push(polyline);

                // Add arrows
                addArrowsToPolyline(polyline, color);
            });
        });
    }

    // Fit bounds
    const allPoints = [[branch.lat, branch.lon], ...targets.map(t => [t.lat, t.lon])];
    if (allPoints.length > 0) {
        map.fitBounds(allPoints, { padding: [20, 20] });
    }
}

/**
 * Add arrows to polyline
 */
function addArrowsToPolyline(polyline, color) {
    const latlngs = polyline.getLatLngs();
    for (let i = 0; i < latlngs.length - 1; i++) {
        const start = latlngs[i];
        const end = latlngs[i + 1];

        // Calculate midpoint
        const midLat = (start.lat + end.lat) / 2;
        const midLng = (start.lng + end.lng) / 2;

        // Calculate angle
        const angle = Math.atan2(end.lng - start.lng, end.lat - start.lat) * 180 / Math.PI;

        const arrowIcon = L.divIcon({
            className: 'arrow-icon',
            html: `<div style="transform: rotate(${angle}deg); color: ${color}; font-size: 14px;">▲</div>`,
            iconSize: [14, 14],
            iconAnchor: [7, 7],
        });

        const arrowMarker = L.marker([midLat, midLng], { icon: arrowIcon }).addTo(map);
        routeLayers.push(arrowMarker);
    }
}

/**
 * Add label to marker
 */
function addLabelToMarker(marker, text) {
    marker.bindTooltip(text, {
        permanent: true,
        direction: 'top',
        className: 'marker-label',
    });
}

/**
 * Toggle labels visibility
 */
function toggleLabels() {
    labelsVisible = elements.showLabels.checked;
    renderMap();
}

/**
 * Render schedule table
 */
function renderSchedule() {
    elements.scheduleTable.innerHTML = '';

    if (!plan || !plan.schedules) return;

    const targetsById = {};
    targets.forEach(t => targetsById[t.id] = t);

    let totalTravel = 0;
    let totalVisits = 0;
    const driverStats = {};

    plan.schedules.forEach((daySchedule, dayIdx) => {
        if (!dateVisibility[daySchedule.date]) return;

        daySchedule.routes.forEach(route => {
            if (!driverVisibility[route.driver_id]) return;

            if (!driverStats[route.driver_id]) {
                driverStats[route.driver_id] = { travel: 0, visits: 0 };
            }

            route.stops.forEach((stop, seq) => {
                const target = targetsById[stop.target_id];
                const tw = formatTimeWindow(target);

                const row = document.createElement('tr');
                row.dataset.targetId = stop.target_id;
                row.dataset.date = daySchedule.date;
                row.innerHTML = `
                    <td>${daySchedule.date}</td>
                    <td>${route.driver_id}</td>
                    <td>${seq + 1}</td>
                    <td>${stop.target_id}</td>
                    <td>${formatTime(stop.arrival_min)}</td>
                    <td>${formatTime(stop.depart_min)}</td>
                    <td>${stop.travel_minutes}</td>
                    <td>${stop.stay_minutes}</td>
                    <td>${tw}</td>
                `;

                row.addEventListener('click', () => highlightTarget(stop.target_id));
                elements.scheduleTable.appendChild(row);

                totalVisits++;
                driverStats[route.driver_id].visits++;
            });

            // Return row
            const returnRow = document.createElement('tr');
            returnRow.className = 'return-row';
            returnRow.innerHTML = `
                <td>${daySchedule.date}</td>
                <td>${route.driver_id}</td>
                <td>-</td>
                <td>Return</td>
                <td>${formatTime(route.end_time)}</td>
                <td>-</td>
                <td>${route.return_travel_minutes}</td>
                <td>-</td>
                <td>-</td>
            `;
            elements.scheduleTable.appendChild(returnRow);

            const routeTravel = route.travel_minutes + route.return_travel_minutes;
            totalTravel += routeTravel;
            driverStats[route.driver_id].travel += routeTravel;
        });
    });

    // Render summary
    let summaryHtml = `
        <div class="summary-row">
            <span>Total Visits:</span>
            <strong>${totalVisits}</strong>
        </div>
        <div class="summary-row">
            <span>Total Travel:</span>
            <strong>${totalTravel} min</strong>
        </div>
    `;

    Object.entries(driverStats).forEach(([driver, stats]) => {
        summaryHtml += `
            <div class="summary-row summary-driver">
                <span>Driver ${driver}:</span>
                <span>${stats.visits} visits, ${stats.travel} min travel</span>
            </div>
        `;
    });

    elements.scheduleSummary.innerHTML = summaryHtml;
}

/**
 * Format time window for display
 */
function formatTimeWindow(target) {
    if (!target) return '-';

    const dw = target.datetime_window;
    const tw = target.time_window;

    if (dw && dw.date && dw.start && dw.end) {
        return `${dw.date} ${dw.start}-${dw.end}`;
    } else if (tw && tw.length === 2) {
        return `${formatTime(tw[0])}-${formatTime(tw[1])}`;
    }

    return '-';
}

/**
 * Render targets table
 */
function renderTargetsTable() {
    elements.targetsTable.innerHTML = '';

    targets.forEach(target => {
        const row = document.createElement('tr');
        row.dataset.targetId = target.id;

        const twValue = formatTimeWindowEdit(target);

        row.innerHTML = `
            <td>${target.id}</td>
            <td><input type="number" step="0.000001" value="${target.lat}" data-field="lat" /></td>
            <td><input type="number" step="0.000001" value="${target.lon}" data-field="lon" /></td>
            <td><input type="number" min="1" max="180" value="${target.stay_minutes}" data-field="stay_minutes" /></td>
            <td><input type="checkbox" ${target.required ? 'checked' : ''} data-field="required" /></td>
            <td><input type="text" value="${twValue}" data-field="time_window" placeholder="HH:MM - HH:MM YYYY-MM-DD" /></td>
        `;

        // Add change handlers
        row.querySelectorAll('input').forEach(input => {
            input.addEventListener('change', (e) => handleTargetEdit(target.id, e.target));
        });

        row.addEventListener('click', (e) => {
            if (e.target.tagName !== 'INPUT') {
                highlightTarget(target.id);
            }
        });

        elements.targetsTable.appendChild(row);
    });
}

/**
 * Format time window for editing
 */
function formatTimeWindowEdit(target) {
    const dw = target.datetime_window;
    if (dw && dw.start && dw.end) {
        return `${dw.start} - ${dw.end} ${dw.date || ''}`.trim();
    }
    return '';
}

/**
 * Handle target field edit
 */
function handleTargetEdit(targetId, input) {
    const target = targets.find(t => t.id === targetId);
    if (!target) return;

    const field = input.dataset.field;

    if (field === 'lat' || field === 'lon') {
        target[field] = parseFloat(input.value);
        // Update marker position
        if (markers[targetId]) {
            markers[targetId].setLatLng([target.lat, target.lon]);
        }
    } else if (field === 'stay_minutes') {
        target.stay_minutes = parseInt(input.value) || 30;
    } else if (field === 'required') {
        target.required = input.checked;
        renderMap(); // Update marker color
    } else if (field === 'time_window') {
        const value = input.value.trim();
        if (!value) {
            target.time_window = null;
            target.datetime_window = null;
        } else {
            // Parse: "HH:MM - HH:MM YYYY-MM-DD" or "HH:MM - HH:MM"
            const match = value.match(/^(\d{2}:\d{2})\s*-\s*(\d{2}:\d{2})(?:\s+(\d{4}-\d{2}-\d{2}))?$/);
            if (match) {
                const start = match[1];
                const end = match[2];
                const date = match[3] || null;

                const startMin = parseTimeToMinutes(start);
                const endMin = parseTimeToMinutes(end);

                target.time_window = [startMin, endMin];
                target.datetime_window = date ? { date, start, end } : null;
            }
        }
    }
}

/**
 * Parse HH:MM to minutes
 */
function parseTimeToMinutes(timeStr) {
    const [h, m] = timeStr.split(':').map(Number);
    return h * 60 + m;
}

/**
 * Highlight a target in map and table
 */
function highlightTarget(targetId) {
    // Remove existing highlights
    document.querySelectorAll('tr.highlighted').forEach(r => r.classList.remove('highlighted'));

    // Highlight table rows
    document.querySelectorAll(`tr[data-target-id="${targetId}"]`).forEach(r => {
        r.classList.add('highlighted');
        r.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });

    // Highlight marker
    const marker = markers[targetId];
    if (marker) {
        marker.openPopup();
        const el = marker.getElement();
        if (el) {
            el.classList.add('marker-highlight');
            setTimeout(() => el.classList.remove('marker-highlight'), 500);
        }
    }
}

/**
 * Show/hide spinner
 */
function showSpinner(show) {
    elements.spinner.style.display = show ? 'flex' : 'none';
}

/**
 * Set status message
 */
function setStatus(message, isError = false) {
    elements.status.textContent = message;
    elements.status.className = 'status' + (isError ? ' error' : '');
}

/**
 * Render calendar view (Vertical - Outlook style, grouped by date)
 */
function renderCalendar() {
    if (!plan || !plan.schedules) {
        elements.calendarContainer.innerHTML = '<p>No schedule data. Click Solve first.</p>';
        return;
    }

    const isFullDay = document.querySelector('input[name="calendarHours"]:checked')?.value === 'full';
    const startHour = isFullDay ? 0 : 8;
    const endHour = isFullDay ? 24 : 19;
    const totalHours = endHour - startHour;
    const pixelsPerHour = 50; // Height per hour in pixels

    // Collect all drivers
    const allDrivers = new Set();
    plan.schedules.forEach(s => s.routes.forEach(r => allDrivers.add(r.driver_id)));
    const drivers = [...allDrivers].filter(d => driverVisibility[d]).sort();

    // Filter visible dates
    const visibleSchedules = plan.schedules.filter(s => dateVisibility[s.date]);

    if (visibleSchedules.length === 0 || drivers.length === 0) {
        elements.calendarContainer.innerHTML = '<p>No visible schedules. Check date/driver filters.</p>';
        return;
    }

    const targetsById = {};
    targets.forEach(t => targetsById[t.id] = t);

    // Build HTML - One row per date
    let html = '';

    visibleSchedules.forEach(daySchedule => {
        html += '<div class="calendar-date-row">';
        html += `<div class="calendar-date-label">${daySchedule.date}</div>`;
        html += '<div class="calendar-vertical">';

        // Time column (left side)
        html += '<div class="calendar-time-column">';
        html += '<div class="calendar-time-header"></div>';
        for (let h = startHour; h < endHour; h++) {
            html += `<div class="calendar-time-slot">${h}:00</div>`;
        }
        html += '</div>';

        // Driver columns for this date
        drivers.forEach(driverId => {
            const route = daySchedule.routes.find(r => r.driver_id === driverId);

            html += '<div class="calendar-day-column">';

            // Header (driver only, date is shown in row label)
            html += '<div class="calendar-day-header">';
            html += `<div class="calendar-day-driver">Driver ${driverId}</div>`;
            html += '</div>';

            // Body with events
            html += '<div class="calendar-day-body">';

            // Hour rows background
            for (let h = startHour; h < endHour; h++) {
                html += '<div class="calendar-hour-row"></div>';
            }

            // Events
            if (route && route.stops.length > 0) {
                route.stops.forEach((stop, idx) => {
                    const target = targetsById[stop.target_id];
                    const tw = target ? formatTimeWindow(target) : '-';

                    // Travel event
                    if (stop.travel_minutes > 0) {
                        const travelStart = stop.arrival_min - stop.travel_minutes;
                        const travelEnd = stop.arrival_min;
                        html += createCalendarEventVertical(travelStart, travelEnd, 'travel', '→', null, startHour, pixelsPerHour);
                    }

                    // Stay event
                    const tooltipData = {
                        target: stop.target_id,
                        arrival: formatTime(stop.arrival_min),
                        departure: formatTime(stop.depart_min),
                        stay: stop.stay_minutes,
                        timeWindow: tw
                    };
                    html += createCalendarEventVertical(stop.arrival_min, stop.depart_min, 'stay', stop.target_id, tooltipData, startHour, pixelsPerHour);
                });

                // Return travel
                if (route.return_travel_minutes > 0) {
                    const lastStop = route.stops[route.stops.length - 1];
                    const returnStart = lastStop.depart_min;
                    const returnEnd = returnStart + route.return_travel_minutes;
                    html += createCalendarEventVertical(returnStart, returnEnd, 'return', '←', null, startHour, pixelsPerHour);
                }
            }

            html += '</div>'; // calendar-day-body
            html += '</div>'; // calendar-day-column
        });

        html += '</div>'; // calendar-vertical
        html += '</div>'; // calendar-date-row
    });

    elements.calendarContainer.innerHTML = html;

    // Add tooltip event listeners
    setupCalendarTooltips();
}

/**
 * Create a vertical calendar event element
 */
function createCalendarEventVertical(startMin, endMin, type, label, tooltipData, startHour, pixelsPerHour) {
    const offsetMin = startMin - startHour * 60;
    const durationMin = endMin - startMin;

    // Calculate position in pixels
    const top = (offsetMin / 60) * pixelsPerHour;
    const height = Math.max(15, (durationMin / 60) * pixelsPerHour); // Minimum 15px height

    if (top < 0 && top + height <= 0) return '';

    const tooltipAttr = tooltipData ? `data-tooltip='${JSON.stringify(tooltipData)}'` : '';
    const timeLabel = tooltipData ? `${tooltipData.stay}min` : '';

    return `
        <div class="calendar-event ${type}" style="top: ${Math.max(0, top)}px; height: ${height}px;" ${tooltipAttr}>
            <span class="calendar-event-text">${label}</span>
            ${type === 'stay' && timeLabel ? `<span class="calendar-event-time">${timeLabel}</span>` : ''}
        </div>
    `;
}

/**
 * Setup tooltip event listeners for calendar events
 */
function setupCalendarTooltips() {
    let tooltip = document.querySelector('.calendar-tooltip');
    if (!tooltip) {
        tooltip = document.createElement('div');
        tooltip.className = 'calendar-tooltip';
        tooltip.style.display = 'none';
        document.body.appendChild(tooltip);
    }

    document.querySelectorAll('.calendar-event.stay[data-tooltip]').forEach(el => {
        el.addEventListener('mouseenter', (e) => {
            const data = JSON.parse(el.dataset.tooltip);
            let html = `
                <div class="calendar-tooltip-row"><span class="calendar-tooltip-label">Target:</span>${data.target}</div>
                <div class="calendar-tooltip-row"><span class="calendar-tooltip-label">Arrival:</span>${data.arrival}</div>
                <div class="calendar-tooltip-row"><span class="calendar-tooltip-label">Departure:</span>${data.departure}</div>
                <div class="calendar-tooltip-row"><span class="calendar-tooltip-label">Stay:</span>${data.stay} min</div>
            `;
            if (data.timeWindow && data.timeWindow !== '-') {
                html += `<div class="calendar-tooltip-row"><span class="calendar-tooltip-label">Time Window:</span>${data.timeWindow}</div>`;
            }
            tooltip.innerHTML = html;
            tooltip.style.display = 'block';
        });

        el.addEventListener('mousemove', (e) => {
            tooltip.style.left = (e.clientX + 10) + 'px';
            tooltip.style.top = (e.clientY + 10) + 'px';
        });

        el.addEventListener('mouseleave', () => {
            tooltip.style.display = 'none';
        });

        el.addEventListener('click', () => {
            const data = JSON.parse(el.dataset.tooltip);
            highlightTarget(data.target);
        });
    });
}

// Initialize on DOM load
if (typeof document !== 'undefined') {
    document.addEventListener('DOMContentLoaded', init);
}

// Export for testing
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        buildWeekDates,
        formatTime,
        formatTimeWindow,
        parseTimeToMinutes,
        rebaseTargetWindows,
        init,
        renderSchedule,
        renderTargetsTable,
        setStatus,
        setAllDatesVisibility,
    };
}
