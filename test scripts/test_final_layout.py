#!/usr/bin/env python3
"""
Test script to verify final layout improvements:
1. Categories Visual column width consistency
2. All Transactions date formatting and autofilter
"""

import sys
import os
sys.path.append(os.path.abspath('.'))

from main import BankStatementAnalyzer
import openpyxl
from datetime import datetime
import pandas as pd

def test_layout_improvements():
    print("🔧 Testing Final Layout Improvements")
    print("=" * 50)
    
    # Create analyzer instance
    analyzer = BankStatementAnalyzer()
    
    # Load sample data
    try:
        analyzer.load_file("sample_bank_statement.csv")
        print("✅ Sample data loaded successfully")
    except:
        print("❌ Could not load sample data - creating synthetic data")
        # Create minimal test data
        import pandas as pd
        from datetime import datetime, timedelta
        
        dates = [(datetime(2024, 1, 1) + timedelta(days=i*30)).strftime('%d/%m/%Y') for i in range(6)]
        test_data = []
        for i, date in enumerate(dates):
            test_data.extend([
                [date, f"Transaction {i*2+1}", "Entertainment", -100.00],
                [date, f"Transaction {i*2+2}", "Food", -50.00]
            ])
        
        df = pd.DataFrame(test_data, columns=['Date', 'Description', 'Category', 'Amount'])
        analyzer.df = df
        print("✅ Synthetic test data created")
    
    # Test export
    output_file = "test_final_layout_export.xlsx"
    try:
        analyzer.export_to_excel(output_file)
        print(f"✅ Export completed: {output_file}")
        
        # Analyze the exported file
        workbook = openpyxl.load_workbook(output_file)
        
        # Check Categories Visual
        if "Categories Visual" in workbook.sheetnames:
            categories_sheet = workbook["Categories Visual"]
            print("\n📊 Categories Visual Analysis:")
            
            # Check headers in row 3
            headers = []
            for col in range(1, 9):  # A to H
                cell_value = categories_sheet.cell(row=3, column=col).value
                headers.append(cell_value)
            
            print(f"   Headers: {headers}")
            
            # Check column widths
            print("   Column widths:")
            for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']:
                width = categories_sheet.column_dimensions[col].width
                print(f"      {col}: {width}")
            
            # Check if month columns (C-H) have consistent widths
            month_widths = []
            for col in ['C', 'D', 'E', 'F', 'G', 'H']:
                width = categories_sheet.column_dimensions[col].width
                month_widths.append(width)
            
            if len(set(month_widths)) == 1:
                print("   ✅ All month columns have consistent width")
            else:
                print(f"   ❌ Month columns have inconsistent widths: {month_widths}")
        
        # Check All Transactions
        if "All Transactions" in workbook.sheetnames:
            all_trans_sheet = workbook["All Transactions"]
            print("\n📋 All Transactions Analysis:")
            
            # Check headers
            headers = []
            for col in range(1, 5):  # Assuming 4 columns
                cell_value = all_trans_sheet.cell(row=2, column=col).value
                headers.append(cell_value)
            
            print(f"   Headers (row 2): {headers}")
            
            # Check date formatting in first data row
            if all_trans_sheet.max_row > 2:
                date_cell = all_trans_sheet.cell(row=3, column=1)
                print(f"   First date cell value: {date_cell.value}")
                print(f"   First date cell type: {type(date_cell.value)}")
                print(f"   First date cell number format: {date_cell.number_format}")
            
            # Check autofilter
            if all_trans_sheet.auto_filter:
                print(f"   ✅ Autofilter applied: {all_trans_sheet.auto_filter.ref}")
            else:
                print("   ❌ No autofilter found")
        
        # File size check
        file_size = os.path.getsize(output_file)
        print(f"\n📁 File size: {file_size:,} bytes")
        
        if file_size > 10000:
            print("   ✅ File size suggests charts are included")
        else:
            print("   ⚠️ File size seems small for charts")
            
    except Exception as e:
        print(f"❌ Export failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_layout_improvements()
