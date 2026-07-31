# Energy Dashboard View Selector & PDF Export Integration Guide

## Overview
This guide explains how to integrate the Energy Analytics Dashboard with view selector (Daily/Weekly/Hourly) and PDF export functionality into your existing application.

## Files Included

### 1. **dashboard_with_view_selector.html**
Complete standalone HTML template with:
- View selector dropdown (Daily, Weekly, Hourly)
- Dynamic metrics display
- Multiple chart types (line, bar, doughnut, area)
- PDF export functionality
- Cyberpunk theme styling

### 2. **energy_dashboard_manager.js**
JavaScript utility class for managing:
- View switching logic
- Chart lifecycle management
- Data updates
- PDF export process
- Event handling

## Quick Start

### Option A: Use Standalone HTML
Simply open `dashboard_with_view_selector.html` in your browser. It works as a complete, self-contained application with sample data.

```html
<!-- Include required libraries in the HTML head -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
```

### Option B: Integrate with Your Existing Dashboard

#### Step 1: Add Required Libraries
Add these libraries to your HTML `<head>` section:

```html
<!-- Chart.js for visualizations -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<!-- html2canvas for capturing dashboard as image -->
<script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>

<!-- jsPDF for PDF generation -->
<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
```

#### Step 2: Add HTML Structure
Add this HTML section to your dashboard where you want the view selector to appear:

```html
<!-- Metrics Section with View Selector -->
<div class="metrics-header">
    <div class="metrics-title">
        <i class="fas fa-chart-area"></i> Key Metrics
    </div>
    <div class="view-controls">
        <div class="dropdown-container">
            <button class="dropdown-btn" id="viewSelector" onclick="toggleDropdown()">
                <i class="fas fa-arrow-down"></i>
                <span id="selectedView">Monthly</span>
            </button>
            <div class="dropdown-menu" id="dropdownMenu">
                <div class="dropdown-option active" onclick="selectView('daily')">
                    <i class="fas fa-calendar-day"></i> Daily View
                </div>
                <div class="dropdown-option" onclick="selectView('weekly')">
                    <i class="fas fa-calendar-week"></i> Weekly View
                </div>
                <div class="dropdown-option" onclick="selectView('hourly')">
                    <i class="fas fa-clock"></i> Hourly View
                </div>
            </div>
        </div>
        <button class="pdf-export-btn" id="pdfExportBtn" onclick="exportDashboardPDF()">
            <i class="fas fa-file-pdf"></i>
            <span>Save as PDF</span>
        </button>
    </div>
</div>

<!-- Metrics Grid -->
<div class="metrics-grid" id="metricsGrid">
    <div class="metric-card">
        <div class="metric-label">
            <i class="fas fa-clock metric-icon"></i>
            Peak Consumption Hour
        </div>
        <div class="metric-value" id="peakHour">6:00 PM</div>
        <div class="metric-subtitle">Peak demand period</div>
    </div>
    <!-- Additional metric cards... -->
</div>

<!-- Charts for Different Views -->
<div class="view-container active" id="dailyView">
    <!-- Daily charts -->
</div>

<div class="view-container" id="weeklyView">
    <!-- Weekly charts -->
</div>

<div class="view-container" id="hourlyView">
    <!-- Hourly charts -->
</div>

<!-- Export Progress Modal -->
<div class="export-progress" id="exportProgress">
    <div class="export-progress-text">Generating PDF...</div>
    <div class="spinner"></div>
</div>
```

#### Step 3: Add CSS Styles
Copy all styles from the `<style>` section in `dashboard_with_view_selector.html` to your CSS file or add to a `<style>` tag.

#### Step 4: Initialize Dashboard
Add the initialization script:

```javascript
<script>
    // Include data for each view
    const dailyData = { /* ... */ };
    const weeklyData = { /* ... */ };
    const hourlyData = { /* ... */ };

    // Initialize on page load
    document.addEventListener('DOMContentLoaded', function() {
        updateViewDisplay();
        updateMetrics();
    });
</script>
```

## Using the EnergyDashboardManager Class

### Basic Usage

```javascript
// Create an instance
const dashboard = new EnergyDashboardManager({
    initialView: 'daily',
    onViewChange: (view) => console.log('View changed to:', view),
    onExport: (view) => console.log('PDF exported for:', view)
});

// Initialize with your data
dashboard.init({
    daily: dailyData,
    weekly: weeklyData,
    hourly: hourlyData
});
```

### Switch Views Programmatically

```javascript
// Switch to weekly view
dashboard.selectView('weekly');

// Switch to hourly view
dashboard.selectView('hourly');
```

### Update Data

```javascript
// Update only daily data
dashboard.updateViewData('daily', {
    consumption: [/* new consumption data */]
});

// Update weekly data
dashboard.updateViewData('weekly', {
    consumption: [/* new weekly data */]
});
```

### Export PDF

```javascript
// Manually trigger PDF export
dashboard.exportDashboardPDF();
```

## Data Structure

### Daily Data Format
```javascript
{
    dates: ['1/1', '1/2', /* ... */],  // 30 dates
    consumption: [14.2, 15.1, /* ... */],  // kWh values
    hvac: [5.2, 5.5, /* ... */],  // HVAC consumption
    lighting: [2.1, 2.2, /* ... */],  // Lighting consumption
    appliances: [4.5, 4.8, /* ... */]  // Appliances consumption
}
```

### Weekly Data Format
```javascript
{
    weeks: ['Week 1', 'Week 2', /* ... */],
    consumption: [102.5, 108.3, /* ... */],  // Total weekly consumption
    previousYearData: [95.3, 101.2, /* ... */],
    days: ['Monday', 'Tuesday', /* ... */],
    currentWeek: [14.2, 15.1, /* ... */],
    previousWeek: [13.8, 14.5, /* ... */]
}
```

