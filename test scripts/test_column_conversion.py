#!/usr/bin/env python3

import sys
sys.path.append('.')

from openpyxl.utils import column_index_from_string

def test_column_conversion():
    """Test the column letter to number conversion"""
    
    month_columns = ['C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K']
    
    print("🧪 Testing column conversion logic...")
    print(f"Month columns: {month_columns}")
    
    # Test the conversion logic that's now in the chart insertion function
    if isinstance(month_columns[0], str):
        start_col_letter = month_columns[0]  # First month column letter
        end_col_letter = month_columns[-1]   # Last month column letter
        # Convert letters to numbers for calculations
        start_col = column_index_from_string(start_col_letter)
        end_col = column_index_from_string(end_col_letter)
        
        print(f"✅ Start: {start_col_letter} → {start_col}")
        print(f"✅ End: {end_col_letter} → {end_col}")
        
        # Test the math operations that were failing
        start_col_idx = start_col - 1
        end_col_idx = end_col - 1
        
        print(f"✅ Index calculations: {start_col_idx}, {end_col_idx}")
        print(f"✅ Column conversion fix should work!")
    else:
        print("❌ Unexpected column format")

if __name__ == "__main__":
    test_column_conversion()
