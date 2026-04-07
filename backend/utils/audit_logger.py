import pandas as pd
import os
from datetime import datetime
import json

class AuditLogger:
    def __init__(self, log_file='data/audit_log.csv'):
        self.log_file = log_file
        self.ensure_log_file_exists()
    
    def ensure_log_file_exists(self):
        """Create audit log file if it doesn't exist"""
        if not os.path.exists(self.log_file):
            os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
            # Create empty log with headers
            df = pd.DataFrame(columns=[
                'timestamp', 'admin_id', 'action_type', 'employee_id', 
                'employee_name', 'details', 'status'
            ])
            df.to_csv(self.log_file, index=False)
    
    def log_action(self, admin_id, action_type, employee_id=None, employee_name=None, 
                   details=None, status='success'):
        """Log an admin action"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'admin_id': admin_id,
            'action_type': action_type,
            'employee_id': employee_id or '',
            'employee_name': employee_name or '',
            'details': details or '',
            'status': status
        }
        
        # Read existing log
        try:
            df = pd.read_csv(self.log_file)
        except (FileNotFoundError, pd.errors.EmptyDataError):
            df = pd.DataFrame(columns=log_entry.keys())
        
        # Append new entry
        df = pd.concat([df, pd.DataFrame([log_entry])], ignore_index=True)
        
        # Save back to file
        df.to_csv(self.log_file, index=False)
        
        return log_entry
    
    def get_recent_logs(self, limit=100):
        """Get recent audit logs"""
        try:
            df = pd.read_csv(self.log_file)
            return df.tail(limit).to_dict('records')
        except (FileNotFoundError, pd.errors.EmptyDataError):
            return []
    
    def get_logs_by_employee(self, employee_id):
        """Get all logs for a specific employee"""
        try:
            df = pd.read_csv(self.log_file)
            employee_logs = df[df['employee_id'] == employee_id]
            return employee_logs.to_dict('records')
        except (FileNotFoundError, pd.errors.EmptyDataError):
            return []

class NotificationManager:
    def __init__(self, notifications_file='data/notifications.csv'):
        self.notifications_file = notifications_file
        self.ensure_notifications_file_exists()
    
    def ensure_notifications_file_exists(self):
        """Create notifications file if it doesn't exist"""
        if not os.path.exists(self.notifications_file):
            os.makedirs(os.path.dirname(self.notifications_file), exist_ok=True)
            df = pd.DataFrame(columns=[
                'id', 'timestamp', 'employee_id', 'employee_name', 
                'threat_type', 'risk_score', 'message', 'is_read'
            ])
            df.to_csv(self.notifications_file, index=False)
    
    def create_notification(self, employee_id, employee_name, threat_type, 
                          risk_score, message):
        """Create a new notification"""
        try:
            df = pd.read_csv(self.notifications_file)
            next_id = df['id'].max() + 1 if len(df) > 0 else 1
        except (FileNotFoundError, pd.errors.EmptyDataError):
            df = pd.DataFrame(columns=[
                'id', 'timestamp', 'employee_id', 'employee_name', 
                'threat_type', 'risk_score', 'message', 'is_read'
            ])
            next_id = 1
        
        notification = {
            'id': next_id,
            'timestamp': datetime.now().isoformat(),
            'employee_id': employee_id,
            'employee_name': employee_name,
            'threat_type': threat_type,
            'risk_score': risk_score,
            'message': message,
            'is_read': False
        }
        
        df = pd.concat([df, pd.DataFrame([notification])], ignore_index=True)
        df.to_csv(self.notifications_file, index=False)
        
        return notification
    
    def mark_as_read(self, notification_id):
        """Mark notification as read"""
        try:
            df = pd.read_csv(self.notifications_file)
            df.loc[df['id'] == notification_id, 'is_read'] = True
            df.to_csv(self.notifications_file, index=False)
            return True
        except (FileNotFoundError, pd.errors.EmptyDataError):
            return False
    
    def get_notifications(self, unread_only=False):
        """Get notifications"""
        try:
            df = pd.read_csv(self.notifications_file)
            if unread_only:
                df = df[df['is_read'] == False]
            return df.sort_values('timestamp', ascending=False).to_dict('records')
        except (FileNotFoundError, pd.errors.EmptyDataError):
            return []
    
    def get_unread_count(self):
        """Get count of unread notifications"""
        try:
            df = pd.read_csv(self.notifications_file)
            return len(df[df['is_read'] == False])
        except (FileNotFoundError, pd.errors.EmptyDataError):
            return 0
