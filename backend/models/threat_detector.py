import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import joblib
import os
from datetime import datetime

class ThreatDetector:
    def __init__(self):
        self.isolation_forest = None
        self.risk_predictor = None
        self.scaler = StandardScaler()
        self.feature_columns = ['LoginHistory', 'VPNUsage', 'DataDownloaded(MB)', 'ExportedFiles']
        
    def prepare_features(self, df):
        """Prepare features for ML models"""
        # Create additional features
        features_df = df.copy()
        
        # Normalize VPN usage by department/location context
        dept_vpn_avg = df.groupby('Department')['VPNUsage'].mean()
        features_df['VPNDeviation'] = df.apply(
            lambda row: row['VPNUsage'] - dept_vpn_avg[row['Department']], axis=1
        )
        
        # Data download per file ratio
        features_df['DownloadPerFile'] = df['DataDownloaded(MB)'] / (df['ExportedFiles'] + 1)
        
        # Login intensity score
        features_df['LoginIntensity'] = df['LoginHistory'] * df['VPNUsage'] / 100
        
        # Select features for modeling
        feature_cols = self.feature_columns + ['VPNDeviation', 'DownloadPerFile', 'LoginIntensity']
        return features_df[feature_cols]
    
    def train_models(self, df):
        """Train both anomaly detection and risk prediction models"""
        print("Training threat detection models...")
        
        # Prepare features
        X = self.prepare_features(df)
        y = df['RiskScore']
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train Isolation Forest for anomaly detection
        self.isolation_forest = IsolationForest(
            contamination=0.15,  # Expect 15% anomalies
            random_state=42,
            n_estimators=100
        )
        self.isolation_forest.fit(X_scaled)
        
        # Train Random Forest for risk score prediction
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42
        )
        
        self.risk_predictor = RandomForestRegressor(
            n_estimators=100,
            random_state=42,
            max_depth=10
        )
        self.risk_predictor.fit(X_train, y_train)
        
        # Evaluate models
        anomaly_scores = self.isolation_forest.decision_function(X_scaled)
        risk_predictions = self.risk_predictor.predict(X_test)
        
        print(f"Anomaly detection trained - {len(anomaly_scores[anomaly_scores < 0])} anomalies detected")
        print(f"Risk predictor R² score: {self.risk_predictor.score(X_test, y_test):.3f}")
        
        return self
    
    def detect_threats(self, df):
        """Detect threats and update risk scores"""
        if self.isolation_forest is None or self.risk_predictor is None:
            raise ValueError("Models not trained. Call train_models() first.")
        
        # Prepare features
        X = self.prepare_features(df)
        X_scaled = self.scaler.transform(X)
        
        # Get anomaly scores (-1 for anomalies, 1 for normal)
        anomaly_labels = self.isolation_forest.predict(X_scaled)
        anomaly_scores = self.isolation_forest.decision_function(X_scaled)
        
        # Predict risk scores
        predicted_risks = self.risk_predictor.predict(X_scaled)
        
        # Update risk scores based on anomaly detection
        updated_risks = predicted_risks.copy()
        
        # Boost risk scores for detected anomalies
        anomaly_mask = anomaly_labels == -1
        updated_risks[anomaly_mask] = np.minimum(
            updated_risks[anomaly_mask] + np.abs(anomaly_scores[anomaly_mask]) * 10,
            50  # Cap at maximum risk score
        )
        
        # Create results dataframe
        results = df.copy()
        results['PredictedRisk'] = updated_risks
        results['IsAnomaly'] = anomaly_mask
        results['AnomalyScore'] = anomaly_scores
        results['ThreatLevel'] = results['PredictedRisk'].apply(self._get_threat_level)
        
        return results
    
    def _get_threat_level(self, risk_score):
        """Convert risk score to threat level"""
        if risk_score <= 10:
            return 'Low'
        elif risk_score <= 25:
            return 'Medium'
        else:
            return 'High'
    
    def get_threat_summary(self, df_with_threats):
        """Generate threat detection summary"""
        total_employees = len(df_with_threats)
        anomalies = df_with_threats['IsAnomaly'].sum()
        high_risk = len(df_with_threats[df_with_threats['ThreatLevel'] == 'High'])
        medium_risk = len(df_with_threats[df_with_threats['ThreatLevel'] == 'Medium'])
        low_risk = len(df_with_threats[df_with_threats['ThreatLevel'] == 'Low'])
        
        return {
            'total_employees': total_employees,
            'anomalies_detected': int(anomalies),
            'high_risk': high_risk,
            'medium_risk': medium_risk,
            'low_risk': low_risk,
            'anomaly_rate': f"{(anomalies/total_employees)*100:.1f}%"
        }
    
    def save_models(self, model_dir='models'):
        """Save trained models to disk"""
        os.makedirs(model_dir, exist_ok=True)
        
        if self.isolation_forest is not None:
            joblib.dump(self.isolation_forest, f'{model_dir}/isolation_forest.pkl')
        if self.risk_predictor is not None:
            joblib.dump(self.risk_predictor, f'{model_dir}/risk_predictor.pkl')
        joblib.dump(self.scaler, f'{model_dir}/scaler.pkl')
        
        print(f"Models saved to {model_dir}/")
    
    def load_models(self, model_dir='models'):
        """Load trained models from disk"""
        try:
            self.isolation_forest = joblib.load(f'{model_dir}/isolation_forest.pkl')
            self.risk_predictor = joblib.load(f'{model_dir}/risk_predictor.pkl')
            self.scaler = joblib.load(f'{model_dir}/scaler.pkl')
            print(f"Models loaded from {model_dir}/")
            return True
        except FileNotFoundError:
            print(f"No saved models found in {model_dir}/")
            return False

def main():
    """Train and save the threat detection models"""
    # Load employee data
    df = pd.read_csv('data/employees.csv')
    
    # Initialize and train detector
    detector = ThreatDetector()
    detector.train_models(df)
    
    # Test threat detection
    results = detector.detect_threats(df)
    summary = detector.get_threat_summary(results)
    
    print("\nThreat Detection Summary:")
    for key, value in summary.items():
        print(f"{key}: {value}")
    
    # Save models
    detector.save_models()
    
    # Save updated results with threat analysis
    results.to_csv('data/employees_with_threats.csv', index=False)
    print("\nThreat analysis saved to 'data/employees_with_threats.csv'")

if __name__ == "__main__":
    main()
