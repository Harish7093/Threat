from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import pandas as pd
import os
from datetime import datetime
import json

# Import our custom modules
from models.threat_detector import ThreatDetector
from utils.audit_logger import AuditLogger, NotificationManager
from utils.report_generator import ReportGenerator

app = Flask(__name__)
CORS(app)

# Initialize components
threat_detector = ThreatDetector()
audit_logger = AuditLogger()
notification_manager = NotificationManager()
report_generator = ReportGenerator()

# Global state for employee access control
employee_sessions = {}  # {employee_id: {'status': 'active/terminated', 'access': 'full/restricted'}}

def load_employee_data():
    """Load and process employee data with threat detection"""
    try:
        # Load base employee data
        df = pd.read_csv('data/employees.csv')
        
        # Try to load pre-trained models
        if not threat_detector.load_models():
            # If no models exist, train them
            print("Training new threat detection models...")
            threat_detector.train_models(df)
            threat_detector.save_models()
        
        # Run threat detection
        df_with_threats = threat_detector.detect_threats(df)
        
        # Generate notifications for new high-risk employees
        high_risk_employees = df_with_threats[df_with_threats['ThreatLevel'] == 'High']
        for _, emp in high_risk_employees.iterrows():
            if emp['IsAnomaly']:
                notification_manager.create_notification(
                    emp['EmployeeID'],
                    emp['Name'],
                    'Anomalous Behavior',
                    emp['PredictedRisk'],
                    f"Employee {emp['Name']} detected with anomalous behavior patterns. Risk score: {emp['PredictedRisk']:.1f}"
                )
        
        return df_with_threats
    except FileNotFoundError:
        return pd.DataFrame()

@app.route('/api/dashboard/summary', methods=['GET'])
def get_dashboard_summary():
    """Get dashboard summary statistics"""
    df = load_employee_data()
    if df.empty:
        return jsonify({'error': 'No employee data found'}), 404
    
    # Calculate metrics
    total_employees = len(df)
    high_risk = len(df[df['ThreatLevel'] == 'High'])
    medium_risk = len(df[df['ThreatLevel'] == 'Medium'])
    low_risk = len(df[df['ThreatLevel'] == 'Low'])
    anomalies = int(df['IsAnomaly'].sum())
    
    # Active sessions and restrictions
    active_sessions = len([s for s in employee_sessions.values() if s.get('status') == 'active'])
    terminated_sessions = len([s for s in employee_sessions.values() if s.get('status') == 'terminated'])
    restricted_access = len([s for s in employee_sessions.values() if s.get('access') == 'restricted'])
    
    # Recent activity
    recent_logs = audit_logger.get_recent_logs(10)
    unread_notifications = notification_manager.get_unread_count()
    
    return jsonify({
        'total_employees': total_employees,
        'high_risk_count': high_risk,
        'medium_risk_count': medium_risk,
        'low_risk_count': low_risk,
        'anomalies_detected': anomalies,
        'active_sessions': active_sessions,
        'terminated_sessions': terminated_sessions,
        'restricted_access': restricted_access,
        'recent_activity_count': len(recent_logs),
        'unread_notifications': unread_notifications,
        'risk_distribution': {
            'high': high_risk,
            'medium': medium_risk,
            'low': low_risk
        }
    })

@app.route('/api/employees', methods=['GET'])
def get_employees():
    """Get all employees with threat analysis"""
    df = load_employee_data()
    if df.empty:
        return jsonify({'error': 'No employee data found'}), 404
    
    # Add session status to employees
    employees = df.to_dict('records')
    for emp in employees:
        emp_id = emp['EmployeeID']
        session_info = employee_sessions.get(emp_id, {'status': 'active', 'access': 'full'})
        emp['session_status'] = session_info['status']
        emp['access_level'] = session_info['access']
    
    return jsonify(employees)

