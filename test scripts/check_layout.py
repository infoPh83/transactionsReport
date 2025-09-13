#!/usr/bin/env python3

"""
Quick test to check the Excel file layout
"""

import openpyxl
import os

def check_excel_layout():
    """Check the actual layout of the generated Excel file"""
    
    filename = "test_layout_improvements_output.xlsx"
    
    if not os.path.exists(filename):
        print(f"❌ File {filename} not found")
        return
    
    try:
        workbook = openpyxl.load_workbook(filename)
        
        if "Categories Visual" in workbook.sheetnames:
            sheet = workbook["Categories Visual"]
            print(f"📊 Categories Visual sheet found!")
            print(f"   Max row: {sheet.max_row}")
            print(f"   Max col: {sheet.max_column}")
            
            print(f"\n🔍 Checking headers in different rows:")
            
            # Check rows 2, 3, and 4 for headers
            for row_num in [2, 3, 4]:
                print(f"\n   Row {row_num}:")
                for col_num in range(1, min(10, sheet.max_column + 1)):
                    col_letter = chr(64 + col_num)  # A=65, B=66, etc.
                    cell_value = sheet[f'{col_letter}{row_num}'].value
                    if cell_value:
                        print(f"      {col_letter}{row_num}: '{cell_value}'")
            
            print(f"\n📋 Sample data from Categories Visual:")
            for row_num in range(1, min(10, sheet.max_row + 1)):
                row_data = []
                for col_num in range(1, min(10, sheet.max_column + 1)):
                    col_letter = chr(64 + col_num)
                    cell_value = sheet[f'{col_letter}{row_num}'].value
                    row_data.append(str(cell_value) if cell_value is not None else "")
                print(f"      Row {row_num}: {row_data}")
        else:
            print("❌ Categories Visual sheet not found")
            print(f"   Available sheets: {workbook.sheetnames}")
            
        workbook.close()
        
    except Exception as e:
        print(f"❌ Error reading Excel file: {e}")

if __name__ == "__main__":
    check_excel_layout()
