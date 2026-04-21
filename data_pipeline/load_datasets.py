import os
import glob
import pandas as pd

def load_and_combine_data(input_dir, output_file):
    print(f"Loading CSV files from {input_dir}...")
    csv_files = glob.glob(os.path.join(input_dir, "*.csv"))
    
    if not csv_files:
        print("No CSV files found.")
        return
    
    dataframes = []
    for file in csv_files:
        print(f"Reading {os.path.basename(file)}...")
        try:
            # low_memory=False to avoid DtypeWarnings on large files, and read chunks if necessary
            # We'll read all into memory and concat as instructed
            df = pd.read_csv(file, low_memory=False)
            
            # Drop duplicates and NAs early to save memory
            print(f"  Removing duplicates from {os.path.basename(file)}...")
            df = df.drop_duplicates()
            
            print(f"  Removing missing values from {os.path.basename(file)}...")
            df = df.dropna()
            
            dataframes.append(df)
        except Exception as e:
            print(f"Error reading {file}: {e}")
    
    print("Combining datasets...")
    # Concatenate all dataframes
    combined_df = pd.concat(dataframes, ignore_index=True)
    
    initial_rows = len(combined_df)
    print(f"Total rows after combining cleaned chunks: {initial_rows}")
    
    # We can try to drop cross-file duplicates, but it might OOM. 
    # Let's try it, but catch memory errors if possible.
    print("Removing cross-file duplicates...")
    try:
        combined_df = combined_df.drop_duplicates()
    except MemoryError:
        print("Memory limit reached during cross-file deduplication. Skipping global deduplication.")
    
    print("Removing missing values...")
    # If the CSVs have different schemas, dropping NA might drop everything.
    # Let's ensure we only drop rows where ALL values are NA, or subset based on the required columns if we knew them.
    # For now, drop rows that have ANY missing value as per standard 'remove missing values' instruction
    combined_df = combined_df.dropna()
    
    final_rows = len(combined_df)
    print(f"Total rows after cleaning: {final_rows} (Removed {initial_rows - final_rows})")
    
    print(f"Saving merged dataset to {output_file}...")
    combined_df.to_csv(output_file, index=False)
    print("Dataset saved successfully.")

if __name__ == "__main__":
    input_directory = r"C:\Users\KAUSTAV\OneDrive\Desktop\NetWokie\datasets"
    output_filepath = r"C:\Users\KAUSTAV\OneDrive\Desktop\NetWokie\NetWokie-AI\datasets\processed_dataset.csv"
    
    # ensure output dir exists
    os.makedirs(os.path.dirname(output_filepath), exist_ok=True)
    
    load_and_combine_data(input_directory, output_filepath)
