#!/usr/bin/env python3

import openpyxl
from openpyxl.utils import get_column_letter

def analyze_categories_visual():
    """Check which categories have charts in Categories Visual"""
    
    try:
        wb = openpyxl.load_workbook('test_layout_improvements_output.xlsx')
        
        if 'Categories Visual' not in wb.sheetnames:
            print("❌ Categories Visual sheet not found")
            return
        
        sheet = wb['Categories Visual']
        print("📊 Categories Visual Analysis:")
        print(f"   Total images: {len(sheet._images)}")
        
        # Get all text in column A to see category names
        print("\n📋 Categories and their rows:")
        for row in range(1, 30):
            cell_value = sheet[f'A{row}'].value
            if cell_value:
                print(f"   Row {row}: {cell_value}")
        
        print(f"\n🖼️ Chart positions:")
        for i, img in enumerate(sheet._images):
            if hasattr(img, 'anchor') and img.anchor and hasattr(img.anchor, '_from'):
                pos = (img.anchor._from.col, img.anchor._from.row)
                print(f"   Chart {i+1}: Column {pos[0]}, Row {pos[1]}")
                
                # Try to find the category name near this chart
                chart_row = pos[1]
                # Check a few rows above and below for category names
                for check_row in range(max(1, chart_row-3), chart_row+4):
                    cell_value = sheet[f'A{check_row}'].value
                    if cell_value and not cell_value.startswith(' ') and ' - ' not in cell_value:
                        print(f"      → Likely category: {cell_value}")
                        break
        
        print("\n🔍 Categories we expect to see:")
        expected_categories = ["assistants", "b. expenses", "bills", "grocery", "gym", "rent"]
        print(f"   Expected: {expected_categories}")
        
        # Check if categories are in the sheet
        found_categories = []
        for row in range(1, 30):
            cell_value = sheet[f'A{row}'].value
            if cell_value and cell_value.lower() in [cat.lower() for cat in expected_categories]:
                found_categories.append(cell_value)
        
        print(f"   Found: {found_categories}")
        missing = [cat for cat in expected_categories if cat.lower() not in [f.lower() for f in found_categories]]
        print(f"   Missing: {missing}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    analyze_categories_visual()
