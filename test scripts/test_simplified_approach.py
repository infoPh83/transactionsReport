#!/usr/bin/env python3
"""
Test the simplified approach:
1. Categories Visual with simple sequential layout (no charts)
2. All Transactions with fixed date width
"""

import sys
import os
sys.path.append(os.path.abspath('.'))

import pandas as pd
from datetime import datetime, timedelta
from utils.reports import ReportGenerator

def test_simplified_approach():
    print("Testing SIMPLIFIED approach - no charts, focus on layout and date width")
    print("=" * 70)
    
    # Create test data
    dates = [(datetime(2024, 1, 1) + timedelta(days=i*30)) for i in range(6)]
    test_data = []
    categories = ["bills", "grocery", "gym", "transport", "shopping"]
    
    for i, date in enumerate(dates):
        date_str = date.strftime('%d/%m/%Y')
        for j, category in enumerate(categories):
            # Create different patterns for testing
            if category == "bills":
                amount = -50.0 * (j + 1)  # Only negative
            elif category == "grocery": 
                amount = -75.0 if i % 2 == 0 else 100.0  # Both positive and negative
            elif category == "gym":
                amount = -30.0 * (j + 1)  # Only negative
            else:
                amount = 80.0 * (j + 1)  # Only positive
                
            test_data.append([date_str, f"Transaction {i*len(categories)+j+1}", category, amount])
    
    df = pd.DataFrame(test_data, columns=['Date', 'Description', 'My Cat', 'Amount'])
    print(f"Created {len(df)} test transactions")
    
    # Generate report
    output_file = "test_simplified.xlsx"
    print(f"Generating Excel report: {output_file}")
    
    try:
        report_generator = ReportGenerator()
        summary_data = report_generator.generate_category_summary(df)
        success = report_generator.export_to_excel(summary_data, output_file, source_data=df)
        
        if success:
            print(f"✅ Export completed: {output_file}")
            print("\nExpected results:")
            print("1. Categories Visual - clean sequential layout, no overlapping issues")
            print("2. All Transactions - Date column reasonable width (~12)")
            print("3. No chart creation errors")
        else:
            print("❌ Export failed")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_simplified_approach()
