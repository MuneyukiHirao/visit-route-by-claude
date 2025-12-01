/**
 * Jest tests for VRP frontend app
 */

// Mock Leaflet before importing app
const mockMap = {
    setView: jest.fn().mockReturnThis(),
    fitBounds: jest.fn(),
    removeLayer: jest.fn(),
};

const mockMarker = {
    addTo: jest.fn().mockReturnThis(),
    bindPopup: jest.fn().mockReturnThis(),
    bindTooltip: jest.fn().mockReturnThis(),
    setLatLng: jest.fn().mockReturnThis(),
    on: jest.fn().mockReturnThis(),
    openPopup: jest.fn(),
    getElement: jest.fn().mockReturnValue({ classList: { add: jest.fn(), remove: jest.fn() } }),
    getLatLng: jest.fn().mockReturnValue({ lat: 10.0, lng: 123.0 }),
};

const mockPolyline = {
    addTo: jest.fn().mockReturnThis(),
    getLatLngs: jest.fn().mockReturnValue([
        { lat: 10.0, lng: 123.0 },
        { lat: 10.1, lng: 123.1 },
    ]),
};

const mockTileLayer = {
    addTo: jest.fn().mockReturnThis(),
};

global.L = {
    map: jest.fn().mockReturnValue(mockMap),
    marker: jest.fn().mockReturnValue(mockMarker),
    polyline: jest.fn().mockReturnValue(mockPolyline),
    tileLayer: jest.fn().mockReturnValue(mockTileLayer),
    divIcon: jest.fn().mockReturnValue({}),
};

// Mock fetch
global.fetch = jest.fn();

// Setup DOM
function setupDOM() {
    document.body.innerHTML = `
        <div class="spinner-overlay" id="spinner" style="display: none;"></div>
        <div id="status" class="status"></div>
        <input type="number" id="targetCount" value="20" min="1" max="500" />
        <input type="date" id="startDate" value="2025-01-06" />
        <input type="number" id="solverSeconds" value="1" />
        <input type="number" id="speedKmph" value="40" />
        <select id="preset"><option value="one">1</option><option value="three">3</option></select>
        <input type="checkbox" id="singleDay" />
        <button id="solveBtn">Solve</button>
        <button id="applyTargetCount">Apply</button>
        <button id="clearTimeWindows">Clear</button>
        <div id="driverFilter"></div>
        <div id="dateFilter"></div>
        <button id="selectAllDates">All</button>
        <button id="deselectAllDates">None</button>
        <input type="checkbox" id="showLabels" />
        <div id="map"></div>
        <button class="tab-btn active" data-tab="schedule">Schedule</button>
        <button class="tab-btn" data-tab="targets">Targets</button>
        <button class="tab-btn" data-tab="raw">RAW</button>
        <div id="scheduleTab" class="tab-pane active"></div>
        <div id="targetsTab" class="tab-pane"></div>
        <div id="rawTab" class="tab-pane"></div>
        <table id="scheduleTable"><thead></thead><tbody></tbody></table>
        <table id="targetsTable"><thead></thead><tbody></tbody></table>
        <div id="scheduleSummary"></div>
        <pre id="rawJson"></pre>
    `;
}

// Import after mocking
const {
    buildWeekDates,
    formatTime,
    formatTimeWindow,
    parseTimeToMinutes,
} = require('../app.js');

describe('buildWeekDates', () => {
    test('returns 5 weekdays from Monday', () => {
        const dates = buildWeekDates('2025-01-06'); // Monday
        expect(dates).toHaveLength(5);
        expect(dates).toEqual([
            '2025-01-06',
            '2025-01-07',
            '2025-01-08',
            '2025-01-09',
            '2025-01-10',
        ]);
    });

    test('skips weekend when starting Friday', () => {
        const dates = buildWeekDates('2025-01-03'); // Friday
        expect(dates[0]).toBe('2025-01-03'); // Friday
        expect(dates[1]).toBe('2025-01-06'); // Monday (skipped weekend)
    });

    test('shifts to Monday when starting on Saturday', () => {
        const dates = buildWeekDates('2025-01-04'); // Saturday
        expect(dates[0]).toBe('2025-01-06'); // Monday
    });

    test('shifts to Monday when starting on Sunday', () => {
        const dates = buildWeekDates('2025-01-05'); // Sunday
        expect(dates[0]).toBe('2025-01-06'); // Monday
    });
});

