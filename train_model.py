# train_model.py
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
import joblib

# 1. Generate synthetic sensor data
np.random.seed(42)
n_samples = 1000

data = pd.DataFrame({
    'vibration': np.round(np.random.uniform(0.2, 3.5, n_samples), 2),
    'temperature': np.round(np.random.uniform(30, 120, n_samples), 1),
    'rpm': np.random.randint(700, 1800, n_samples)
})

# 2. Define failure logic
def label(row):
    if row['vibration'] > 2.8 or row['temperature'] > 100 or row['rpm'] > 1600:
        return 1
    elif row['vibration'] > 2.0 or row['temperature'] > 85:
        return 1
    else:
        return 0

data['failure'] = data.apply(label, axis=1)

# 3. Train/test split
X = data[['vibration', 'temperature', 'rpm']]
y = data['failure']
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 4. Train Logistic Regression model
model = LogisticRegression()
model.fit(X_train, y_train)

# 5. Save the model
joblib.dump(model, 'model.pkl')

print("✅ Model trained and saved as model.pkl")
