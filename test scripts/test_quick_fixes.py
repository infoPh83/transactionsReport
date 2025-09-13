#!/usr/bin/env python3
"""
Quick test to verify chart positioning and date width fixes
"""

import sys
import os
sys.path.append(os.path.abspath('.'))

import pandas as pd
from datetime import datetime, timedelta
from utils.reports import ReportGenerator
import openpyxl

def test_fixes():
    print("🔧 Testing Chart Positioning and Date Width Fixes")
    print("=" * 50)
    
    # Create test data
    print("📊 Creating test data...")
    dates = [(datetime(2024, 1, 1) + timedelta(days=i*30)).strftime('%d/%m/%Y') for i in range(6)]
    test_data = []
    categories = ["Entertainment", "Food", "bills", "Transport", "Shopping"]
    
    for i, date in enumerate(dates):
        for j, category in enumerate(categories):
            # Mix of positive and negative amounts to trigger chart overlap scenario
            amount = -100.00 * (j + 1) if j < 3 else 150.00 * j  
            test_data.append([date, f"Transaction {i*len(categories)+j+1}", category, amount])
    
    df = pd.DataFrame(test_data, columns=['Date', 'Description', 'My Cat', 'Amount'])
    print(f"✅ Created {len(df)} test transactions")
    
    # Create Excel report
    output_file = "test_quick_fixes_output.xlsx"
    print(f"📝 Generating Excel report: {output_file}")
    
    try:
        report_generator = ReportGenerator()
        summary_data = report_generator.generate_category_summary(df)
        success = report_generator.export_to_excel(summary_data, output_file, source_data=df)
        
        if success:
            print(f"✅ Export completed successfully: {output_file}")
            
            # Quick analysis
            workbook = openpyxl.load_workbook(output_file)
            
            # Check Categories Visual
            if "Categories Visual" in workbook.sheetnames:
                categories_sheet = workbook["Categories Visual"]
                num_images = len(categories_sheet._images)
                print(f"📊 Categories Visual: {num_images} images found")
                
                # Check image positions
                positions = []
                for img in categories_sheet._images:
                    anchor = img.anchor
                    pos = f"Row {anchor._from.row + 1}, Col {anchor._from.col + 1}"
                    positions.append(pos)
                
                print(f"   Image positions: {positions}")
                if len(set(positions)) == len(positions):
                    print("✅ No duplicate image positions found")
                else:
                    print("❌ Duplicate image positions detected")
            
            # Check All Transactions
            if "All Transactions" in workbook.sheetnames:
                transactions_sheet = workbook["All Transactions"]
                date_col_width = transactions_sheet.column_dimensions['A'].width
                print(f"📅 All Transactions Date column width: {date_col_width}")
                
                # Check actual date values
                date_val = transactions_sheet['A3'].value
                print(f"   Sample date value: {date_val} (type: {type(date_val)})")
            
            print(f"\n🎉 Test completed - check {output_file} for results")
            
        else:
            print("❌ Export failed")
            
    except Exception as e:
        print(f"❌ Error during export: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_fixes()
