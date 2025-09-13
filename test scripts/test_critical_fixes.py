#!/usr/bin/env python3
"""
Test the two critical fixes:
1. Chart positioning fix (disable smart positioning for Categories Visual)
2. Date column width fix (use actual Excel cell values after formatting)
"""

import sys
import os
sys.path.append(os.path.abspath('.'))

import pandas as pd
from datetime import datetime, timedelta
from utils.reports import ReportGenerator
import openpyxl

def test_critical_fixes():
    print("🔧 Testing Critical Fixes for Chart Positioning and Date Width")
    print("=" * 70)
    
    # Create test data that matches the problematic scenario
    print("📊 Creating test data matching real scenario...")
    dates = [(datetime(2024, 3, 1) + timedelta(days=i*7)) for i in range(12)]  # 12 weeks of data
    test_data = []
    
    # Create categories that match the problematic pattern:
    # - Some with both positive and negative (like grocery) 
    # - Some with negative only (like gym)
    categories_data = [
        ("grocery", [100, -150, 80, -200, 120, -180]),      # Both positive and negative
        ("gym", [-50, -50, -50, -50, -50, -50]),            # Negative only (problematic case)
        ("rent", [-800, -800, 0, 0, 0, 0]),                 # Mostly negative 
        ("income", [2000, 2000, 2000, 2000, 2000, 2000]),  # Positive only
    ]
    
    for date in dates:
        date_str = date.strftime('%d/%m/%Y')
        for category, amounts in categories_data:
            amount = amounts[len(test_data) % len(amounts)]  # Cycle through amounts
            test_data.append([date_str, f"Transaction for {category}", category, amount])
    
    df = pd.DataFrame(test_data, columns=['Date', 'Description', 'My Cat', 'Amount'])
    print(f"✅ Created {len(df)} test transactions")
    print(f"   Categories: {df['My Cat'].unique()}")
    print(f"   Sample date values: {df['Date'].head(3).tolist()}")
    
    # Create Excel report
    output_file = "test_critical_fixes_output.xlsx"
    print(f"📝 Generating Excel report: {output_file}")
    
    try:
        report_generator = ReportGenerator()
        summary_data = report_generator.generate_category_summary(df)
        success = report_generator.export_to_excel(summary_data, output_file, source_data=df)
        
        if success:
            print(f"✅ Export completed successfully: {output_file}")
            
            # Analyze results
            workbook = openpyxl.load_workbook(output_file)
            
            # Check Categories Visual for chart positioning issues
            if "Categories Visual" in workbook.sheetnames:
                categories_sheet = workbook["Categories Visual"]
                num_images = len(categories_sheet._images)
                print(f"\n📊 Categories Visual Analysis:")
                print(f"   Total images: {num_images}")
                
                # Map charts to categories
                category_rows = {}
                chart_positions = {}
                
                # Find category rows
                for row in range(1, 50):
                    cell_value = categories_sheet[f'A{row}'].value
                    if cell_value and isinstance(cell_value, str) and cell_value.strip():
                        if row > 4 and cell_value not in ['Category', 'Monthly Average']:
                            category_rows[row] = cell_value
                
                # Find chart positions
                for i, img in enumerate(categories_sheet._images):
                    anchor = img.anchor
                    chart_row = anchor._from.row + 1
                    chart_positions[i] = chart_row
                    print(f"   Chart {i}: Row {chart_row}")
                
                print(f"   Categories found: {category_rows}")
                
                # Check for overlapping positions
                position_counts = {}
                for chart_id, pos in chart_positions.items():
                    if pos not in position_counts:
                        position_counts[pos] = []
                    position_counts[pos].append(chart_id)
                
                overlaps = {pos: charts for pos, charts in position_counts.items() if len(charts) > 1}
                if overlaps:
                    print(f"   ❌ CHART OVERLAPS DETECTED:")
                    for pos, charts in overlaps.items():
                        print(f"      Row {pos}: Charts {charts}")
                else:
                    print(f"   ✅ No chart overlaps - positioning FIXED!")
                
                # Specific check for gym positioning
                gym_rows = [row for row, name in category_rows.items() if 'gym' in name.lower()]
                if gym_rows:
                    gym_row = gym_rows[0]
                    nearby_charts = [chart_id for chart_id, pos in chart_positions.items() 
                                   if abs(pos - gym_row) <= 4]
                    print(f"   🎯 Gym category at row {gym_row}, nearby charts: {nearby_charts}")
            
            # Check All Transactions date width
            if "All Transactions" in workbook.sheetnames:
                transactions_sheet = workbook["All Transactions"]
                date_col_width = transactions_sheet.column_dimensions['A'].width
                print(f"\n📅 All Transactions Analysis:")
                print(f"   Date column width: {date_col_width}")
                
                # Check if it's reasonable (should be around 12-14 for dd/mm/yyyy + padding)
                expected_width = len('01/01/2024') + 2  # 10 + 2 = 12
                if date_col_width <= expected_width + 3:  # Allow some tolerance
                    print(f"   ✅ Date column width FIXED! (expected ~{expected_width}, got {date_col_width})")
                else:
                    print(f"   ❌ Date column still too wide (expected ~{expected_width}, got {date_col_width})")
                
                # Check actual cell content in various rows
                print(f"   Sample date values from Excel:")
                for row in [3, 4, 5]:
                    date_val = transactions_sheet[f'A{row}'].value
                    print(f"      Row {row}: '{date_val}' (type: {type(date_val)})")
            
            print(f"\n🎉 Analysis completed - check {output_file} for detailed results")
            
        else:
            print("❌ Export failed")
            
    except Exception as e:
        print(f"❌ Error during export: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_critical_fixes()
