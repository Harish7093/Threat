import pandas as pd
import numpy as np
import random
import os
from datetime import datetime

# Simple dataset generation without external dependencies
def generate_sample_data():
    np.random.seed(42)
    random.seed(42)
    
    departments = ['IT', 'Finance', 'HR', 'Marketing', 'Operations', 'Legal', 'R&D', 'Sales']
    locations = ['New York', 'San Francisco', 'Chicago', 'Austin', 'Seattle', 'Boston', 'Remote']
    
    # Generate names manually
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
        base_logins = random.randint(15, 30)
        if random.random() < 0.1:  # 10% suspicious
            login_history = base_logins + random.randint(20, 50)
        else:
            login_history = base_logins + random.randint(-5, 10)
        
        # VPN usage
        if department in ['IT', 'R&D'] or location == 'Remote':
            vpn_usage = random.randint(60, 95)
        else:
            vpn_usage = random.randint(5, 40)
        if random.random() < 0.08:
            vpn_usage = random.randint(80, 100)
        
        # Data downloads
        if department in ['IT', 'R&D', 'Marketing']:
            base_download = random.randint(500, 2000)
        else:
            base_download = random.randint(50, 800)
        if random.random() < 0.12:
            data_downloaded = base_download + random.randint(2000, 8000)
        else:
            data_downloaded = base_download + random.randint(-100, 500)
        
        # File exports
        base_exports = random.randint(2, 15)
        if random.random() < 0.15:
            exported_files = base_exports + random.randint(20, 80)
        else:
            exported_files = base_exports + random.randint(-2, 8)
        
        # Calculate risk score
        risk_score = 0
        if login_history > 40:
            risk_score += random.randint(8, 15)
        elif login_history > 30:
            risk_score += random.randint(3, 8)
        
        if department not in ['IT', 'R&D'] and location != 'Remote' and vpn_usage > 70:
            risk_score += random.randint(10, 18)
        elif vpn_usage > 90:
            risk_score += random.randint(5, 12)
        
        if data_downloaded > 3000:
            risk_score += random.randint(12, 20)
        elif data_downloaded > 2000:
            risk_score += random.randint(5, 10)
        
        if exported_files > 30:
            risk_score += random.randint(8, 15)
        elif exported_files > 20:
            risk_score += random.randint(3, 8)
        
        risk_score += random.randint(-3, 8)
        risk_score = max(0, min(50, risk_score))
        
        employees.append({
            'EmployeeID': employee_id,
            'Name': name,
            'Department': department,
            'Location': location,
            'LoginHistory': max(0, login_history),
            'VPNUsage': max(0, min(100, vpn_usage)),
            'DataDownloaded(MB)': max(0, data_downloaded),
            'ExportedFiles': max(0, exported_files),
            'RiskScore': risk_score
        })
    
    return pd.DataFrame(employees)

if __name__ == "__main__":
    os.makedirs('data', exist_ok=True)
    
    print("Generating employee dataset...")
    df = generate_sample_data()
    
    df.to_csv('data/employees.csv', index=False)
    
    print(f"Generated {len(df)} employees")
    print(f"Low Risk (0-10): {len(df[df['RiskScore'] <= 10])} employees")
    print(f"Medium Risk (11-25): {len(df[(df['RiskScore'] > 10) & (df['RiskScore'] <= 25)])} employees")
    print(f"High Risk (26-50): {len(df[df['RiskScore'] > 25])} employees")
    print("Dataset saved to 'data/employees.csv'")