@app.route('/api/employees/<employee_id>', methods=['GET'])
def get_employee_details(employee_id):
    """Get detailed information for a specific employee"""
    df = load_employee_data()
    employee = df[df['EmployeeID'] == employee_id]
    
    if employee.empty:
        return jsonify({'error': 'Employee not found'}), 404
    
    emp_data = employee.iloc[0].to_dict()
    
    # Add session information
    session_info = employee_sessions.get(employee_id, {'status': 'active', 'access': 'full'})
    emp_data['session_status'] = session_info['status']
    emp_data['access_level'] = session_info['access']
    
    # Get audit logs for this employee
    emp_logs = audit_logger.get_logs_by_employee(employee_id)
    emp_data['audit_logs'] = emp_logs
    
    return jsonify(emp_data)

@app.route('/api/admin/terminate-session', methods=['POST'])
def terminate_session():
    """Terminate an employee's session"""
    data = request.get_json()
    employee_id = data.get('employee_id')
    admin_id = data.get('admin_id', 'admin')
    
    if not employee_id:
        return jsonify({'error': 'Employee ID required'}), 400
    
    # Get employee name
    df = load_employee_data()
    employee = df[df['EmployeeID'] == employee_id]
    if employee.empty:
        return jsonify({'error': 'Employee not found'}), 404
    
    employee_name = employee.iloc[0]['Name']
    
    # Update session status
    if employee_id not in employee_sessions:
        employee_sessions[employee_id] = {}
    employee_sessions[employee_id]['status'] = 'terminated'
    
    # Log the action
    audit_logger.log_action(
        admin_id=admin_id,
        action_type='terminate_session',
        employee_id=employee_id,
        employee_name=employee_name,
        details='Session terminated by admin'
    )
    
    return jsonify({'message': f'Session terminated for {employee_name}', 'status': 'success'})

@app.route('/api/admin/restrict-access', methods=['POST'])
def restrict_access():
    """Restrict an employee's access to read-only"""
    data = request.get_json()
    employee_id = data.get('employee_id')
    admin_id = data.get('admin_id', 'admin')
    
    if not employee_id:
        return jsonify({'error': 'Employee ID required'}), 400
    
    # Get employee name
    df = load_employee_data()
    employee = df[df['EmployeeID'] == employee_id]
    if employee.empty:
        return jsonify({'error': 'Employee not found'}), 404
    
    employee_name = employee.iloc[0]['Name']
    
    # Update access level
    if employee_id not in employee_sessions:
        employee_sessions[employee_id] = {'status': 'active'}
    employee_sessions[employee_id]['access'] = 'restricted'
    
    # Log the action
    audit_logger.log_action(
        admin_id=admin_id,
        action_type='restrict_access',
        employee_id=employee_id,
        employee_name=employee_name,
        details='Access restricted to read-only'
    )
    
    return jsonify({'message': f'Access restricted for {employee_name}', 'status': 'success'})

@app.route('/api/admin/restore-access', methods=['POST'])
def restore_access():
    """Restore full access for an employee"""
    data = request.get_json()
    employee_id = data.get('employee_id')
    admin_id = data.get('admin_id', 'admin')
    
    if not employee_id:
        return jsonify({'error': 'Employee ID required'}), 400
    
    # Get employee name
    df = load_employee_data()
    employee = df[df['EmployeeID'] == employee_id]
    if employee.empty:
        return jsonify({'error': 'Employee not found'}), 404
    
    employee_name = employee.iloc[0]['Name']
    
    # Restore access
    if employee_id not in employee_sessions:
        employee_sessions[employee_id] = {}
    employee_sessions[employee_id]['status'] = 'active'
    employee_sessions[employee_id]['access'] = 'full'
    
    # Log the action
    audit_logger.log_action(
        admin_id=admin_id,
        action_type='restore_access',
        employee_id=employee_id,
        employee_name=employee_name,
        details='Full access restored'
    )
    
    return jsonify({'message': f'Access restored for {employee_name}', 'status': 'success'})

@app.route('/api/audit-logs', methods=['GET'])
def get_audit_logs():
    """Get audit logs with pagination"""
    limit = request.args.get('limit', 50, type=int)
    logs = audit_logger.get_recent_logs(limit)
    return jsonify(logs)

