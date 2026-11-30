import os
import pandas as pd

# dataset ෆෝල්ඩරයේ ඇති ගොනු පරීක්ෂා කිරීම
dataset_path = '../dataset'
files = os.listdir(dataset_path)
print("Files found in dataset folder:", files)

# CSV ගොනුවක් තිබේ නම් එය කියවීම
csv_files = [f for f in files if f.endswith('.csv')]
if csv_files:
    file_to_read = os.path.join(dataset_path, csv_files[0])
    print(f"\n--- Reading dataset: {csv_files[0]} ---")
    df = pd.read_csv(file_to_read)
    
    print("\nColumns in your dataset:")
    print(df.columns.tolist())
    
    print("\nFirst 3 rows of data:")
    print(df.head(3))
else:
    print("No CSV files found in the dataset folder!")