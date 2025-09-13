#!/usr/bin/env python3
"""
Analyze test142.xlsx to identify the two remaining issues:
1. White image overlapping "bills - IN" chart in Categories Visual
2. Date column too wide in All Transactions
"""

import openpyxl
from datetime import datetime

def analyze_test142():
    print("🔍 Analyzing test143.xlsx for remaining issues")
    print("=" * 60)
    
    try:
        workbook = openpyxl.load_workbook("my reports/test143.xlsx")
        print(f"✅ Loaded test143.xlsx with {len(workbook.sheetnames)} sheets")
        
        # Issue 1: Categories Visual overlapping image
        if "Categories Visual" in workbook.sheetnames:
            categories_sheet = workbook["Categories Visual"]
            print(f"\n📊 Categories Visual Analysis:")
            print(f"   Total images: {len(categories_sheet._images)}")
            
            # Analyze image positions and sizes
            image_data = []
            for i, img in enumerate(categories_sheet._images):
                anchor = img.anchor
                from_row = anchor._from.row + 1  # Convert to 1-based
                from_col = anchor._from.col + 1
                to_row = anchor._to.row + 1 if hasattr(anchor, '_to') and anchor._to else "N/A"
                to_col = anchor._to.col + 1 if hasattr(anchor, '_to') and anchor._to else "N/A"
                
                image_info = {
                    'index': i,
                    'from_pos': f"Row {from_row}, Col {from_col}",
                    'to_pos': f"Row {to_row}, Col {to_col}" if to_row != "N/A" else "N/A",
                    'anchor_type': type(anchor).__name__
                }
                image_data.append(image_info)
                
                print(f"   Image {i}: {image_info['from_pos']} -> {image_info['to_pos']} ({image_info['anchor_type']})")
            
            # Check for overlapping positions
            positions = [img['from_pos'] for img in image_data]
            duplicates = [pos for pos in positions if positions.count(pos) > 1]
            # Find category rows and their data structure
            print(f"\n📋 Category Data Structure Analysis:")
            category_data = {}
            for row in range(1, 50):  # Search first 50 rows
                cell_value = categories_sheet[f'A{row}'].value
                if cell_value and isinstance(cell_value, str) and cell_value.strip():
                    # Skip headers
                    if row <= 4 or cell_value in ['Category', 'Monthly Average']:
                        continue
                    
                    category_data[row] = cell_value
                    print(f"   Row {row}: '{cell_value}'")
            
            # Analyze chart positioning relative to categories
            print(f"\n🎯 Chart Positioning Analysis:")
            for img_info in image_data:
                chart_row = int(img_info['from_pos'].split('Row ')[1].split(',')[0])
                
                # Find which category this chart might belong to
                closest_category_row = None
                closest_category_name = None
                min_distance = float('inf')
                
                for cat_row, cat_name in category_data.items():
                    distance = abs(chart_row - cat_row)
                    if distance < min_distance:
                        min_distance = distance
                        closest_category_row = cat_row
                        closest_category_name = cat_name
                
                print(f"   Chart at Row {chart_row} -> Closest category: '{closest_category_name}' at Row {closest_category_row} (distance: {min_distance})")
            
            # Look for specific "gym" and "Grocery" issue
            grocery_row = None
            gym_row = None
            for row, name in category_data.items():
                if "grocery" in name.lower():
                    grocery_row = row
                elif "gym" in name.lower():
                    gym_row = row
            
            if grocery_row and gym_row:
                print(f"\n🔍 Specific Issue Analysis:")
                print(f"   Grocery category at row {grocery_row}")
                print(f"   Gym category at row {gym_row}")
                
                # Check charts between these rows
                charts_in_range = []
                for img_info in image_data:
                    chart_row = int(img_info['from_pos'].split('Row ')[1].split(',')[0])
                    if grocery_row <= chart_row <= gym_row + 4:  # Include some buffer
                        charts_in_range.append((chart_row, img_info['index']))
                
                print(f"   Charts in range {grocery_row}-{gym_row+4}: {charts_in_range}")
                
                # Expected positioning:
                print(f"   Expected for Grocery: positive at {grocery_row-2}, negative at {grocery_row+2}")
                print(f"   Expected for Gym (negative only): chart at {gym_row-2}, data at {gym_row}")
                
            if duplicates:
                print(f"   ❌ OVERLAPPING POSITIONS DETECTED: {set(duplicates)}")
                for dup_pos in set(duplicates):
                    overlapping_indices = [i for i, img in enumerate(image_data) if img['from_pos'] == dup_pos]
                    print(f"      Position {dup_pos}: Images {overlapping_indices}")
            else:
                print(f"   ✅ No overlapping image positions detected")
        
        # Issue 2: All Transactions Date column width
        if "All Transactions" in workbook.sheetnames:
            transactions_sheet = workbook["All Transactions"]
            print(f"\n📅 All Transactions Analysis:")
            
            # Check Date column (A) width
            date_col_width = transactions_sheet.column_dimensions['A'].width
            print(f"   Date column (A) width: {date_col_width}")
            
            # Check first few rows to understand the data structure
            print(f"   First 5 rows content:")
            for row in range(1, 6):
                a_val = transactions_sheet[f'A{row}'].value
                b_val = transactions_sheet[f'B{row}'].value if transactions_sheet[f'B{row}'].value else ""
                print(f"   Row {row}: A='{a_val}', B='{b_val}'")
            
            # Check actual date formatting
            for row in range(2, 10):  # Check rows 2-9 for actual date data
                cell = transactions_sheet[f'A{row}']
                if cell.value:
                    print(f"   Row {row} date: Value='{cell.value}' Type={type(cell.value)} Format='{cell.number_format}'")
                    break
            
            # Calculate what the width should be for "dd/mm/yyyy" format
            sample_date = "01/01/2024"
            estimated_width = len(sample_date) * 1.2  # Rough estimate
            print(f"   Estimated optimal width for '{sample_date}': {estimated_width:.1f}")
            print(f"   Current width vs optimal: {date_col_width:.1f} vs {estimated_width:.1f}")
            
            if date_col_width > estimated_width * 1.5:  # If 50% wider than needed
                print(f"   ❌ Date column is too wide (current: {date_col_width:.1f}, should be ~{estimated_width:.1f})")
            else:
                print(f"   ✅ Date column width seems reasonable")
        
        print(f"\n🎯 Summary of Issues:")
        print(f"   Issue 1: White image overlap - {'DETECTED' if duplicates else 'NOT DETECTED'}")
        print(f"   Issue 2: Date column too wide - {'DETECTED' if date_col_width > estimated_width * 1.5 else 'NOT DETECTED'}")
        
    except Exception as e:
        print(f"❌ Error analyzing test142.xlsx: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    analyze_test142()
