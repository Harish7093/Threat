import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime, timedelta
import os

fake = Faker()
np.random.seed(42)
random.seed(42)

def generate_employee_dataset(num_employees=500):
    """Generate a realistic employee dataset with security-relevant features"""
    
    departments = ['IT', 'Finance', 'HR', 'Marketing', 'Operations', 'Legal', 'R&D', 'Sales']
    locations = ['New York', 'San Francisco', 'Chicago', 'Austin', 'Seattle', 'Boston', 'Remote']
    
    employees = []
    
    for i in range(num_employees):
        employee_id = f"EMP{str(i+1).zfill(4)}"
        name = fake.name()
        department = random.choice(departments)
        location = random.choice(locations)
        
        # Generate realistic login patterns
        base_logins = random.randint(15, 30)  # Normal range
        unusual_factor = random.random()
        
        if unusual_factor < 0.1:  # 10% have suspicious patterns
            login_history = base_logins + random.randint(20, 50)  # Excessive logins
        else:
            login_history = base_logins + random.randint(-5, 10)
        
        # VPN Usage patterns
        if department in ['IT', 'R&D'] or location == 'Remote':
            vpn_usage = random.randint(60, 95)  # High VPN usage expected
        else:
            vpn_usage = random.randint(5, 40)   # Lower VPN usage
            
        # Add some anomalies
        if random.random() < 0.08:  # 8% anomalous VPN usage
            vpn_usage = random.randint(80, 100)
        
        # Data download patterns (MB)
        if department in ['IT', 'R&D', 'Marketing']:
            base_download = random.randint(500, 2000)  # Higher baseline
        else:
            base_download = random.randint(50, 800)
            
        # Add suspicious download patterns
        if random.random() < 0.12:  # 12% have high downloads
            data_downloaded = base_download + random.randint(2000, 8000)
        else:
            data_downloaded = base_download + random.randint(-100, 500)
        
        # File exports
        base_exports = random.randint(2, 15)
        if random.random() < 0.15:  # 15% have excessive exports
            exported_files = base_exports + random.randint(20, 80)
        else:
            exported_files = base_exports + random.randint(-2, 8)
        
        # Calculate initial risk score based on patterns
        risk_score = 0
        
        # Login anomalies
        if login_history > 40:
            risk_score += random.randint(8, 15)
        elif login_history > 30:
            risk_score += random.randint(3, 8)
            
        # VPN anomalies (context-dependent)
        if department not in ['IT', 'R&D'] and location != 'Remote' and vpn_usage > 70:
            risk_score += random.randint(10, 18)
        elif vpn_usage > 90:
            risk_score += random.randint(5, 12)
            
        # Data download anomalies
        if data_downloaded > 3000:
            risk_score += random.randint(12, 20)
        elif data_downloaded > 2000:
            risk_score += random.randint(5, 10)
            
        # File export anomalies
        if exported_files > 30:
            risk_score += random.randint(8, 15)
        elif exported_files > 20:
            risk_score += random.randint(3, 8)
            
        # Add some randomness and cap at 50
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

def main():
    # Create data directory if it doesn't exist
    os.makedirs('data', exist_ok=True)
    
    # Generate dataset
    print("Generating employee dataset...")
    df = generate_employee_dataset(500)
    
    # Save to CSV
    df.to_csv('data/employees.csv', index=False)
    
    # Print statistics
    print(f"Generated {len(df)} employees")
    print(f"\nRisk Distribution:")
    print(f"Low Risk (0-10): {len(df[df['RiskScore'] <= 10])} employees")
    print(f"Medium Risk (11-25): {len(df[(df['RiskScore'] > 10) & (df['RiskScore'] <= 25)])} employees")
    print(f"High Risk (26-50): {len(df[df['RiskScore'] > 25])} employees")
    
    print(f"\nDepartment Distribution:")
    print(df['Department'].value_counts())
    
    print(f"\nDataset saved to 'data/employees.csv'")

if __name__ == "__main__":
    main()
