#!/usr/bin/env python3
"""
Analyze test145.xlsx to identify the remaining chart overlap and date width issues
"""

import openpyxl
from datetime import datetime

def analyze_test145():
    print("Analyzing test145.xlsx for remaining issues")
    print("=" * 60)
    
    try:
        workbook = openpyxl.load_workbook("my reports/test145.xlsx")
        print(f"Loaded test145.xlsx with {len(workbook.sheetnames)} sheets")
        
        # Issue 1: Chart overlap at row 17
        if "Categories Visual" in workbook.sheetnames:
            categories_sheet = workbook["Categories Visual"]
            print(f"\nCategories Visual Analysis:")
            print(f"   Total images: {len(categories_sheet._images)}")
            
            # Analyze all image positions
            image_data = []
            for i, img in enumerate(categories_sheet._images):
                anchor = img.anchor
                from_row = anchor._from.row + 1  # Convert to 1-based
                from_col = anchor._from.col + 1
                
                image_info = {
                    'index': i,
                    'row': from_row,
                    'col': from_col,
                    'position': f"Row {from_row}, Col {from_col}"
                }
                image_data.append(image_info)
                print(f"   Image {i}: {image_info['position']}")
            
            # Check for overlapping positions
            positions = [img['position'] for img in image_data]
            position_counts = {}
            for pos in positions:
                position_counts[pos] = position_counts.get(pos, 0) + 1
            
            overlaps = {pos: count for pos, count in position_counts.items() if count > 1}
            if overlaps:
                print(f"   OVERLAPPING IMAGES:")
                for pos, count in overlaps.items():
                    print(f"      {pos}: {count} images")
                    # Find which images overlap
                    overlapping_images = [img['index'] for img in image_data if img['position'] == pos]
                    print(f"         Images: {overlapping_images}")
            else:
                print(f"   No overlapping images detected")
            
            # Check rows around 17 specifically
            print(f"\n   Focus on Row 17 area:")
            for row in range(15, 25):
                cell_value = categories_sheet[f'A{row}'].value
                if cell_value:
                    print(f"   Row {row}: '{cell_value}'")
                
                # Check if any images are at this row
                images_at_row = [img for img in image_data if img['row'] == row]
                if images_at_row:
                    print(f"      Images at row {row}: {[img['index'] for img in images_at_row]}")
        
        # Issue 2: Date column width
        if "All Transactions" in workbook.sheetnames:
            transactions_sheet = workbook["All Transactions"]
            print(f"\nAll Transactions Analysis:")
            
            # Check Date column (A) width
            date_col_width = transactions_sheet.column_dimensions['A'].width
            print(f"   Date column (A) width: {date_col_width}")
            
            # Check first few rows to understand the data structure
            print(f"   First 5 rows content:")
            for row in range(1, 6):
                a_val = transactions_sheet[f'A{row}'].value
                b_val = transactions_sheet[f'B{row}'].value if transactions_sheet[f'B{row}'].value else ""
                print(f"   Row {row}: A='{a_val}', B='{b_val}'")
            
            # Check if dates are properly formatted
            print(f"   Date formatting analysis:")
            for row in range(3, 8):  # Check data rows
                cell = transactions_sheet[f'A{row}']
                if cell.value:
                    print(f"   Row {row}: Value='{cell.value}' Type={type(cell.value)} Format='{cell.number_format}'")
            
            # Calculate what the width should be
            sample_date = "01/01/2024"
            estimated_width = len(sample_date) + 2  # With padding
            print(f"   Expected width for '{sample_date}': {estimated_width}")
            print(f"   Current vs expected: {date_col_width} vs {estimated_width}")
            
            if date_col_width > estimated_width * 1.5:
                print(f"   ISSUE: Date column is still too wide")
            else:
                print(f"   OK: Date column width seems reasonable")
        
        print(f"\nDETAILED DIAGNOSIS:")
        
        # Chart positioning diagnosis
        if overlaps:
            print(f"CHART OVERLAP ISSUE:")
            print(f"   Problem: Multiple charts at same position")
            for pos, count in overlaps.items():
                print(f"   Location: {pos} has {count} charts")
            print(f"   Root cause: Chart positioning logic not calculating unique rows")
        
        # Date width diagnosis  
        if 'date_col_width' in locals() and date_col_width > estimated_width * 1.5:
            print(f"DATE WIDTH ISSUE:")
            print(f"   Problem: Width calculation not using display format")
            print(f"   Current: {date_col_width}, Expected: ~{estimated_width}")
            print(f"   Root cause: Auto-width calculation happening before or using wrong values")
        
    except Exception as e:
        print(f"Error analyzing test145.xlsx: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    analyze_test145()
