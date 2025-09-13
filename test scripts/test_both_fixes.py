#!/usr/bin/env python3
"""
Test the two fixes:
1. Chart overlap fix (disable_unified_logic=True)
2. Date column width fix (special Date column handling)
"""

import sys
import os
sys.path.append(os.path.abspath('.'))

import pandas as pd
from datetime import datetime, timedelta
from utils.reports import ReportGenerator
import openpyxl

def test_both_fixes():
    print("🔧 Testing Chart Overlap and Date Width Fixes")
    print("=" * 60)
    
    # Create test data with dates that would cause width issues
    print("📊 Creating test data with problematic dates...")
    dates = [(datetime(2024, 1, 1) + timedelta(days=i*30)) for i in range(6)]
    test_data = []
    categories = ["Entertainment", "Food", "bills", "Transport", "Shopping"]
    
    for i, date in enumerate(dates):
        # Format date as datetime first, then let format function handle it
        date_str = date.strftime('%d/%m/%Y')
        for j, category in enumerate(categories):
            # Mix of positive and negative amounts to trigger both chart types
            amount = -100.00 * (j + 1) if j < 3 else 150.00 * j  
            test_data.append([date_str, f"Transaction {i*len(categories)+j+1}", category, amount])
    
    df = pd.DataFrame(test_data, columns=['Date', 'Description', 'My Cat', 'Amount'])
    print(f"✅ Created {len(df)} test transactions")
    print(f"   Sample date values: {df['Date'].head(3).tolist()}")
    
    # Create Excel report
    output_file = "test_both_fixes_output.xlsx"
    print(f"📝 Generating Excel report: {output_file}")
    
    try:
        report_generator = ReportGenerator()
        summary_data = report_generator.generate_category_summary(df)
        success = report_generator.export_to_excel(summary_data, output_file, source_data=df)
        
        if success:
            print(f"✅ Export completed successfully: {output_file}")
            
            # Analyze results
            workbook = openpyxl.load_workbook(output_file)
            
            # Check Categories Visual for overlapping images
            if "Categories Visual" in workbook.sheetnames:
                categories_sheet = workbook["Categories Visual"]
                num_images = len(categories_sheet._images)
                print(f"\n📊 Categories Visual Analysis:")
                print(f"   Total images: {num_images}")
                
                # Check for overlapping positions
                positions = []
                for i, img in enumerate(categories_sheet._images):
                    anchor = img.anchor
                    pos = f"Row {anchor._from.row + 1}, Col {anchor._from.col + 1}"
                    positions.append(pos)
                    print(f"   Image {i}: {pos}")
                
                duplicates = [pos for pos in positions if positions.count(pos) > 1]
                if duplicates:
                    print(f"   ❌ STILL FOUND OVERLAPPING IMAGES: {set(duplicates)}")
                else:
                    print(f"   ✅ No overlapping images - chart overlap FIXED!")
            
            # Check All Transactions date width
            if "All Transactions" in workbook.sheetnames:
                transactions_sheet = workbook["All Transactions"]
                date_col_width = transactions_sheet.column_dimensions['A'].width
                print(f"\n📅 All Transactions Analysis:")
                print(f"   Date column width: {date_col_width}")
                
                # Check if it's reasonable (should be around 12-14 for dd/mm/yyyy + padding)
                expected_width = len('01/01/2024') + 2  # 10 + 2 = 12
                if date_col_width <= expected_width + 2:  # Allow some tolerance
                    print(f"   ✅ Date column width FIXED! (expected ~{expected_width}, got {date_col_width})")
                else:
                    print(f"   ❌ Date column still too wide (expected ~{expected_width}, got {date_col_width})")
                
                # Check actual cell content
                date_sample = transactions_sheet['A3'].value
                print(f"   Sample date value: '{date_sample}' (type: {type(date_sample)})")
            
            print(f"\n🎉 Test completed - check {output_file} for full results")
            
        else:
            print("❌ Export failed")
            
    except Exception as e:
        print(f"❌ Error during export: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_both_fixes()
