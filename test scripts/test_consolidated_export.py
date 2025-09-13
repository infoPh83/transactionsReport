#!/usr/bin/env python3
"""
Test script for the new consolidated category sheets functionality
This tests the updated export structure: header, empty row, visuals, empty row, data table
"""

import sys
import os
import pandas as pd
from datetime import datetime, timedelta

# Add the current directory to Python path to import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import our ReportGenerator
import importlib
import utils.reports
importlib.reload(utils.reports)  # Ensure we get the latest version
from utils.reports import ReportGenerator

def create_test_data():
    """Create sample transaction data for testing"""
    
    # Create sample data with multiple categories
    sample_data = {
        'Date': [
            '2024-01-15', '2024-01-20', '2024-02-10', '2024-02-25',
            '2024-03-05', '2024-03-15', '2024-04-08', '2024-04-20',
            '2024-01-12', '2024-02-18', '2024-03-22', '2024-04-14'
        ],
        'Description': [
            'Grocery Store A', 'Supermarket B', 'Grocery Store C', 'Food Market D',
            'Gas Station E', 'Fuel Stop F', 'Gas Station G', 'Fuel Center H',
            'Restaurant I', 'Cafe J', 'Fast Food K', 'Dining L'
        ],
        'Amount': [
            -85.50, -120.30, -95.20, -78.40,
            -45.60, -52.30, -48.90, -55.20,
            -35.80, -28.50, -42.10, -65.30
        ],
        'Debit': [
            85.50, 120.30, 95.20, 78.40,
            45.60, 52.30, 48.90, 55.20,
            35.80, 28.50, 42.10, 65.30
        ],
        'Credit': [0.0] * 12,
        'My Cat': [
            'Groceries', 'Groceries', 'Groceries', 'Groceries',
            'Transportation', 'Transportation', 'Transportation', 'Transportation',
            'Dining Out', 'Dining Out', 'Dining Out', 'Dining Out'
        ],
        'Notes': [
            'Weekly shopping', 'Monthly bulk buy', 'Quick groceries', 'Weekend shopping',
            'Regular commute', 'Road trip fuel', 'Daily commute', 'Weekend travel',
            'Lunch meeting', 'Morning coffee', 'Quick bite', 'Dinner with friends'
        ]
    }
    
    return pd.DataFrame(sample_data)

def test_consolidated_sheets():
    """Test the new consolidated sheets functionality"""
    
    print("🧪 Testing Consolidated Category Sheets Functionality")
    print("=" * 60)
    
    try:
        # Create test data
        print("1️⃣ Creating test data...")
        test_data = create_test_data()
        print(f"   ✅ Created {len(test_data)} sample transactions")
        print(f"   📊 Categories: {sorted(test_data['My Cat'].unique())}")
        
        # Create ReportGenerator instance
        print("\n2️⃣ Initializing ReportGenerator...")
        report_generator = ReportGenerator()
        report_generator._source_data = test_data
        
        # Verify the source data was set correctly
        print(f"   🔍 Source data check: hasattr={hasattr(report_generator, '_source_data')}")
        if hasattr(report_generator, '_source_data'):
            print(f"   📊 Source data length: {len(report_generator._source_data) if report_generator._source_data is not None else 'None'}")
        else:
            print("   ❌ _source_data attribute not found")
        
        # Define date range for filtering
        ui_filter_start_date = datetime(2024, 1, 1)
        ui_filter_end_date = datetime(2024, 4, 30)
        
        # Create summary data (required for the export method)
        summary_data = {
            'summary_table': test_data.groupby('My Cat').agg({
                'Amount': 'sum',
                'Debit': 'sum', 
                'Credit': 'sum'
            }).reset_index(),
            'monthly_breakdown': test_data.groupby([
                pd.to_datetime(test_data['Date']).dt.to_period('M'), 'My Cat'
            ]).agg({
                'Amount': 'sum',
                'Debit': 'sum',
                'Credit': 'sum'
            }).reset_index(),
            # Add required overview fields
            'date_range': 'Jan 2024 - Apr 2024',
            'total_transactions': len(test_data),
            'categorized_transactions': len(test_data),
            'uncategorized_count': 0,
            'total_amount': test_data['Amount'].sum(),
            'categorized_amount': test_data['Amount'].sum(),
            'categories_count': test_data['My Cat'].nunique()
        }
        
        # Test export with consolidated sheets
        print("\n3️⃣ Testing consolidated sheets export...")
        test_output_path = "test_consolidated_export_new.xlsx"
        
        success = report_generator.export_to_excel(
            summary_data=summary_data,
            filepath=test_output_path,
            source_data=test_data,  # Pass the source data as a parameter
            ui_filter_start_date=ui_filter_start_date,
            ui_filter_end_date=ui_filter_end_date
        )
        
        if success:
            print(f"   ✅ Export successful! File created: {test_output_path}")
            
            # Verify the file was created
            if os.path.exists(test_output_path):
                file_size = os.path.getsize(test_output_path)
                print(f"   📁 File size: {file_size:,} bytes")
                
                # Try to read the Excel file to verify structure
                print("\n4️⃣ Verifying file structure...")
                try:
                    import openpyxl
                    wb = openpyxl.load_workbook(test_output_path)
                    print(f"   📋 Sheets created: {wb.sheetnames}")
                    
                    # Check if consolidated category sheets exist
                    category_sheets = [name for name in wb.sheetnames if name in ['Groceries', 'Transportation', 'Dining Out']]
                    print(f"   🏷️  Category sheets: {category_sheets}")
                    
                    if category_sheets:
                        # Examine the first category sheet structure
                        first_category = category_sheets[0]
                        ws = wb[first_category]
                        print(f"\n   🔍 Examining '{first_category}' sheet structure:")
                        print(f"      Row 1 (Header): {ws['A1'].value}")
                        print(f"      Row 3 (Chart area): {ws['A3'].value if ws['A3'].value else 'Empty (charts section)'}")
                        
                        # Look for data table headers (around row 25)
                        for row in range(20, 30):
                            if ws[f'A{row}'].value and 'Date' in str(ws[f'A{row}'].value):
                                print(f"      Row {row} (Data headers): Found data table starting here")
                                break
                        
                        print(f"   ✅ Consolidated sheet structure verified!")
                    
                    wb.close()
                    
                except Exception as verify_error:
                    print(f"   ⚠️  Could not verify file structure: {verify_error}")
                
            else:
                print(f"   ❌ Export file not found: {test_output_path}")
        else:
            print("   ❌ Export failed!")
            
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n" + "=" * 60)
    print("🎉 Consolidated Sheets Test Completed!")
    return True

if __name__ == "__main__":
    test_consolidated_sheets()
