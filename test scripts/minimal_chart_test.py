#!/usr/bin/env python3

import sys
import os
sys.path.append('.')

import pandas as pd
import openpyxl
from utils.reports import ReportExporter
from openpyxl.styles import Font

def minimal_chart_test():
    """Minimal test to debug chart creation"""
    
    print("🧪 Minimal Chart Creation Test...")
    
    # Create a simple workbook and sheet
    wb = openpyxl.Workbook()
    sheet = wb.active
    sheet.title = "Test Sheet"
    
    # Simple monthly data
    monthly_data = {
        '01/2024': -100.0,  # January 2024
        '02/2024': -150.0,  # February 2024
        '03/2024': -200.0   # March 2024
    }
    
    print(f"📊 Monthly data: {monthly_data}")
    
    # Create month columns (C, D, E)
    month_columns = ['C', 'D', 'E']
    uniform_width = 10.0
    
    # Set up basic sheet structure
    sheet['A1'] = 'Test Category'
    sheet['A1'].font = Font(bold=True)
    
    # Create ReportExporter
    exporter = ReportExporter()
    
    # Try to create a positive chart
    try:
        print("🎨 Attempting to create positive chart...")
        result = exporter._create_and_insert_chart_with_actual_widths(
            sheet=sheet,
            category_data=monthly_data,
            category_name="test_category",
            month_columns=month_columns,
            uniform_width=uniform_width,
            fixed_positive_row=5,
            fixed_negative_row=-1,  # No negative chart
            invertDisplay=True,
            disable_unified_logic=True
        )
        print(f"✅ Chart creation result: {result}")
        
    except Exception as e:
        print(f"❌ Chart creation failed: {e}")
        import traceback
        traceback.print_exc()
    
    # Check if any images were added
    print(f"📊 Total images in sheet: {len(sheet._images)}")
    
    # Save the test file
    wb.save('minimal_chart_test_output.xlsx')
    print("💾 Saved test file: minimal_chart_test_output.xlsx")

if __name__ == "__main__":
    minimal_chart_test()
