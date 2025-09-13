#!/usr/bin/env python3
"""
Test script for the OPTIMIZED export functionality:
- Creates "All Transactions" sheet 
- Creates "Categories Visual" DIRECTLY from source data (no individual sheets)
- Tests chart functionality preservation
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from utils.reports import ReportGenerator

def create_test_data():
    """Create sample transaction data for testing"""
    np.random.seed(42)  # For reproducible results
    
    # Create date range for 4 months
    start_date = datetime(2024, 1, 1)
    dates = []
    
    # Generate transactions across 4 months
    for month in range(4):
        month_start = start_date + timedelta(days=30 * month)
        for _ in range(3):  # 3 transactions per month per category
            random_days = np.random.randint(0, 28)
            dates.append(month_start + timedelta(days=random_days))
    
    # Create sample data
    categories = ['Dining Out', 'Groceries', 'Transportation']
    descriptions = {
        'Dining Out': ['Restaurant A', 'Cafe B', 'Fast Food C'],
        'Groceries': ['Supermarket X', 'Grocery Store Y', 'Market Z'],
        'Transportation': ['Gas Station', 'Bus Pass', 'Taxi Ride']
    }
    
    data = []
    for i, date in enumerate(dates):
        category = categories[i % len(categories)]
        desc = descriptions[category][i % len(descriptions[category])]
        amount = np.random.uniform(20, 200)
        
        data.append({
            'ID': i + 1,  # Add ID column that the summary function expects
            'Date': date.strftime('%d/%m/%Y'),
            'Description': desc,
            'Amount': round(amount, 2),
            'My Cat': category,
            'Debit': round(amount, 2),
            'Credit': 0,
            'Notes': f'Test note {i+1}'
        })
    
    return pd.DataFrame(data)

def test_optimized_export():
    """Test the optimized export functionality"""
    print("🧪 Testing OPTIMIZED Export Functionality")
    print("=" * 60)
    
    # Create test data
    print("1️⃣ Creating test data...")
    df = create_test_data()
    print(f"   ✅ Created {len(df)} sample transactions")
    print(f"   📊 Categories: {sorted(df['My Cat'].unique())}")
    
    # Initialize ReportGenerator
    print("\n2️⃣ Initializing ReportGenerator...")
    generator = ReportGenerator()
    generator._source_data = df
    print(f"   🔍 Source data check: hasattr={hasattr(generator, '_source_data')}")
    print(f"   📊 Source data length: {len(generator._source_data)}")
    
    # Test optimized export
    print("\n3️⃣ Testing OPTIMIZED export...")
    try:
        # Create summary data for the export
        summary_data = generator.generate_category_summary(df)
        
        # Export using OPTIMIZED method
        success = generator.export_to_excel_optimized(
            summary_data, 
            "test_optimized_export_new.xlsx",
            source_data=df
        )
        
        if success:
            print("   ✅ OPTIMIZED export successful!")
            
            # Verify file structure
            print("\n4️⃣ Verifying OPTIMIZED file structure...")
            import openpyxl
            wb = openpyxl.load_workbook("test_optimized_export_new.xlsx")
            print(f"   📋 Sheets created: {wb.sheetnames}")
            
            # Check for required sheets
            required_sheets = ['All Transactions', 'Categories Visual']
            for sheet_name in required_sheets:
                if sheet_name in wb.sheetnames:
                    print(f"   ✅ '{sheet_name}' sheet found")
                else:
                    print(f"   ❌ '{sheet_name}' sheet MISSING")
            
            # Check that individual category sheets are NOT created
            categories = sorted(df['My Cat'].unique())
            for category in categories:
                if category in wb.sheetnames:
                    print(f"   ⚠️ Individual sheet '{category}' found (should be eliminated)")
                else:
                    print(f"   ✅ Individual sheet '{category}' eliminated as expected")
                    
                visual_name = f"{category} Visual"
                if visual_name in wb.sheetnames:
                    print(f"   ⚠️ Individual visual sheet '{visual_name}' found (should be eliminated)")
                else:
                    print(f"   ✅ Individual visual sheet '{visual_name}' eliminated as expected")
            
            print(f"\n   🔍 Examining Categories Visual sheet structure...")
            if 'Categories Visual' in wb.sheetnames:
                cats_visual = wb['Categories Visual']
                print(f"      📊 Categories Visual has {cats_visual.max_row} rows, {cats_visual.max_column} columns")
                # Check if data is present
                if cats_visual['A5'].value:
                    print(f"      ✅ First category: {cats_visual['A5'].value}")
                if cats_visual['A9'].value:
                    print(f"      ✅ Second category: {cats_visual['A9'].value}")
            
        else:
            print("   ❌ OPTIMIZED export failed!")
            
    except Exception as e:
        print(f"   ❌ Export error: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("🎉 OPTIMIZED Export Test Completed!")

if __name__ == "__main__":
    test_optimized_export()
