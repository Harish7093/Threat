# Internal Threat Detection System

A comprehensive full-stack application for detecting and managing internal security threats using machine learning and real-time monitoring.

## Features

- **Employee Risk Assessment**: ML-powered threat detection using Isolation Forest
- **Admin Dashboard**: React-based interface with real-time metrics
- **Risk Analysis**: Comprehensive visualization and reporting
- **Admin Controls**: Manual threat response and access management
- **Audit Logging**: Complete action tracking and compliance
- **PDF Reports**: Automated report generation

## Tech Stack

- **Frontend**: React + TailwindCSS + Recharts
- **Backend**: Flask (Python)
- **ML**: Scikit-learn (Isolation Forest)
- **Database**: CSV (upgradeable to PostgreSQL/MySQL)
- **Reports**: ReportLab (PDF generation)

## Quick Start

### Prerequisites
- Python 3.8+
- Node.js 16+
- npm or yarn

### Installation & Running

#### Option 1: Using Batch Files (Windows)
1. **Start Backend**: Double-click `start_backend.bat`
2. **Start Frontend**: Double-click `start_frontend.bat` (in a new terminal)

#### Option 2: Manual Setup
1. **Backend Setup**:
```bash
cd backend
pip install flask flask-cors pandas numpy scikit-learn matplotlib seaborn reportlab
python simple_app.py
```

2. **Frontend Setup**:
```bash
cd frontend
npm install
npm start
```

### Access the Application
- **Frontend Dashboard**: http://localhost:3000
- **Backend API**: http://localhost:5000
- **API Health Check**: http://localhost:5000/api/health

## Project Structure

```
internal-threat-detection/
├── backend/                 # Flask API server
│   ├── app.py              # Main Flask application
│   ├── models/             # ML models and data processing
│   ├── data/               # CSV datasets and storage
│   ├── utils/              # Helper functions
│   └── requirements.txt    # Python dependencies
├── frontend/               # React application
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Page components
│   │   ├── utils/          # Frontend utilities
│   │   └── App.js          # Main App component
│   ├── public/
│   └── package.json        # Node dependencies
└── README.md
```

## Risk Scoring System

- **0-10**: Low Risk (Green)
- **11-25**: Medium Risk (Yellow)  
- **26-50**: High Risk (Red)

Risk factors include:
- Unauthorized login attempts
- Unusual location access
- Excessive VPN usage
- Large data downloads
- File export patterns

## Admin Actions

- **Terminate Session**: Force user logout
- **Restrict Access**: Set read-only mode
- **Restore Access**: Remove restrictions
- All actions are logged and auditable

## Future Enhancements

- Real-time data integration via APIs
- Advanced ML models (ensemble methods)
- PostgreSQL/MySQL database migration
- Role-based access control
- Email/SMS notifications

## License

MIT License
# Threat
