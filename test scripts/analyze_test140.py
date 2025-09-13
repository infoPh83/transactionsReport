#!/usr/bin/env python3
"""
Analyze test140.xlsx to understand the chart overlap and date width issues
"""

import openpyxl

def analyze_test140():
    try:
        wb = openpyxl.load_workbook('my reports/test140.xlsx')
        
        # Check Categories Visual
        if 'Categories Visual' in wb.sheetnames:
            sheet = wb['Categories Visual']
            print('📊 Categories Visual Analysis (test140):')
            
            # Count images and check positions
            num_images = len(sheet._images)
            print(f'   Images: {num_images}')
            
            for i, img in enumerate(sheet._images):
                if hasattr(img, 'anchor') and img.anchor and hasattr(img.anchor, '_from'):
                    pos = (img.anchor._from.col, img.anchor._from.row)
                    # Convert to 1-based row for clarity
                    row_1based = pos[1] + 1
                    print(f'   Image {i+1}: Column {pos[0]}, Row {row_1based}')
            
            print()
            # Check some data rows to see if they overlap with charts
            print('   Data rows:')
            for row in [7, 11, 15, 19, 23]:
                if row <= sheet.max_row:
                    cell_a = sheet[f'A{row}'].value
                    cell_b = sheet[f'B{row}'].value
                    cell_c = sheet[f'C{row}'].value
                    print(f'     Row {row}: A="{cell_a}" B="{cell_b}" C="{cell_c}"')

        # Check All Transactions
        if 'All Transactions' in wb.sheetnames:
            sheet = wb['All Transactions']
            print('\n📋 All Transactions Analysis (test140):')
            
            # Check first few rows to see the header structure
            print('   First few rows:')
            for row in [1, 2, 3]:
                if row <= sheet.max_row:
                    cell_a = sheet[f'A{row}'].value
                    print(f'     Row {row}: A="{cell_a}"')
            
            # Check Date column width
            date_width = sheet.column_dimensions['A'].width
            print(f'   Date column width: {date_width}')

        print('\n✅ Analysis complete')
        
    except Exception as e:
        print(f'❌ Error: {e}')
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    analyze_test140()
