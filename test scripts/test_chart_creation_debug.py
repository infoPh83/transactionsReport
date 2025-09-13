#!/usr/bin/env python3

import sys
import os
sys.path.append('.')

import pandas as pd
import openpyxl
from utils.reports import ReportExporter
from datetime import datetime

def test_categories_visual_with_charts():
    """Test Categories Visual creation with the user's expected categories"""
    
    print("🧪 Testing Categories Visual with user's expected categories...")
    
    # Create test data that matches the user's categories
    test_data = [
        # assistants - negative only (expenses)
        ['01/01/2024', 'Assistant payment', 'assistants', -100.0],
        ['01/02/2024', 'Assistant service', 'assistants', -150.0],
        ['01/03/2024', 'Assistant fee', 'assistants', -75.0],
        
        # b. expenses - negative only (expenses)  
        ['01/01/2024', 'Business expense 1', 'b. expenses', -200.0],
        ['01/02/2024', 'Business expense 2', 'b. expenses', -300.0],
        ['01/03/2024', 'Business expense 3', 'b. expenses', -125.0],
        
        # bills - negative only (expenses)
        ['01/01/2024', 'Electric bill', 'bills', -80.0],
        ['01/02/2024', 'Gas bill', 'bills', -120.0],
        ['01/03/2024', 'Water bill', 'bills', -60.0],
        
        # grocery - negative only (expenses)
        ['01/01/2024', 'Grocery shopping', 'grocery', -180.0],
        ['01/02/2024', 'Weekly groceries', 'grocery', -220.0],
        ['01/03/2024', 'Food shop', 'grocery', -160.0],
        
        # gym - negative only (expenses)
        ['01/01/2024', 'Gym membership', 'gym', -50.0],
        ['01/02/2024', 'Gym fee', 'gym', -50.0],
        ['01/03/2024', 'Personal trainer', 'gym', -100.0],
        
        # rent - negative only (expenses)
        ['01/01/2024', 'Monthly rent', 'rent', -1200.0],
        ['01/02/2024', 'Rent payment', 'rent', -1200.0],
        ['01/03/2024', 'Rent', 'rent', -1200.0],
    ]
    
    # Create DataFrame
    df = pd.DataFrame(test_data, columns=['Date', 'Description', 'My Cat', 'Amount'])
    
    print(f"📊 Created test data with {len(df)} transactions")
    print(f"📊 Categories: {df['My Cat'].unique().tolist()}")
    
    # Create ReportExporter instance
    exporter = ReportExporter()
    
    # Create workbook and generate Categories Visual
    wb = openpyxl.Workbook()
    
    # Remove default sheet
    if 'Sheet' in wb.sheetnames:
        wb.remove(wb['Sheet'])
    
    # Get all categories
    all_categories = df['My Cat'].unique().tolist()
    
    # Create date range
    df['date_parsed'] = pd.to_datetime(df['Date'], format='%d/%m/%Y')
    complete_date_range = pd.date_range(
        start=df['date_parsed'].min().replace(day=1),
        end=df['date_parsed'].max().replace(day=1),
        freq='MS'
    )
    
    print(f"📅 Date range: {complete_date_range[0].strftime('%m/%Y')} to {complete_date_range[-1].strftime('%m/%Y')}")
    
    # Create Categories Visual sheet
    exporter._create_categories_visual_direct_from_source(wb, df, all_categories, complete_date_range)
    
    # Save the test output
    output_file = 'test_chart_creation_debug.xlsx'
    wb.save(output_file)
    print(f"✅ Saved test output to {output_file}")
    
    # Analyze the results
    if 'Categories Visual' in wb.sheetnames:
        sheet = wb['Categories Visual']
        print(f"\n📊 Categories Visual Analysis:")
        print(f"   Total images: {len(sheet._images)}")
        
        for i, img in enumerate(sheet._images):
            if hasattr(img, 'anchor') and img.anchor and hasattr(img.anchor, '_from'):
                pos = (img.anchor._from.col, img.anchor._from.row)
                print(f"   Chart {i+1}: Column {pos[0]}, Row {pos[1]}")
        
        print(f"\n📋 Category rows:")
        for row in range(1, 30):
            cell_value = sheet[f'A{row}'].value
            if cell_value and not cell_value.startswith('Categories Visual'):
                print(f"   Row {row}: {cell_value}")

if __name__ == "__main__":
    test_categories_visual_with_charts()
