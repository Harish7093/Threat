import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from datetime import datetime
import io
import base64
import os

class ReportGenerator:
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self.custom_styles = self._create_custom_styles()
        
    def _create_custom_styles(self):
        """Create custom styles for the report"""
        styles = {}
        styles['CustomTitle'] = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.darkblue,
            alignment=1  # Center alignment
        )
        styles['CustomHeading'] = ParagraphStyle(
            'CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=16,
            spaceAfter=12,
            textColor=colors.darkred
        )
        return styles
    
    def generate_charts(self, df_threats, audit_logs):
        """Generate charts for the report"""
        plt.style.use('default')
        charts = {}
        
        # Risk distribution pie chart
        fig, ax = plt.subplots(figsize=(8, 6))
        risk_counts = df_threats['ThreatLevel'].value_counts()
        colors_pie = ['#10B981', '#F59E0B', '#EF4444']  # Green, Yellow, Red
        ax.pie(risk_counts.values, labels=risk_counts.index, autopct='%1.1f%%', 
               colors=colors_pie, startangle=90)
        ax.set_title('Risk Level Distribution', fontsize=14, fontweight='bold')
        
        # Save to bytes
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', bbox_inches='tight', dpi=300)
        img_buffer.seek(0)
        charts['risk_distribution'] = img_buffer
        plt.close()
        
        # Department risk analysis
        fig, ax = plt.subplots(figsize=(10, 6))
        dept_risk = df_threats.groupby('Department')['PredictedRisk'].mean().sort_values(ascending=False)
        bars = ax.bar(dept_risk.index, dept_risk.values, color='#3B82F6')
        ax.set_title('Average Risk Score by Department', fontsize=14, fontweight='bold')
        ax.set_xlabel('Department')
        ax.set_ylabel('Average Risk Score')
        ax.tick_params(axis='x', rotation=45)
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                   f'{height:.1f}', ha='center', va='bottom')
        
        plt.tight_layout()
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', bbox_inches='tight', dpi=300)
        img_buffer.seek(0)
        charts['department_risk'] = img_buffer
        plt.close()
        
        # Anomaly detection scatter plot
        fig, ax = plt.subplots(figsize=(10, 6))
        normal = df_threats[df_threats['IsAnomaly'] == False]
        anomalies = df_threats[df_threats['IsAnomaly'] == True]
        
        ax.scatter(normal['DataDownloaded(MB)'], normal['ExportedFiles'], 
                  alpha=0.6, c='blue', label='Normal', s=30)
        ax.scatter(anomalies['DataDownloaded(MB)'], anomalies['ExportedFiles'], 
                  alpha=0.8, c='red', label='Anomaly', s=50, marker='^')
        
        ax.set_xlabel('Data Downloaded (MB)')
        ax.set_ylabel('Exported Files')
        ax.set_title('Anomaly Detection: Data Usage Patterns', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', bbox_inches='tight', dpi=300)
        img_buffer.seek(0)
        charts['anomaly_scatter'] = img_buffer
        plt.close()
        
        return charts
    
    def generate_pdf_report(self, df_threats, audit_logs, output_path='reports/threat_report.pdf'):
        """Generate comprehensive PDF report"""
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        story = []
        
        # Title
        title = Paragraph("Internal Threat Detection Report", self.custom_styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 20))
        
        # Report metadata
        report_date = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        metadata = f"<b>Generated:</b> {report_date}<br/><b>Total Employees Analyzed:</b> {len(df_threats)}"
        story.append(Paragraph(metadata, self.styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Executive Summary
        story.append(Paragraph("Executive Summary", self.custom_styles['CustomHeading']))
        
        high_risk = len(df_threats[df_threats['ThreatLevel'] == 'High'])
        medium_risk = len(df_threats[df_threats['ThreatLevel'] == 'Medium'])
        anomalies = df_threats['IsAnomaly'].sum()
        
        summary_text = f"""
        This report analyzes security threats across {len(df_threats)} employees using machine learning algorithms.
        Key findings include {high_risk} high-risk employees, {medium_risk} medium-risk employees, and {anomalies} 
        detected anomalies requiring immediate attention. The analysis considers login patterns, VPN usage, 
        data downloads, and file export behaviors to identify potential insider threats.
        """
        story.append(Paragraph(summary_text, self.styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Risk Statistics Table
        story.append(Paragraph("Risk Distribution Summary", self.custom_styles['CustomHeading']))
        
        risk_data = [
            ['Risk Level', 'Count', 'Percentage'],
            ['High Risk (26-50)', str(high_risk), f"{(high_risk/len(df_threats))*100:.1f}%"],
            ['Medium Risk (11-25)', str(medium_risk), f"{(medium_risk/len(df_threats))*100:.1f}%"],
            ['Low Risk (0-10)', str(len(df_threats) - high_risk - medium_risk), 
             f"{((len(df_threats) - high_risk - medium_risk)/len(df_threats))*100:.1f}%"]
        ]
        
        risk_table = Table(risk_data)
        risk_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(risk_table)
        story.append(Spacer(1, 20))
        
        # Generate and add charts
        charts = self.generate_charts(df_threats, audit_logs)
        
        # Risk Distribution Chart
        story.append(Paragraph("Risk Level Distribution", self.custom_styles['CustomHeading']))
        chart_path = 'temp_risk_chart.png'
        with open(chart_path, 'wb') as f:
            f.write(charts['risk_distribution'].getvalue())
        story.append(Image(chart_path, width=4*inch, height=3*inch))
        story.append(Spacer(1, 20))
        
        # Department Risk Chart
        story.append(Paragraph("Department Risk Analysis", self.custom_styles['CustomHeading']))
        chart_path = 'temp_dept_chart.png'
        with open(chart_path, 'wb') as f:
            f.write(charts['department_risk'].getvalue())
        story.append(Image(chart_path, width=5*inch, height=3*inch))
        story.append(Spacer(1, 20))
        
        # High Risk Employees Table
        story.append(Paragraph("High Risk Employees", self.custom_styles['CustomHeading']))
        high_risk_employees = df_threats[df_threats['ThreatLevel'] == 'High'].head(10)
        
        if len(high_risk_employees) > 0:
            emp_data = [['Employee ID', 'Name', 'Department', 'Risk Score', 'Anomaly']]
            for _, emp in high_risk_employees.iterrows():
                emp_data.append([
                    emp['EmployeeID'],
                    emp['Name'][:20] + '...' if len(emp['Name']) > 20 else emp['Name'],
                    emp['Department'],
                    f"{emp['PredictedRisk']:.1f}",
                    'Yes' if emp['IsAnomaly'] else 'No'
                ])
            
            emp_table = Table(emp_data)
            emp_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkred),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(emp_table)
        else:
            story.append(Paragraph("No high-risk employees detected.", self.styles['Normal']))
        
        story.append(Spacer(1, 20))
        
        # Recent Admin Actions
        story.append(Paragraph("Recent Administrative Actions", self.custom_styles['CustomHeading']))
        if audit_logs and len(audit_logs) > 0:
            recent_actions = audit_logs[-10:]  # Last 10 actions
            action_data = [['Timestamp', 'Action', 'Employee', 'Status']]
            
            for action in recent_actions:
                timestamp = datetime.fromisoformat(action['timestamp']).strftime("%m/%d %H:%M")
                action_data.append([
                    timestamp,
                    action['action_type'],
                    action['employee_name'][:15] + '...' if len(action['employee_name']) > 15 else action['employee_name'],
                    action['status']
                ])
            
            action_table = Table(action_data)
            action_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.lightblue),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(action_table)
        else:
            story.append(Paragraph("No recent administrative actions recorded.", self.styles['Normal']))
        
        # Build PDF
        doc.build(story)
        
        # Clean up temporary files
        for temp_file in ['temp_risk_chart.png', 'temp_dept_chart.png']:
            if os.path.exists(temp_file):
                os.remove(temp_file)
        
        return output_path
    
    def get_report_summary(self, df_threats):
        """Get summary statistics for the report"""
        total = len(df_threats)
        high_risk = len(df_threats[df_threats['ThreatLevel'] == 'High'])
        medium_risk = len(df_threats[df_threats['ThreatLevel'] == 'Medium'])
        low_risk = total - high_risk - medium_risk
        anomalies = df_threats['IsAnomaly'].sum()
        
        return {
            'total_employees': total,
            'high_risk_count': high_risk,
            'medium_risk_count': medium_risk,
            'low_risk_count': low_risk,
            'anomalies_detected': int(anomalies),
            'high_risk_percentage': f"{(high_risk/total)*100:.1f}%",
            'anomaly_rate': f"{(anomalies/total)*100:.1f}%"
        }
