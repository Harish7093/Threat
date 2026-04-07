from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import pandas as pd
import numpy as np
import os
import json
from datetime import datetime
import random

app = Flask(__name__)
CORS(app)

# Global state
employee_sessions = {}
audit_logs = []
notifications = []

def generate_sample_data():
    """Generate sample employee data"""
    np.random.seed(42)
    random.seed(42)
    
    departments = ['IT', 'Finance', 'HR', 'Marketing', 'Operations', 'Legal', 'R&D', 'Sales']
    locations = ['New York', 'San Francisco', 'Chicago', 'Austin', 'Seattle', 'Boston', 'Remote']
    first_names = ['John', 'Jane', 'Michael', 'Sarah', 'David', 'Lisa', 'Robert', 'Emily', 'James', 'Jessica']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez']
    
    employees = []
    
    for i in range(500):
        employee_id = f"EMP{str(i+1).zfill(4)}"
        name = f"{random.choice(first_names)} {random.choice(last_names)}"
        department = random.choice(departments)
        location = random.choice(locations)
        
        # Generate realistic patterns
        login_history = random.randint(15, 50)
        vpn_usage = random.randint(5, 100)
        data_downloaded = random.randint(50, 5000)
        exported_files = random.randint(2, 50)
        
        # Calculate risk score
        risk_score = random.randint(0, 50)
        
        # Determine threat level and anomaly
        if risk_score <= 10:
            threat_level = 'Low'
        elif risk_score <= 25:
            threat_level = 'Medium'
        else:
            threat_level = 'High'
        
        is_anomaly = random.random() < 0.15  # 15% anomalies
        
        employees.append({
            'EmployeeID': employee_id,
            'Name': name,
            'Department': department,
            'Location': location,
            'LoginHistory': login_history,
            'VPNUsage': vpn_usage,
            'DataDownloaded(MB)': data_downloaded,
            'ExportedFiles': exported_files,
            'RiskScore': risk_score,
            'PredictedRisk': risk_score + random.uniform(-2, 2),
            'ThreatLevel': threat_level,
            'IsAnomaly': is_anomaly,
            'session_status': 'active',
            'access_level': 'full'
        })
    
    return employees

# Initialize data
employees_data = generate_sample_data()

# Generate initial notifications for high-risk employees
for emp in employees_data:
    if emp['ThreatLevel'] == 'High' and emp['IsAnomaly']:
        notifications.append({
            'id': len(notifications) + 1,
            'timestamp': datetime.now().isoformat(),
            'employee_id': emp['EmployeeID'],
            'employee_name': emp['Name'],
            'threat_type': 'Anomalous Behavior',
            'risk_score': emp['RiskScore'],
            'message': f"Employee {emp['Name']} detected with anomalous behavior patterns. Risk score: {emp['RiskScore']:.1f}",
            'is_read': False
        })

