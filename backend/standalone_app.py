#!/usr/bin/env python3
"""
Standalone Internal Threat Detection System Backend
No external dependencies required - uses only Python standard library
"""

import http.server
import socketserver
import json
import urllib.parse
from datetime import datetime
import random
import threading
import webbrowser

# Global state
employee_sessions = {}
audit_logs = []
notifications = []

def generate_sample_data():
    """Generate sample employee data"""
    random.seed(42)
    
    departments = ['IT', 'Finance', 'HR', 'Marketing', 'Operations', 'Legal', 'R&D', 'Sales']
    locations = ['New York', 'San Francisco', 'Chicago', 'Austin', 'Seattle', 'Boston', 'Remote']
    first_names = ['John', 'Jane', 'Michael', 'Sarah', 'David', 'Lisa', 'Robert', 'Emily', 'James', 'Jessica',
                   'William', 'Ashley', 'Richard', 'Amanda', 'Joseph', 'Stephanie', 'Thomas', 'Melissa', 'Christopher', 'Nicole']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez',
                  'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson', 'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin']
    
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

class ThreatDetectionHandler(http.server.BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        """Handle GET requests"""
        self.send_cors_headers()
        
        if self.path == '/api/dashboard/summary':
            self.handle_dashboard_summary()
        elif self.path == '/api/employees':
            self.handle_employees()
        elif self.path.startswith('/api/audit-logs'):
            self.handle_audit_logs()
        elif self.path.startswith('/api/notifications'):
            self.handle_notifications()
        elif self.path == '/api/risk-analysis':
            self.handle_risk_analysis()
        elif self.path == '/api/health':
            self.handle_health_check()
        else:
            self.send_error(404, "Not Found")

    def do_POST(self):
        """Handle POST requests"""
        self.send_cors_headers()
        
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length).decode('utf-8')
        
        try:
            data = json.loads(post_data) if post_data else {}
        except json.JSONDecodeError:
            data = {}
        
        if self.path == '/api/admin/terminate-session':
            self.handle_terminate_session(data)
        elif self.path == '/api/admin/restrict-access':
            self.handle_restrict_access(data)
        elif self.path == '/api/admin/restore-access':
            self.handle_restore_access(data)
        elif self.path.startswith('/api/notifications/') and self.path.endswith('/mark-read'):
            notification_id = int(self.path.split('/')[-2])
            self.handle_mark_notification_read(notification_id)
        else:
            self.send_error(404, "Not Found")

    def send_cors_headers(self):
        """Send CORS headers"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Content-Type', 'application/json')
        self.end_headers()

    def send_json_response(self, data):
        """Send JSON response"""
        response = json.dumps(data, indent=2)
        self.wfile.write(response.encode('utf-8'))

    def handle_dashboard_summary(self):
        """Handle dashboard summary request"""
        total_employees = len(employees_data)
        high_risk = len([e for e in employees_data if e['ThreatLevel'] == 'High'])
        medium_risk = len([e for e in employees_data if e['ThreatLevel'] == 'Medium'])
        low_risk = len([e for e in employees_data if e['ThreatLevel'] == 'Low'])
        anomalies = len([e for e in employees_data if e['IsAnomaly']])
        
        active_sessions = len([s for s in employee_sessions.values() if s.get('status') == 'active'])
        terminated_sessions = len([s for s in employee_sessions.values() if s.get('status') == 'terminated'])
        restricted_access = len([s for s in employee_sessions.values() if s.get('access') == 'restricted'])
        
        unread_notifications = len([n for n in notifications if not n['is_read']])
        
        summary = {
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
        }
        
        self.send_json_response(summary)

    def handle_employees(self):
        """Handle employees request"""
        # Add session status to employees
        for emp in employees_data:
            emp_id = emp['EmployeeID']
            session_info = employee_sessions.get(emp_id, {'status': 'active', 'access': 'full'})
            emp['session_status'] = session_info['status']
            emp['access_level'] = session_info['access']
        
        self.send_json_response(employees_data)

    def handle_terminate_session(self, data):
        """Handle terminate session request"""
        employee_id = data.get('employee_id')
        admin_id = data.get('admin_id', 'admin')
        
        if not employee_id:
            self.send_json_response({'error': 'Employee ID required'})
            return
        
        # Find employee
        employee = next((e for e in employees_data if e['EmployeeID'] == employee_id), None)
        if not employee:
            self.send_json_response({'error': 'Employee not found'})
            return
        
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
        
        self.send_json_response({'message': f'Session terminated for {employee["Name"]}', 'status': 'success'})

    def handle_restrict_access(self, data):
        """Handle restrict access request"""
        employee_id = data.get('employee_id')
        admin_id = data.get('admin_id', 'admin')
        
        if not employee_id:
            self.send_json_response({'error': 'Employee ID required'})
            return
        
        employee = next((e for e in employees_data if e['EmployeeID'] == employee_id), None)
        if not employee:
            self.send_json_response({'error': 'Employee not found'})
            return
        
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
        
        self.send_json_response({'message': f'Access restricted for {employee["Name"]}', 'status': 'success'})

    def handle_restore_access(self, data):
        """Handle restore access request"""
        employee_id = data.get('employee_id')
        admin_id = data.get('admin_id', 'admin')
        
        if not employee_id:
            self.send_json_response({'error': 'Employee ID required'})
            return
        
        employee = next((e for e in employees_data if e['EmployeeID'] == employee_id), None)
        if not employee:
            self.send_json_response({'error': 'Employee not found'})
            return
        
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
        
        self.send_json_response({'message': f'Access restored for {employee["Name"]}', 'status': 'success'})

    def handle_audit_logs(self):
        """Handle audit logs request"""
        query = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query)
        limit = int(params.get('limit', [50])[0])
        
        self.send_json_response(audit_logs[-limit:])

    def handle_notifications(self):
        """Handle notifications request"""
        query = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query)
        unread_only = params.get('unread_only', ['false'])[0].lower() == 'true'
        
        if unread_only:
            filtered_notifications = [n for n in notifications if not n['is_read']]
        else:
            filtered_notifications = notifications
        
        sorted_notifications = sorted(filtered_notifications, key=lambda x: x['timestamp'], reverse=True)
        self.send_json_response(sorted_notifications)

    def handle_mark_notification_read(self, notification_id):
        """Handle mark notification as read request"""
        for notification in notifications:
            if notification['id'] == notification_id:
                notification['is_read'] = True
                self.send_json_response({'message': 'Notification marked as read', 'status': 'success'})
                return
        self.send_json_response({'error': 'Notification not found'})

    def handle_risk_analysis(self):
        """Handle risk analysis request"""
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
            date = f"2024-01-{i+1:02d}"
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
        
        analysis = {
            'department_analysis': department_analysis,
            'risk_trends': risk_trends,
            'location_analysis': location_analysis,
            'total_anomalies': len([e for e in employees_data if e['IsAnomaly']]),
            'avg_risk_score': sum(e['PredictedRisk'] for e in employees_data) / len(employees_data)
        }
        
        self.send_json_response(analysis)

    def handle_health_check(self):
        """Handle health check request"""
        health = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0'
        }
        self.send_json_response(health)

def start_server():
    """Start the HTTP server"""
    PORT = 5000
    
    with socketserver.TCPServer(("", PORT), ThreatDetectionHandler) as httpd:
        print("=" * 60)
        print("🚀 Internal Threat Detection System Backend")
        print("=" * 60)
        print(f"✅ Server running at: http://localhost:{PORT}")
        print(f"✅ API Health Check: http://localhost:{PORT}/api/health")
        print(f"✅ Generated {len(employees_data)} employees")
        print(f"✅ High risk employees: {len([e for e in employees_data if e['ThreatLevel'] == 'High'])}")
        print(f"✅ Anomalies detected: {len([e for e in employees_data if e['IsAnomaly']])}")
        print(f"✅ Initial notifications: {len(notifications)}")
        print("=" * 60)
        print("📊 Dashboard will be available at: http://localhost:3000")
        print("🔧 Press Ctrl+C to stop the server")
        print("=" * 60)
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n🛑 Server stopped by user")

if __name__ == '__main__':
    start_server()
