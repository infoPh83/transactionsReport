#!/usr/bin/env python3
"""
Test script to verify all fixes:
1. Chart duplication issue (should be fixed by skipping unified logic)
2. All Transactions column width improvements
3. Categories Visual center alignment for monthly values and column B
4. Auto-width for columns A and B in Categories Visual
"""

import sys
import os
sys.path.append(os.path.abspath('.'))

from main import MyApp
import openpyxl
from datetime import datetime
import pandas as pd

def test_all_fixes():
    print("🔧 Testing All Fixes")
    print("=" * 50)
    
    # Create app instance
    app = MyApp()
    
    # Load sample data
    try:
        app.load_file("sample_bank_statement.csv")
        print("✅ Sample data loaded successfully")
    except:
        print("❌ Could not load sample data - creating synthetic data")
        # Create minimal test data
        import pandas as pd
        from datetime import datetime, timedelta
        
        dates = [(datetime(2024, 1, 1) + timedelta(days=i*30)).strftime('%d/%m/%Y') for i in range(6)]
        test_data = []
        categories = ["Entertainment", "Food", "bills", "Transport", "Shopping"]
        for i, date in enumerate(dates):
            for j, category in enumerate(categories):
                # Mix of positive and negative amounts
                amount = -100.00 * (j + 1) if j < 3 else 150.00 * j  # First 3 categories negative, last 2 positive
                test_data.append([date, f"Transaction {i*len(categories)+j+1}", category, amount])
        
        df = pd.DataFrame(test_data, columns=['Date', 'Description', 'Category', 'Amount'])
        app.df = df
        print("✅ Synthetic test data created with mixed positive/negative amounts")
    
    # Test export
    output_file = "test_all_fixes_output.xlsx"
    try:
        app.export_to_excel(output_file)
        print(f"✅ Export completed: {output_file}")
        
        # Analyze the exported file
        workbook = openpyxl.load_workbook(output_file)
        
        # Check Categories Visual
        if "Categories Visual" in workbook.sheetnames:
            categories_sheet = workbook["Categories Visual"]
            print("\n📊 Categories Visual Analysis:")
            
            # Check for duplicate charts (count images)
            num_images = len(categories_sheet._images)
            print(f"   Number of images: {num_images}")
            
            # Check image positions to detect duplicates
            image_positions = {}
            for i, img in enumerate(categories_sheet._images):
                try:
                    if hasattr(img, 'anchor') and img.anchor and hasattr(img.anchor, '_from'):
                        anchor_info = img.anchor._from
                        position = (anchor_info.col, anchor_info.row)
                        if position in image_positions:
                            image_positions[position] += 1
                            print(f"   ❌ DUPLICATE: Image {i+1} at position {position} (count: {image_positions[position]})")
                        else:
                            image_positions[position] = 1
                            print(f"   ✅ Image {i+1} at position {position}")
                except Exception as e:
                    print(f"   ⚠️ Could not read image {i+1} position: {e}")
            
            # Check duplicates summary
            duplicates = [pos for pos, count in image_positions.items() if count > 1]
            if duplicates:
                print(f"   ❌ Found {len(duplicates)} duplicate positions: {duplicates}")
            else:
                print("   ✅ No duplicate image positions found!")
            
            # Check column widths
            print("   Column widths:")
            col_a_width = categories_sheet.column_dimensions['A'].width
            col_b_width = categories_sheet.column_dimensions['B'].width
            col_c_width = categories_sheet.column_dimensions['C'].width
            
            print(f"      A (Category): {col_a_width} (should be auto-width)")
            print(f"      B (Avg/Month): {col_b_width} (should be auto-width)")
            print(f"      C (First month): {col_c_width} (should be uniform with other months)")
            
            # Check alignment - sample a data row
            sample_row = None
            for row_num in range(5, categories_sheet.max_row + 1):
                if categories_sheet[f'A{row_num}'].value and not str(categories_sheet[f'A{row_num}'].value).endswith('- OUT') and not str(categories_sheet[f'A{row_num}'].value).endswith('- IN'):
                    sample_row = row_num
                    break
            
            if sample_row:
                print(f"   Checking alignment in sample data row {sample_row}:")
                
                # Check column B alignment
                b_cell = categories_sheet[f'B{sample_row}']
                b_alignment = b_cell.alignment.horizontal if b_cell.alignment else "None"
                print(f"      B{sample_row} alignment: {b_alignment} (should be 'center')")
                
                # Check monthly value alignment (sample column C)
                c_cell = categories_sheet[f'C{sample_row}']
                c_alignment = c_cell.alignment.horizontal if c_cell.alignment else "None"
                print(f"      C{sample_row} alignment: {c_alignment} (should be 'center')")
        
        # Check All Transactions
        if "All Transactions" in workbook.sheetnames:
            all_trans_sheet = workbook["All Transactions"]
            print("\n📋 All Transactions Analysis:")
            
            # Check column widths
            print("   Column widths:")
            for col in ['A', 'B', 'C', 'D', 'E']:
                width = all_trans_sheet.column_dimensions[col].width
                col_name = all_trans_sheet[f'{col}2'].value  # Header in row 2
                print(f"      {col} ({col_name}): {width}")
            
            # Check date formatting
            if all_trans_sheet.max_row > 2:
                date_cell = all_trans_sheet.cell(row=3, column=1)
                print(f"   Date formatting:")
                print(f"      Value: {date_cell.value} (type: {type(date_cell.value)})")
                print(f"      Number format: {date_cell.number_format}")
            
            # Check autofilter
            if all_trans_sheet.auto_filter:
                print(f"   ✅ Autofilter: {all_trans_sheet.auto_filter.ref}")
            else:
                print("   ❌ No autofilter found")
        
        # File size check
        file_size = os.path.getsize(output_file)
        print(f"\n📁 File size: {file_size:,} bytes")
        
        print(f"\n✅ Analysis complete - check results above for any remaining issues")
            
    except Exception as e:
        print(f"❌ Export failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_all_fixes()
