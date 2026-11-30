import os
import pandas as pd

print("=== Dataset Inspection & Crop Details ===")

# dataset ෆෝල්ඩරය ඇති විවිධ තැන් පරීක්ෂා කිරීම (Path Safety)
possible_paths = [
    'frontend/dataset', 
    './frontend/dataset', 
    '../frontend/dataset', 
    'dataset', 
    '../dataset'
]

dataset_path = None
for p in possible_paths:
    if os.path.exists(p):
        dataset_path = p
        break

print(f"Dataset folder located at: {dataset_path}")

if dataset_path and os.path.exists(dataset_path):
    files = os.listdir(dataset_path)
    print(f"Files found in dataset folder: {files}\n")
    
    for f in files:
        filepath = os.path.join(dataset_path, f)
        
        if f.endswith('.csv'):
            print(f"========================================")
            print(f"Reading CSV: {f}")
            print(f"========================================")
            df = pd.read_csv(filepath)
            print(f"Total Rows & Columns: {df.shape}")
            print("Columns:", df.columns.tolist())
            print("\nFirst 3 rows of data:")
            print(df.head(3))
            print("\n")
            
        elif f.endswith(('.xlsx', '.xls')):
            print(f"========================================")
            print(f"Reading Excel: {f}")
            print(f"========================================")
            xl = pd.ExcelFile(filepath)
            print("Excel Sheets:", xl.sheet_names)
            for sheet in xl.sheet_names:
                df_sheet = xl.parse(sheet)
                print(f"Sheet '{sheet}' Shape: {df_sheet.shape}")
                print(f"Columns:", df_sheet.columns.tolist())
                print(df_sheet.head(3))
                print("\n")
else:
    print("Dataset folder could not be found!")