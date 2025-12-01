# UI Design Document

## Overview

The VRP Route Planner UI is a single-page application built with vanilla JavaScript and Leaflet for map visualization. It provides an interface for planning vehicle routes across the Cebu region.

## Layout

```
+------------------+--------------------------------+
|     Header       |          Status Bar            |
+------------------+--------------------------------+
|                  |                                |
|    Sidebar       |           Map Area             |
|   (Controls)     |        (Leaflet OSM)           |
|                  |                                |
+------------------+--------------------------------+
|                  |                                |
|                  |      Tabs: Schedule |          |
|                  |      Targets | RAW JSON        |
|                  |                                |
+------------------+--------------------------------+
```

## Components

### 1. Control Panel (Sidebar)

#### Settings Section
- **Target Count**: Number input (1-500), default 20
- **Apply Button**: Regenerates targets with new count
- **Start Date**: Date picker, defaults to today (weekday)
- **Solver Seconds**: Number input (1-60), default 1
- **Speed (km/h)**: Number input (10-120), default 40
- **Preset**: Dropdown (1 Driver / 3 Drivers)
- **Single Day Mode**: Checkbox for single-day planning
- **Solve Button**: Primary action to run solver
- **Clear Time Windows**: Clears all target time windows

#### Driver Filter Section
- Checkboxes for each driver (A, B, C)
- Controls which driver routes are visible

#### Date Filter Section
- **Select All / Deselect All** buttons
- Checkboxes for each date with color indicators
- Controls which dates are shown in schedule and map

#### Map Options Section
- **Show Labels**: Toggle for marker labels

### 2. Map Area

- **Provider**: OpenStreetMap via Leaflet CDN
- **Center**: Cebu Island (~10.35, 123.65)
- **Default Zoom**: 10

#### Markers
- **Branch (Depot)**: Green circle marker
- **Required Targets**: Red circle marker
- **Optional Targets**: Blue circle marker
- All target markers are draggable

#### Routes
- Polylines with arrows showing direction
- Color-coded by date:
  - Day 1: Pink (#e91e63)
  - Day 2: Purple (#9c27b0)
  - Day 3: Indigo (#3f51b5)
  - Day 4: Teal (#009688)
  - Day 5: Orange (#ff9800)

#### Interactions
- Click marker: Shows popup, highlights in table
- Drag marker: Updates target coordinates
- Click route: Highlights associated schedule rows

### 3. Tab Panel

#### Schedule Tab
Table columns:
| Date | Driver | Seq | Target | Arrival | Departure | Travel | Stay | Time Window |

- **Return Row**: Shows return to depot with travel time
- **Summary Section**: Total visits, total travel, per-driver stats
- **Interactions**: Row click highlights map marker

#### Targets Tab
Table columns:
| ID | Lat | Lon | Stay (min) | Required | Time Window |

- **Editable Fields**: Lat, Lon, Stay, Required, Time Window
- **Time Window Format**: `HH:MM - HH:MM YYYY-MM-DD`
- Clear time window by emptying the field

#### RAW JSON Tab
- Pretty-printed JSON of the full API response
- Useful for debugging

### 4. Spinner Overlay

- Displayed during API calls
- Semi-transparent white overlay
- Rotating spinner animation
- "Solving..." text

## Color Scheme

| Element | Color |
|---------|-------|
| Primary Button | #1976d2 (Blue) |
| Branch Marker | #4caf50 (Green) |
| Required Target | #f44336 (Red) |
| Optional Target | #2196f3 (Blue) |
| Error Status | #c62828 (Dark Red) |
| Highlight Row | #fff3e0 (Light Orange) |

## Responsive Behavior

- Sidebar: Fixed 250px width
- Map: Flexible height (400px min)
- Tables: Horizontal scroll on overflow
- Controls: Full-width inputs within sidebar

## State Management

### Global State Variables
- `map`: Leaflet map instance
- `branch`: Current branch location
- `targets`: Array of target objects
- `plan`: Current solved plan
- `markers`: Map of target ID to marker
- `routeLayers`: Array of route polylines
- `dateVisibility`: Object tracking date filter state
- `driverVisibility`: Object tracking driver filter state
- `labelsVisible`: Boolean for label toggle

### Data Flow
1. Initial load → `loadInitialData()` → API `/api/targets`
2. User clicks Solve → `solvePlan()` → API `/api/plan`
3. Response updates global state → re-renders map and tables
4. Filter changes → updates visibility objects → re-renders

## Error Handling

1. **API Unavailable**: Falls back to `sample_data.json`
2. **Solve Failure**: Shows error in status bar
3. **Invalid Input**: Browser validation on number inputs

## Accessibility

- Semantic HTML structure
- Keyboard navigable tabs
- Form labels associated with inputs
- Sufficient color contrast