@app.route('/api/dashboard/summary', methods=['GET'])
def get_dashboard_summary():
    """Get dashboard summary statistics"""
    total_employees = len(employees_data)
    high_risk = len([e for e in employees_data if e['ThreatLevel'] == 'High'])
    medium_risk = len([e for e in employees_data if e['ThreatLevel'] == 'Medium'])
    low_risk = len([e for e in employees_data if e['ThreatLevel'] == 'Low'])
    anomalies = len([e for e in employees_data if e['IsAnomaly']])
    
    active_sessions = len([s for s in employee_sessions.values() if s.get('status') == 'active'])
    terminated_sessions = len([s for s in employee_sessions.values() if s.get('status') == 'terminated'])
    restricted_access = len([s for s in employee_sessions.values() if s.get('access') == 'restricted'])
    
    unread_notifications = len([n for n in notifications if not n['is_read']])
    
    return jsonify({
        'total_employees': total_employees,
        'high_risk_count': high_risk,
        'medium_risk_count': medium_risk,
        'low_risk_count': low_risk,
        'anomalies_detected': anomalies,
        'active_sessions': active_sessions,
        'terminated_sessions': terminated_sessions,
        'restricted_access': restricted_access,
        'recent_activity_count': len(audit_logs),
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
    # Add session status to employees
    for emp in employees_data:
        emp_id = emp['EmployeeID']
        session_info = employee_sessions.get(emp_id, {'status': 'active', 'access': 'full'})
        emp['session_status'] = session_info['status']
        emp['access_level'] = session_info['access']
    
    return jsonify(employees_data)

@app.route('/api/admin/terminate-session', methods=['POST'])
def terminate_session():
    """Terminate an employee's session"""
    data = request.get_json()
    employee_id = data.get('employee_id')
    admin_id = data.get('admin_id', 'admin')
    
    if not employee_id:
        return jsonify({'error': 'Employee ID required'}), 400
    
    # Find employee
    employee = next((e for e in employees_data if e['EmployeeID'] == employee_id), None)
    if not employee:
        return jsonify({'error': 'Employee not found'}), 404
    
    # Update session status
    if employee_id not in employee_sessions:
        employee_sessions[employee_id] = {}
    employee_sessions[employee_id]['status'] = 'terminated'
    
    # Log the action
    audit_logs.append({
        'timestamp': datetime.now().isoformat(),
        'admin_id': admin_id,
        'action_type': 'terminate_session',
        'employee_id': employee_id,
        'employee_name': employee['Name'],
        'details': 'Session terminated by admin',
        'status': 'success'
    })
    
    return jsonify({'message': f'Session terminated for {employee["Name"]}', 'status': 'success'})

@app.route('/api/admin/restrict-access', methods=['POST'])
def restrict_access():
    """Restrict an employee's access to read-only"""
    data = request.get_json()
    employee_id = data.get('employee_id')
    admin_id = data.get('admin_id', 'admin')
    
    if not employee_id:
        return jsonify({'error': 'Employee ID required'}), 400
    
    employee = next((e for e in employees_data if e['EmployeeID'] == employee_id), None)
    if not employee:
        return jsonify({'error': 'Employee not found'}), 404
    
    if employee_id not in employee_sessions:
        employee_sessions[employee_id] = {'status': 'active'}
    employee_sessions[employee_id]['access'] = 'restricted'
    
    audit_logs.append({
        'timestamp': datetime.now().isoformat(),
        'admin_id': admin_id,
        'action_type': 'restrict_access',
        'employee_id': employee_id,
        'employee_name': employee['Name'],
        'details': 'Access restricted to read-only',
        'status': 'success'
    })
    
    return jsonify({'message': f'Access restricted for {employee["Name"]}', 'status': 'success'})

@app.route('/api/admin/restore-access', methods=['POST'])
def restore_access():
    """Restore full access for an employee"""
    data = request.get_json()
    employee_id = data.get('employee_id')
    admin_id = data.get('admin_id', 'admin')
    
    if not employee_id:
        return jsonify({'error': 'Employee ID required'}), 400
    
    employee = next((e for e in employees_data if e['EmployeeID'] == employee_id), None)
    if not employee:
        return jsonify({'error': 'Employee not found'}), 404
    
    if employee_id not in employee_sessions:
        employee_sessions[employee_id] = {}
    employee_sessions[employee_id]['status'] = 'active'
    employee_sessions[employee_id]['access'] = 'full'
    
    audit_logs.append({
        'timestamp': datetime.now().isoformat(),
        'admin_id': admin_id,
        'action_type': 'restore_access',
        'employee_id': employee_id,
        'employee_name': employee['Name'],
        'details': 'Full access restored',
        'status': 'success'
    })
    
    return jsonify({'message': f'Access restored for {employee["Name"]}', 'status': 'success'})

@app.route('/api/audit-logs', methods=['GET'])
def get_audit_logs():
    """Get audit logs with pagination"""
    limit = request.args.get('limit', 50, type=int)
    return jsonify(audit_logs[-limit:])

@app.route('/api/notifications', methods=['GET'])
def get_notifications():
    """Get notifications"""
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    if unread_only:
        filtered_notifications = [n for n in notifications if not n['is_read']]
    else:
        filtered_notifications = notifications
    return jsonify(sorted(filtered_notifications, key=lambda x: x['timestamp'], reverse=True))

@app.route('/api/notifications/<int:notification_id>/mark-read', methods=['POST'])
def mark_notification_read(notification_id):
    """Mark a notification as read"""
    for notification in notifications:
        if notification['id'] == notification_id:
            notification['is_read'] = True
            return jsonify({'message': 'Notification marked as read', 'status': 'success'})
    return jsonify({'error': 'Notification not found'}), 404

@app.route('/api/risk-analysis', methods=['GET'])
def get_risk_analysis():
    """Get risk analysis data for charts"""
    # Department risk analysis
    dept_data = {}
    for emp in employees_data:
        dept = emp['Department']
        if dept not in dept_data:
            dept_data[dept] = {'risks': [], 'high_risk': 0, 'anomalies': 0}
        dept_data[dept]['risks'].append(emp['PredictedRisk'])
        if emp['ThreatLevel'] == 'High':
            dept_data[dept]['high_risk'] += 1
        if emp['IsAnomaly']:
            dept_data[dept]['anomalies'] += 1
    
    department_analysis = []
    for dept, data in dept_data.items():
        department_analysis.append({
            'department': dept,
            'avg_risk': sum(data['risks']) / len(data['risks']),
            'high_risk_count': data['high_risk'],
            'anomaly_count': data['anomalies']
        })
    
    # Risk trends (simulated)
    risk_trends = []
    for i in range(7):
        date = (datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)).strftime('%Y-%m-%d')
        risk_trends.append({
            'date': date,
            'high_risk': len([e for e in employees_data if e['ThreatLevel'] == 'High']),
            'medium_risk': len([e for e in employees_data if e['ThreatLevel'] == 'Medium']),
            'anomalies': len([e for e in employees_data if e['IsAnomaly']])
        })
    
    # Location analysis
    loc_data = {}
    for emp in employees_data:
        loc = emp['Location']
        if loc not in loc_data:
            loc_data[loc] = {'risks': [], 'anomalies': 0}
        loc_data[loc]['risks'].append(emp['PredictedRisk'])
        if emp['IsAnomaly']:
            loc_data[loc]['anomalies'] += 1
    
    location_analysis = []
    for loc, data in loc_data.items():
        location_analysis.append({
            'location': loc,
            'avg_risk': sum(data['risks']) / len(data['risks']),
            'anomaly_count': data['anomalies']
        })
    
    return jsonify({
        'department_analysis': department_analysis,
        'risk_trends': risk_trends,
        'location_analysis': location_analysis,
        'total_anomalies': len([e for e in employees_data if e['IsAnomaly']]),
        'avg_risk_score': sum(e['PredictedRisk'] for e in employees_data) / len(employees_data)
    })

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })

