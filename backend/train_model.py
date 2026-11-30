import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

# 1. Dataset එක කියවීම
# 1. Dataset එක කියවීම (ප්‍රධාන ෆෝල්ඩරයෙන් ලබා ගැනීම සඳහා)
# 1. Dataset එක කියවීම
file_path = 'Urban_Crop_Yield_Dataset_ColomboKalutaraGampaha (1).csv'
df = pd.read_csv(file_path)


# 2. මිල ගණන් (Price per kg) එකතු කිරීම
price_dict = {
    'Tomato': 195,
    'Capsicum': 330,
    'Brinjal': 280,
    'Okra (Ladies Fingers)': 220,
    'Vigna unguiculata (Cowpea)': 400,
    'Chilli (Green)': 650,
    'Chilli (Dried)': 1200
}
df['Price_Per_Kg'] = df['Crop_English'].map(price_dict).fillna(250)

# 3. Data Augmentation මඟින් පුහුණු වීමට දත්ත වැඩි කර ගැනීම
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
                'District': dist,
                'Land_Perches': perch,
                'Crop_English': row['Crop_English'],
                'Variety_Type': row['Variety_Type'],
                'Target_Yield_Kg': yield_val,
                'Target_Value_LKR': value_val
            })

train_df = pd.DataFrame(augmented_data)

# 4. Features සහ Target වෙන් කිරීම
X = train_df[['District', 'Land_Perches', 'Crop_English', 'Variety_Type']]
y = train_df['Target_Value_LKR']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 5. Pipeline සැකසීම
preprocessor = ColumnTransformer(
    transformers=[
        ('cat', OneHotEncoder(handle_unknown='ignore'), ['District', 'Crop_English', 'Variety_Type'])
    ],
    remainder='passthrough'
)

model_pipeline = Pipeline(steps=[
    ('preprocessor', preprocessor),
    ('regressor', RandomForestRegressor(n_estimators=100, random_state=42))
])

# 6. Model එක Train කිරීම
print("⏳ Model එක Train වෙමින් පවතී...")
model_pipeline.fit(X_train, y_train)

# 7. Model එක 'crop_model.pkl' ලෙස Save කර ගැනීම
joblib.dump(model_pipeline, 'crop_model.pkl')
print("✅ Model එක සාර්ථකව Train වී 'crop_model.pkl' ලෙස Save විය!")