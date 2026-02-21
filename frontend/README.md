# Prudential Claim Prediction UI

A professional, modern web interface for the Prudential claim prediction system.

## Features

- **Responsive Design**: Works seamlessly on desktop, tablet, and mobile devices
- **Prudential Branding**: Professional theme with official Prudential color scheme
- **Interactive Form**: Multi-section claim form with validation
- **Real-time Results**: Displays AI predictions with visual confidence indicators
- **Professional UI**: Modern gradient navigation, smooth transitions, and accessible design

## File Structure

```
frontend/
├── index.html      # Main HTML structure
├── styles.css      # Complete Prudential-themed styling
├── script.js       # Form handling and API integration
└── README.md       # This file
```

## Color Scheme (Prudential PLC)

- **Primary Blue**: #003366 (Deep Prudential Blue)
- **Light Blue**: #0066CC
- **Accent Orange**: #FF6600
- **Success Green**: #00AA44 (Approve)
- **Warning Yellow**: #FFAA00 (Review)
- **Danger Red**: #CC0000 (Deny)

## How to Use

1. Open `index.html` in a web browser (no build process needed)
2. Fill in the claim form with required information
3. Click "Get Prediction" to send data to the backend
4. View AI-powered prediction results with:
   - Claim status (Approve/Deny/Review)
   - Confidence score with visual bar
   - Extracted claim information
   - Applied policy rules

## Backend Integration

The UI communicates with the FastAPI backend at `http://127.0.0.1:8000/predict`

**Required Backend Endpoint:**
- `POST /predict` - Accepts FormData and returns PredictionResponse with:
  - `extracted_info`: Parsed claim data
  - `prediction`: approve/deny/review
  - `confidence`: Float 0-1
  - `rules_applied`: List of applied rules

## Form Fields

### Personal Information
- Full Name
- Age

### Policy Information
- Policy Number
- Policy Start Date
- Policy End Date

### Incident Details
- Date of Incident
- Claim Amount (£)
- Description of Incident

### Additional Information
- Any extra details

## Browser Support

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+
- Mobile browsers (iOS Safari, Chrome Mobile)

## Accessibility

- Semantic HTML
- Form labels for all inputs
- Keyboard navigation support
- ARIA-friendly structure
- High contrast color scheme

## Customization

All colors, spacing, and typography are defined as CSS variables in `styles.css`:

```css
:root {
    --primary-blue: #003366;
    --light-blue: #0066CC;
    --accent-orange: #FF6600;
    /* ... etc */
}
```

Modify these variables to update the entire theme.

## Notes

- No external dependencies required (pure HTML/CSS/JS)
- Mobile-responsive layout
- Smooth animations and transitions
- Loading spinner during API calls
- Error handling and user feedback
