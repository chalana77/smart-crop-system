import pandas as pd
import numpy as np
import joblib
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_squared_error

# 1. Dataset එක සහ Save කළ Model එක Load කර ගැනීම
df = pd.read_csv('Urban_Crop_Yield_Dataset_ColomboKalutaraGampaha (1).csv')

# මිල ගණන් සහ Data Augmentation (කලින් කළ පරිදිම)
price_dict = {
    'Tomato': 195, 'Capsicum': 330, 'Brinjal': 280,
    'Okra (Ladies Fingers)': 220, 'Vigna unguiculata (Cowpea)': 400,
    'Chilli (Green)': 650, 'Chilli (Dried)': 1200
}
df['Price_Per_Kg'] = df['Crop_English'].map(price_dict).fillna(250)

districts = ['Colombo', 'Gampaha', 'Kalutara']
augmented_data = []
np.random.seed(42)
for _, row in df.iterrows():
    for dist in districts:
        for perch in np.arange(0.5, 2.1, 0.5):
            district_factor = 1.18 if dist == 'Colombo' else (1.04 if dist == 'Gampaha' else 0.96)
            yield_val = (row['Yield_Max_kg_per_2Perch'] / 2.0) * perch * district_factor * np.random.normal(1.0, 0.02)
            value_val = yield_val * row['Price_Per_Kg']
            augmented_data.append({
                'District': dist, 'Land_Perches': perch,
                'Crop_English': row['Crop_English'], 'Variety_Type': row['Variety_Type'],
                'Target_Value_LKR': value_val
            })

train_df = pd.DataFrame(augmented_data)
X = train_df[['District', 'Land_Perches', 'Crop_English', 'Variety_Type']]
y = train_df['Target_Value_LKR']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Save කළ Model එක Load කිරීම
model = joblib.load('crop_model.pkl')

# 2. පුරෝකථන ලබා ගැනීම (Predictions)
y_pred = model.predict(X_test)

# නිරවද්‍යතා අගයන් මුද්‍රණය කිරීම
r2 = r2_score(y_test, y_pred)
rmse = np.sqrt(mean_squared_error(y_test, y_pred))
print(f"📊 Model Accuracy (R2 Score): {r2:.4f}")
print(f"📉 Root Mean Squared Error (RMSE): Rs. {rmse:.2f}")

# 3. ප්‍රස්ථාර සකස් කිරීම (Visualizations)
plt.figure(figsize=(12, 5))

# ප්‍රස්ථාරය 1: Actual vs Predicted Scatter Plot
plt.subplot(1, 2, 1)
sns.scatterplot(x=y_test, y=y_pred, alpha=0.5, color='green')
plt.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], '--r', lw=2)
plt.xlabel('Actual Revenue (LKR)')
plt.ylabel('Predicted Revenue (LKR)')
plt.title('Actual vs Predicted Revenue')

# ප්‍රස්ථාරය 2: Residuals (Errors) Distribution
plt.subplot(1, 2, 2)
residuals = y_test - y_pred
sns.histplot(residuals, kde=True, color='blue', bins=30)
plt.xlabel('Prediction Error (LKR)')
plt.title('Error Distribution (Residuals)')

plt.tight_layout()
plt.show()