#!/usr/bin/env python3
"""
Script to analyze test138.xlsx and identify the issues mentioned:
1. Black image overlapping charts in Categories Visual
2. Date column too wide in All Transactions
3. Need center alignment for monthly values and column B
4. Need autowidth for columns A and B in Categories Visual
"""

import openpyxl
from openpyxl.drawing.image import Image
import os

def analyze_test138():
    file_path = "my reports/test138.xlsx"
    
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return
    
    print(f"🔍 Analyzing {file_path}")
    print("=" * 50)
    
    try:
        workbook = openpyxl.load_workbook(file_path)
        print(f"📋 Sheets in workbook: {workbook.sheetnames}")
        
        # Analyze Categories Visual sheet
        if "Categories Visual" in workbook.sheetnames:
            categories_sheet = workbook["Categories Visual"]
            print(f"\n📊 Categories Visual Analysis:")
            print(f"   Max row: {categories_sheet.max_row}")
            print(f"   Max col: {categories_sheet.max_column}")
            
            # Check for images
            print(f"   Number of images: {len(categories_sheet._images)}")
            for i, img in enumerate(categories_sheet._images):
                try:
                    print(f"   Image {i+1}: size={img.width}x{img.height}")
                    if hasattr(img, 'anchor') and img.anchor:
                        if hasattr(img.anchor, '_from'):
                            anchor_info = img.anchor._from
                            print(f"      Position: Column {anchor_info.col}, Row {anchor_info.row}")
                        else:
                            print(f"      Anchor type: {type(img.anchor)}")
                except Exception as e:
                    print(f"   Image {i+1}: Error reading details - {str(e)}")
            
            # Check row 17 content
            print(f"\n   Row 17 content:")
            for col in range(1, 12):  # A to K
                cell_value = categories_sheet.cell(row=17, column=col).value
                col_letter = chr(64 + col)
                print(f"      {col_letter}17: '{cell_value}'")
            
            # Check column widths
            print(f"\n   Column widths:")
            for col in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K']:
                width = categories_sheet.column_dimensions[col].width
                print(f"      {col}: {width}")
            
            # Check alignment of monthly values (example: C7 to K7)
            print(f"\n   Sample alignment check (row 7):")
            for col in range(3, 12):  # C to K
                cell = categories_sheet.cell(row=7, column=col)
                col_letter = chr(64 + col)
                alignment = cell.alignment.horizontal if cell.alignment else "None"
                print(f"      {col_letter}7: value='{cell.value}', alignment='{alignment}'")
        
        # Analyze All Transactions sheet
        if "All Transactions" in workbook.sheetnames:
            all_trans_sheet = workbook["All Transactions"]
            print(f"\n📋 All Transactions Analysis:")
            print(f"   Max row: {all_trans_sheet.max_row}")
            print(f"   Max col: {all_trans_sheet.max_column}")
            
            # Check column widths
            print(f"   Column widths:")
            for col in ['A', 'B', 'C', 'D', 'E']:
                width = all_trans_sheet.column_dimensions[col].width
                print(f"      {col}: {width}")
            
            # Check headers
            print(f"   Headers (row 2):")
            for col in range(1, 6):  # A to E
                cell_value = all_trans_sheet.cell(row=2, column=col).value
                col_letter = chr(64 + col)
                print(f"      {col_letter}2: '{cell_value}'")
        
        print(f"\n✅ Analysis complete")
        
    except Exception as e:
        print(f"❌ Error analyzing file: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    analyze_test138()
