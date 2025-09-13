#!/usr/bin/env python3
"""
Simple test to verify chart overlap and date width fixes
"""

import sys
import os
sys.path.append(os.path.abspath('.'))

import pandas as pd
from datetime import datetime, timedelta
from utils.reports import ReportGenerator

def test_final_fixes():
    print("Testing Chart Overlap and Date Width Fixes")
    print("=" * 50)
    
    # Create test data that will trigger both issues
    dates = [(datetime(2024, 1, 1) + timedelta(days=i*30)) for i in range(6)]
    test_data = []
    categories = ["bills", "grocery", "gym", "transport", "shopping"]
    
    for i, date in enumerate(dates):
        date_str = date.strftime('%d/%m/%Y')
        for j, category in enumerate(categories):
            # Mix of positive and negative amounts 
            # bills: negative, grocery: both, gym: negative, transport: positive, shopping: positive
            if category == "bills":
                amount = -50.0 * (j + 1)
            elif category == "grocery":
                amount = -75.0 if i % 2 == 0 else 100.0  # Both positive and negative
            elif category == "gym":
                amount = -30.0 * (j + 1)
            else:
                amount = 80.0 * (j + 1)
                
            test_data.append([date_str, f"Transaction {i*len(categories)+j+1}", category, amount])
    
    df = pd.DataFrame(test_data, columns=['Date', 'Description', 'My Cat', 'Amount'])
    print(f"Created {len(df)} test transactions")
    
    # Generate report
    output_file = "test_final_fixes.xlsx"
    print(f"Generating Excel report: {output_file}")
    
    try:
        report_generator = ReportGenerator()
        summary_data = report_generator.generate_category_summary(df)
        success = report_generator.export_to_excel(summary_data, output_file, source_data=df)
        
        if success:
            print(f"Export completed: {output_file}")
            print("Please check manually:")
            print("1. Categories Visual - no overlapping charts")
            print("2. All Transactions - Date column reasonable width (~12)")
        else:
            print("Export failed")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_final_fixes()
