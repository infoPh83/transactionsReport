#!/usr/bin/env python3
"""
Simple analysis script to check our fixes
"""

import openpyxl

def analyze_fixes():
    try:
        wb = openpyxl.load_workbook('test_layout_improvements_output.xlsx')
        
        # Check Categories Visual
        if 'Categories Visual' in wb.sheetnames:
            sheet = wb['Categories Visual']
            print('📊 Categories Visual Analysis:')
            
            # Count images and check for duplicates
            num_images = len(sheet._images)
            print(f'   Images: {num_images}')
            
            image_positions = []
            for i, img in enumerate(sheet._images):
                if hasattr(img, 'anchor') and img.anchor and hasattr(img.anchor, '_from'):
                    pos = (img.anchor._from.col, img.anchor._from.row)
                    image_positions.append(pos)
                    print(f'   Image {i+1}: Column {pos[0]}, Row {pos[1]}')
            
            # Check for duplicates
            unique_positions = set(image_positions)
            if len(unique_positions) == len(image_positions):
                print('   ✅ No duplicate image positions!')
            else:
                print(f'   ❌ Found {len(image_positions) - len(unique_positions)} duplicate positions')
                
            # Check column widths
            print('   Column widths:')
            print(f'      A: {sheet.column_dimensions["A"].width}')
            print(f'      B: {sheet.column_dimensions["B"].width}')
            print(f'      C: {sheet.column_dimensions["C"].width}')
            
            # Check alignment
            sample_data_row = 7  # First category data row
            cell_b = sheet[f'B{sample_data_row}']
            cell_c = sheet[f'C{sample_data_row}']
            
            b_align = cell_b.alignment.horizontal if cell_b.alignment else 'None'
            c_align = cell_c.alignment.horizontal if cell_c.alignment else 'None'
            
            print(f'   Column B alignment: {b_align}')
            print(f'   Column C alignment: {c_align}')

        # Check All Transactions
        if 'All Transactions' in wb.sheetnames:
            sheet = wb['All Transactions']
            print('📋 All Transactions Analysis:')
            
            # Check column widths
            widths = {}
            for col in ['A', 'B', 'C', 'D', 'E']:
                widths[col] = sheet.column_dimensions[col].width
                header = sheet[f'{col}2'].value
                print(f'   {col} ({header}): {widths[col]}')
            
            # Check if Date column is reasonable
            if widths['A'] <= 15:
                print('   ✅ Date column width looks good')
            else:
                print(f'   ⚠️ Date column might be too wide: {widths["A"]}')

        print('✅ Analysis complete')
        
    except Exception as e:
        print(f'❌ Error: {e}')

if __name__ == "__main__":
    analyze_fixes()