@app.route('/api/notifications', methods=['GET'])
def get_notifications():
    """Get notifications"""
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    notifications = notification_manager.get_notifications(unread_only)
    return jsonify(notifications)

@app.route('/api/notifications/<int:notification_id>/mark-read', methods=['POST'])
def mark_notification_read(notification_id):
    """Mark a notification as read"""
    success = notification_manager.mark_as_read(notification_id)
    if success:
        return jsonify({'message': 'Notification marked as read', 'status': 'success'})
    else:
        return jsonify({'error': 'Notification not found'}), 404

@app.route('/api/risk-analysis', methods=['GET'])
def get_risk_analysis():
    """Get risk analysis data for charts"""
    df = load_employee_data()
    if df.empty:
        return jsonify({'error': 'No employee data found'}), 404
    
    # Department risk analysis
    dept_risk = df.groupby('Department').agg({
        'PredictedRisk': 'mean',
        'ThreatLevel': lambda x: (x == 'High').sum(),
        'IsAnomaly': 'sum'
    }).round(2)
    
    dept_data = []
    for dept, data in dept_risk.iterrows():
        dept_data.append({
            'department': dept,
            'avg_risk': data['PredictedRisk'],
            'high_risk_count': data['ThreatLevel'],
            'anomaly_count': data['IsAnomaly']
        })
    
    # Risk trends (simulate time-based data)
    risk_trends = []
    for i in range(7):  # Last 7 days
        date = (datetime.now() - pd.Timedelta(days=6-i)).strftime('%Y-%m-%d')
        # Simulate some variation in daily risk
        base_high = len(df[df['ThreatLevel'] == 'High'])
        daily_high = max(0, base_high + np.random.randint(-3, 4))
        risk_trends.append({
            'date': date,
            'high_risk': daily_high,
            'medium_risk': len(df[df['ThreatLevel'] == 'Medium']),
            'anomalies': int(df['IsAnomaly'].sum())
        })
    
    # Location analysis
    location_risk = df.groupby('Location').agg({
        'PredictedRisk': 'mean',
        'IsAnomaly': 'sum'
    }).round(2)
    
    location_data = []
    for loc, data in location_risk.iterrows():
        location_data.append({
            'location': loc,
            'avg_risk': data['PredictedRisk'],
            'anomaly_count': data['IsAnomaly']
        })
    
    return jsonify({
        'department_analysis': dept_data,
        'risk_trends': risk_trends,
        'location_analysis': location_data,
        'total_anomalies': int(df['IsAnomaly'].sum()),
        'avg_risk_score': float(df['PredictedRisk'].mean())
    })

@app.route('/api/reports/generate', methods=['POST'])
def generate_report():
    """Generate PDF report"""
    try:
        df = load_employee_data()
        audit_logs = audit_logger.get_recent_logs(100)
        
        # Generate report
        report_path = report_generator.generate_pdf_report(df, audit_logs)
        
        # Log the report generation
        audit_logger.log_action(
            admin_id='admin',
            action_type='generate_report',
            details=f'PDF report generated: {report_path}'
        )
        
        return send_file(report_path, as_attachment=True, 
                        download_name=f'threat_report_{datetime.now().strftime("%Y%m%d_%H%M")}.pdf')
    
    except Exception as e:
        return jsonify({'error': f'Report generation failed: {str(e)}'}), 500

@app.route('/api/reports/summary', methods=['GET'])
def get_report_summary():
    """Get report summary statistics"""
    df = load_employee_data()
    if df.empty:
        return jsonify({'error': 'No employee data found'}), 404
    
    summary = report_generator.get_report_summary(df)
    return jsonify(summary)

# Health check endpoint
@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })

if __name__ == '__main__':
    # Ensure data directories exist
    os.makedirs('data', exist_ok=True)
    os.makedirs('models', exist_ok=True)
    os.makedirs('reports', exist_ok=True)
    
    print("Starting Internal Threat Detection System...")
    print("Backend API will be available at: http://localhost:5000")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
