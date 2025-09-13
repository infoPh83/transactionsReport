#!/usr/bin/env python3
"""
Quick test to verify the date width fix
"""

import sys
import os
sys.path.append(os.path.abspath('.'))

from main import MyApp
import openpyxl
import pandas as pd

def test_date_width_fix():
    print("🔧 Testing Date Width Fix")
    print("=" * 30)
    
    # Create app instance
    app = MyApp()
    
    # Load the quick test data
    try:
        app.load_file("quick_test.csv")
        print("✅ Quick test data loaded")
    except Exception as e:
        print(f"❌ Could not load test data: {e}")
        return
    
    # Test export
    output_file = "test_date_width_fix.xlsx"
    try:
        app.export_to_excel(output_file)
        print(f"✅ Export completed: {output_file}")
        
        # Check the All Transactions sheet
        workbook = openpyxl.load_workbook(output_file)
        if "All Transactions" in workbook.sheetnames:
            sheet = workbook["All Transactions"]
            
            # Check Date column width
            date_width = sheet.column_dimensions['A'].width
            print(f"📋 Date column width: {date_width}")
            
            if date_width <= 15:
                print("✅ Date column width is reasonable!")
            else:
                print(f"❌ Date column still too wide: {date_width}")
        
    except Exception as e:
        print(f"❌ Export failed: {str(e)}")

if __name__ == "__main__":
    test_date_width_fix()