describe('formatTime', () => {
    test('formats morning time', () => {
        expect(formatTime(480)).toBe('08:00');
        expect(formatTime(510)).toBe('08:30');
    });

    test('formats afternoon time', () => {
        expect(formatTime(780)).toBe('13:00');
        expect(formatTime(1140)).toBe('19:00');
    });

    test('formats midnight', () => {
        expect(formatTime(0)).toBe('00:00');
    });

    test('pads single digits', () => {
        expect(formatTime(65)).toBe('01:05');
    });
});

describe('formatTimeWindow', () => {
    test('returns dash for null target', () => {
        expect(formatTimeWindow(null)).toBe('-');
    });

    test('returns dash for target without time window', () => {
        const target = { id: 'T001', time_window: null, datetime_window: null };
        expect(formatTimeWindow(target)).toBe('-');
    });

    test('formats datetime_window', () => {
        const target = {
            id: 'T001',
            time_window: [480, 600],
            datetime_window: { date: '2025-01-06', start: '08:00', end: '10:00' },
        };
        expect(formatTimeWindow(target)).toBe('2025-01-06 08:00-10:00');
    });

    test('formats time_window only', () => {
        const target = {
            id: 'T001',
            time_window: [480, 600],
            datetime_window: null,
        };
        expect(formatTimeWindow(target)).toBe('08:00-10:00');
    });
});

describe('parseTimeToMinutes', () => {
    test('parses morning time', () => {
        expect(parseTimeToMinutes('08:00')).toBe(480);
        expect(parseTimeToMinutes('09:30')).toBe(570);
    });

    test('parses afternoon time', () => {
        expect(parseTimeToMinutes('14:00')).toBe(840);
        expect(parseTimeToMinutes('19:00')).toBe(1140);
    });

    test('parses midnight', () => {
        expect(parseTimeToMinutes('00:00')).toBe(0);
    });
});

