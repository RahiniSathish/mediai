"""
Step 1: Upload Module - Simple validation and upload script
"""
import pandas as pd
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def validate_upload(file_path: str) -> dict:
    """
    Validate CSV file for medical inquiry data
    
    Required columns:
    - Description: Main text for AI to analyze
    - Trade_Name: Product identification (also accepts "Trade Name")
    - Country: Region pattern
    - Case_Created_On: Time trend (also accepts "Case Created On")
    - Reporter_Type: Doctor / Patient segmentation (also accepts "Reporter Type")
    """
    try:
        # Read CSV
        df = pd.read_csv(file_path)
        
        # Required columns (handle both formats: with space and underscore)
        required_cols = {
            "Description": ["Description"],
            "Trade_Name": ["Trade_Name", "Trade Name"],
            "Country": ["Country"],
            "Case_Created_On": ["Case_Created_On", "Case Created On"],
            "Reporter_Type": ["Reporter_Type", "Reporter Type"]
        }
        
        # Check for missing columns
        missing = []
        column_mapping = {}
        
        for required_name, possible_names in required_cols.items():
            found = False
            for possible_name in possible_names:
                if possible_name in df.columns:
                    column_mapping[required_name] = possible_name
                    found = True
                    break
            
            if not found:
                missing.append(required_name)
        
        if missing:
            return {
                "valid": False,
                "message": f"❌ Missing required columns: {missing}",
                "missing_columns": missing,
                "available_columns": list(df.columns)
            }
        
        # Basic data quality checks
        total_rows = len(df)
        null_counts = {}
        for required_name, actual_col in column_mapping.items():
            null_count = df[actual_col].isna().sum()
            if null_count > 0:
                null_counts[required_name] = null_count
        
        # Check for duplicates
        duplicate_count = df.duplicated().sum()
        
        # Validate date column
        date_col = column_mapping["Case_Created_On"]
        try:
            pd.to_datetime(df[date_col], errors='raise')
            date_valid = True
        except:
            date_valid = False
        
        # Prepare result
        result = {
            "valid": True,
            "message": "✅ File ready for AI analysis",
            "total_rows": total_rows,
            "column_mapping": column_mapping,
            "duplicate_rows": int(duplicate_count),
            "date_valid": date_valid
        }
        
        if null_counts:
            result["null_values"] = null_counts
            result["message"] += f" (Warning: {sum(null_counts.values())} null values found)"
        
        if duplicate_count > 0:
            result["message"] += f" (Warning: {duplicate_count} duplicate rows)"
        
        return result
        
    except FileNotFoundError:
        return {
            "valid": False,
            "message": f"❌ File not found: {file_path}"
        }
    except pd.errors.EmptyDataError:
        return {
            "valid": False,
            "message": "❌ File is empty"
        }
    except Exception as e:
        return {
            "valid": False,
            "message": f"❌ Error reading file: {str(e)}"
        }

def upload_and_validate(file_path: str):
    """
    Main function: Upload and validate CSV file
    """
    print(f"\n📁 Processing file: {file_path}\n")
    print("=" * 60)
    
    # Validate
    result = validate_upload(file_path)
    
    # Display results
    print(result["message"])
    print("=" * 60)
    
    if result["valid"]:
        print(f"\n📊 File Statistics:")
        print(f"   Total rows: {result['total_rows']}")
        print(f"   Duplicate rows: {result['duplicate_rows']}")
        print(f"   Date column valid: {result['date_valid']}")
        
        if "null_values" in result:
            print(f"\n⚠️  Null values found:")
            for col, count in result["null_values"].items():
                print(f"   {col}: {count}")
        
        print(f"\n✅ Data uploaded successfully!")
        print(f"\n📋 Column mapping:")
        for required, actual in result["column_mapping"].items():
            print(f"   {required} → {actual}")
        
        return True
    else:
        print(f"\n❌ Validation failed!")
        if "missing_columns" in result:
            print(f"\nMissing columns: {result['missing_columns']}")
            print(f"Available columns: {result.get('available_columns', [])}")
        return False

if __name__ == "__main__":
    # Default to sample file if no argument provided
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
    else:
        # Use sample file
        file_path = "data/sample/sample_inquiries.csv"
        if not os.path.exists(file_path):
            file_path = os.path.join(os.path.dirname(__file__), "..", "data", "sample", "sample_inquiries.csv")
    
    success = upload_and_validate(file_path)
    sys.exit(0 if success else 1)