### Hourly Data Format
```javascript
{
    hours: ['0:00', '1:00', /* ... */, '23:00'],  // 24 hours
    consumption: [1.2, 0.9, /* ... */],  // kWh values
    hvac: [0.5, 0.3, /* ... */],
    appliances: [0.5, 0.4, /* ... */],
    lighting: [0.2, 0.2, /* ... */]
}
```

## Features

### 1. View Selector Dropdown
- **Three Views**: Daily, Weekly, Hourly
- **Visual Feedback**: Active state highlighting
- **Smooth Animations**: Dropdown slides down/up smoothly
- **Click Outside to Close**: Auto-closes when clicking elsewhere

### 2. Dynamic Metrics Cards
- **Peak Consumption Hour**: Changes based on selected view
- **Best Efficiency Day**: Shows most efficient period
- **Avg Consumption**: Aggregated for the time period
- **Trend**: Percentage change indicator

### 3. Multi-Chart Display
Each view includes different chart types:

**Daily View:**
- Line chart (consumption trend)
- Bar chart (daily performance)
- Stacked bar chart (breakdown by category)

**Weekly View:**
- Line chart (weekly trend)
- Grouped bar chart (current vs previous week)
- Doughnut chart (distribution across weeks)

**Hourly View:**
- Line chart (hourly trend)
- Multi-line chart (load by category)
- Color-coded bar chart (peak hours analysis)

### 4. PDF Export
- **One-Click Export**: Click "Save as PDF" button
- **Full Dashboard Capture**: Includes all visible metrics and charts
- **Auto-Scaling**: Fits to A4 pages
- **Automatic Naming**: `energy_dashboard_[VIEW]_[DATE].pdf`
- **Progress Indicator**: Shows export in progress
- **Success Notification**: Confirms when PDF is ready

## Customization

### Change Colors
Edit the CSS variables in the `<style>` section:

```css
:root {
    --primary-cyan: #00f2ff;
    --primary-magenta: #ff00e4;
    --success: #00ff88;
    --warning: #ffaa00;
    /* ... */
}
```

### Modify Metrics
Update the metrics map in `updateMetrics()`:

```javascript
const metricsMap = {
    'daily': {
        peakHour: 'Your custom value',
        efficiencyDay: 'Another value',
        avgConsumption: '14.8 kWh',
        trend: '+2.3%'
    },
    /* ... */
};
```

### Add More Views
To add a "Monthly" view:

1. Add to dropdown options:
```html
<div class="dropdown-option" onclick="selectView('monthly')">
    <i class="fas fa-calendar"></i> Monthly View
</div>
```

2. Add chart container:
```html
<div class="view-container" id="monthlyView">
    <div class="chart-card">
        <canvas id="monthlyChart"></canvas>
    </div>
</div>
```

3. Add initialization:
```javascript
function initMonthlyCharts() {
    // Your chart code here
}
```

## Backend Integration (Flask/Python)

To load real data from your backend:

```python
@app.route('/api/dashboard-data')
def get_dashboard_data():
    return jsonify({
        'daily': {
            'dates': [...],
            'consumption': [...],
            'hvac': [...],
            'lighting': [...],
            'appliances': [...]
        },
        'weekly': { /* ... */ },
        'hourly': { /* ... */ }
    })
```

Then in your JavaScript:

```javascript
async function loadDashboardData() {
    const response = await fetch('/api/dashboard-data');
    const data = await response.json();

    const dashboard = new EnergyDashboardManager();
    dashboard.init(data);
}

loadDashboardData();
```

## Troubleshooting

### PDF Export Not Working
- Ensure all three libraries (Chart.js, html2canvas, jsPDF) are loaded
- Check browser console for errors
- Verify the `mainContent` div exists and has the correct ID

### Charts Not Displaying
- Check that Chart.js is properly loaded
- Verify canvas elements have correct IDs
- Ensure element visibility (display: block, not hidden)

### Dropdown Not Opening
- Check that `toggleDropdown()` function is called
- Verify `dropdownMenu` element exists
- Check for CSS conflicts with `display: none`

### Styling Issues
- Import Font Awesome for icons: `https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css`
- Import Google Fonts: `https://fonts.googleapis.com/css2?family=Orbitron:wght@400;500;600;700&family=Poppins:wght@300;400;500;600&display=swap`
- Ensure CSS variables are defined

## Performance Tips

1. **Lazy Load Charts**: Only initialize charts when view becomes active
2. **Destroy Charts**: Always destroy old chart instances before creating new ones
3. **Debounce Updates**: Debounce frequent data updates
4. **Optimize Data**: Keep data arrays reasonably sized
5. **Cache PDFs**: Store generated PDFs locally if needed

## API Reference

### EnergyDashboardManager Methods

| Method | Description |
|--------|-------------|
| `init(data)` | Initialize dashboard with data |
| `selectView(view)` | Switch to a different view |
| `updateViewData(view, data)` | Update data for a specific view |
| `exportDashboardPDF()` | Export current view as PDF |
| `toggleDropdown()` | Toggle dropdown menu visibility |
| `updateMetrics()` | Update displayed metrics |
| `initializeCharts(view)` | Initialize charts for view |

## Browser Support

- Chrome/Edge: Full support
- Firefox: Full support
- Safari: Full support
- IE 11: Not supported (uses modern ES6+ features)

## License
This code is provided as-is for use in your energy analytics dashboard.

## Support
For issues or questions, refer to the inline code comments or check browser console for error messages.