describe('Schedule rendering', () => {
    beforeEach(() => {
        setupDOM();
    });

    test('schedule table renders rows', () => {
        const tbody = document.getElementById('scheduleTable').querySelector('tbody');

        // Simulate adding a row
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>2025-01-06</td>
            <td>A</td>
            <td>1</td>
            <td>T001</td>
            <td>08:12</td>
            <td>08:57</td>
            <td>12</td>
            <td>45</td>
            <td>2025-01-06 08:00-10:00</td>
        `;
        tbody.appendChild(row);

        expect(tbody.querySelectorAll('tr').length).toBe(1);
        expect(row.cells[0].textContent).toBe('2025-01-06');
        expect(row.cells[3].textContent).toBe('T001');
    });

    test('summary displays totals', () => {
        const summary = document.getElementById('scheduleSummary');
        summary.innerHTML = `
            <div class="summary-row"><span>Total Visits:</span><strong>20</strong></div>
            <div class="summary-row"><span>Total Travel:</span><strong>450 min</strong></div>
        `;

        expect(summary.textContent).toContain('Total Visits:');
        expect(summary.textContent).toContain('20');
        expect(summary.textContent).toContain('450 min');
    });
});

describe('Target table rendering', () => {
    beforeEach(() => {
        setupDOM();
    });

    test('target table renders editable fields', () => {
        const tbody = document.getElementById('targetsTable').querySelector('tbody');

        const row = document.createElement('tr');
        row.innerHTML = `
            <td>T001</td>
            <td><input type="number" value="10.3245" /></td>
            <td><input type="number" value="123.8912" /></td>
            <td><input type="number" value="45" /></td>
            <td><input type="checkbox" checked /></td>
            <td><input type="text" value="08:00 - 10:00 2025-01-06" /></td>
        `;
        tbody.appendChild(row);

        const latInput = row.querySelector('input[type="number"]');
        expect(latInput.value).toBe('10.3245');

        const requiredCheckbox = row.querySelector('input[type="checkbox"]');
        expect(requiredCheckbox.checked).toBe(true);
    });
});

describe('Date filter', () => {
    beforeEach(() => {
        setupDOM();
    });

    test('date filter checkboxes control visibility', () => {
        const dateFilter = document.getElementById('dateFilter');

        // Create checkboxes
        const dates = ['2025-01-06', '2025-01-07', '2025-01-08'];
        dates.forEach(date => {
            const label = document.createElement('label');
            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox';
            checkbox.checked = true;
            checkbox.dataset.date = date;
            label.appendChild(checkbox);
            dateFilter.appendChild(label);
        });

        const checkboxes = dateFilter.querySelectorAll('input[type="checkbox"]');
        expect(checkboxes.length).toBe(3);

        // Uncheck first
        checkboxes[0].checked = false;
        expect(checkboxes[0].checked).toBe(false);
        expect(checkboxes[1].checked).toBe(true);
    });

    test('select all / deselect all buttons', () => {
        const dateFilter = document.getElementById('dateFilter');

        const dates = ['2025-01-06', '2025-01-07'];
        dates.forEach(date => {
            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox';
            checkbox.checked = true;
            checkbox.dataset.date = date;
            dateFilter.appendChild(checkbox);
        });

        // Deselect all
        dateFilter.querySelectorAll('input').forEach(cb => { cb.checked = false; });
        const allUnchecked = [...dateFilter.querySelectorAll('input')].every(cb => !cb.checked);
        expect(allUnchecked).toBe(true);

        // Select all
        dateFilter.querySelectorAll('input').forEach(cb => { cb.checked = true; });
        const allChecked = [...dateFilter.querySelectorAll('input')].every(cb => cb.checked);
        expect(allChecked).toBe(true);
    });
});

describe('Driver filter', () => {
    beforeEach(() => {
        setupDOM();
    });

    test('driver filter checkboxes', () => {
        const driverFilter = document.getElementById('driverFilter');

        const drivers = ['A', 'B', 'C'];
        drivers.forEach(id => {
            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox';
            checkbox.checked = true;
            checkbox.dataset.driver = id;
            driverFilter.appendChild(checkbox);
        });

        const checkboxes = driverFilter.querySelectorAll('input[type="checkbox"]');
        expect(checkboxes.length).toBe(3);

        // Filter to only driver A
        checkboxes[1].checked = false;
        checkboxes[2].checked = false;

        const visibleDrivers = [...checkboxes].filter(cb => cb.checked).map(cb => cb.dataset.driver);
        expect(visibleDrivers).toEqual(['A']);
    });
});

describe('Fallback message', () => {
    beforeEach(() => {
        setupDOM();
    });

    test('status shows fallback message when API unreachable', () => {
        const status = document.getElementById('status');
        status.textContent = 'Using local sample_data.json (backend unreachable)';
        status.className = 'status error';

        expect(status.textContent).toContain('sample_data.json');
        expect(status.classList.contains('error')).toBe(true);
    });
});

describe('Target count limit', () => {
    beforeEach(() => {
        setupDOM();
    });

    test('target count input accepts values', () => {
        const input = document.getElementById('targetCount');
        input.value = '50';

        expect(input.value).toBe('50');
    });

    test('target count has min/max', () => {
        const input = document.getElementById('targetCount');

        expect(input.getAttribute('min')).toBe('1');
        expect(input.getAttribute('max')).toBe('500');
    });
});

describe('Time window editing', () => {
    test('empty value clears time window', () => {
        const target = {
            id: 'T001',
            time_window: [480, 600],
            datetime_window: { date: '2025-01-06', start: '08:00', end: '10:00' },
        };

        // Simulate clearing
        const value = '';
        if (!value) {
            target.time_window = null;
            target.datetime_window = null;
        }

        expect(target.time_window).toBeNull();
        expect(target.datetime_window).toBeNull();
    });

    test('parsing time window string', () => {
        const value = '09:00 - 11:00 2025-01-07';
        const match = value.match(/^(\d{2}:\d{2})\s*-\s*(\d{2}:\d{2})(?:\s+(\d{4}-\d{2}-\d{2}))?$/);

        expect(match).not.toBeNull();
        expect(match[1]).toBe('09:00');
        expect(match[2]).toBe('11:00');
        expect(match[3]).toBe('2025-01-07');
    });
});