# Host Agent Endpoints
host_agents = {}  # {host_id: {host_token, hostname, status, etc.}}

@app.route('/agent-register', methods=['POST'])
def agent_register():
    """Register a new host agent"""
    try:
        data = request.get_json()
        
        # Generate unique host ID and token
        host_id = f"HOST-{len(host_agents) + 1:04d}"
        host_token = f"TOKEN-{random.randint(100000, 999999)}"
        
        host_agents[host_id] = {
            'host_id': host_id,
            'host_token': host_token,
            'hostname': data.get('hostname'),
            'os_version': data.get('os_version'),
            'assigned_user': data.get('assigned_user'),
            'ip_address': data.get('ip_address'),
            'status': 'ACTIVE',
            'registered_at': datetime.now().isoformat(),
            'last_heartbeat': datetime.now().isoformat()
        }
        
        print(f"✓ Agent registered: {host_id} ({data.get('hostname')})")
        
        return jsonify({
            'host_id': host_id,
            'host_token': host_token,
            'status': 'ACTIVE'
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/agent-heartbeat', methods=['POST'])
def agent_heartbeat():
    """Handle agent heartbeat"""
    try:
        data = request.get_json()
        host_id = data.get('host_id')
        
        if host_id in host_agents:
            host_agents[host_id]['last_heartbeat'] = datetime.now().isoformat()
            
            return jsonify({
                'status': host_agents[host_id]['status'],
                'block_access': host_agents[host_id]['status'] == 'BLOCKED'
            }), 200
        else:
            return jsonify({'error': 'Host not registered'}), 404
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/agent-event', methods=['POST'])
def agent_event():
    """Receive events from host agent"""
    try:
        data = request.get_json()
        host_id = data.get('host_id')
        
        if host_id not in host_agents:
            return jsonify({'error': 'Host not registered'}), 404
        
        # Log the event
        event = {
            'host_id': host_id,
            'hostname': host_agents[host_id]['hostname'],
            'event_type': data.get('event_type'),
            'details': data.get('details'),
            'timestamp': datetime.now().isoformat()
        }
        
        audit_logs.append({
            'timestamp': event['timestamp'],
            'action': f"Host Event: {event['event_type']}",
            'user': host_agents[host_id]['assigned_user'],
            'details': str(event['details'])
        })
        
        print(f"📡 Event from {host_id}: {event['event_type']}")
        
        return jsonify({'status': 'received'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/hosts', methods=['GET'])
def get_hosts():
    """Get all registered host agents"""
    return jsonify(list(host_agents.values()))

if __name__ == '__main__':
    print("Starting Internal Threat Detection System...")
    print("Backend API available at: http://localhost:5001")
    print(f"Generated {len(employees_data)} employees")
    print(f"High risk employees: {len([e for e in employees_data if e['ThreatLevel'] == 'High'])}")
    print(f"Anomalies detected: {len([e for e in employees_data if e['IsAnomaly']])}")
    print(f"Initial notifications: {len(notifications)}")
    
    app.run(host='127.0.0.1', port=5001, debug=True, use_reloader=False)
