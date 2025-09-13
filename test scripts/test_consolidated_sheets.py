#!/usr/bin/env python3
"""
Test script for the new consolidated category sheets functionality.
This tests the modification to create single sheets combining data and visuals instead of separate sheets.
"""

import sys
import pandas as pd
from datetime import datetime, timedelta
import tempfile
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.reports import ReportGenerator

def create_test_data():
    """Create sample banking data for testing"""
    
    # Create sample data with multiple categories
    test_data = []
    categories = ['Food', 'Transport', 'Entertainment', 'Utilities']
    
    # Generate transactions over the last 6 months
    current_date = datetime.now()
    for month_offset in range(6):
        month_date = current_date - timedelta(days=30 * month_offset)
        
        for category in categories:
            # Add a few transactions per category per month
            for i in range(3):
                transaction_date = month_date - timedelta(days=i * 5)
                amount = -50.0 - (i * 10)  # Varying amounts
                
                test_data.append({
                    'Date': transaction_date.strftime('%d/%m/%Y'),
                    'Description': f'{category} transaction {i+1}',
                    'Amount': amount,
                    'Debit': abs(amount),
                    'Credit': 0.0,
                    'My Cat': category,
                    'Notes': f'Test note for {category}'
                })
    
    return pd.DataFrame(test_data)

def test_consolidated_sheets():
    """Test the consolidated sheets functionality"""
    print("🧪 Testing Consolidated Category Sheets")
    print("=" * 50)
    
    # Create test data
    print("📊 Creating test data...")
    test_data = create_test_data()
    print(f"   Created {len(test_data)} test transactions")
    print(f"   Categories: {sorted(test_data['My Cat'].unique())}")
    
    # Create a temporary file for the Excel output
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as temp_file:
        output_path = temp_file.name
    
    try:
        # Create the report generator
        print("\n📈 Creating Report Generator...")
        report_generator = ReportGenerator()
        
        # Set up the source data
        report_generator._source_data = test_data
        
        # Test the consolidated sheet creation directly
        print("\n🔧 Testing consolidated sheet creation...")
        
        from openpyxl import Workbook
        wb = Workbook()
        
        # Remove default sheet
        if 'Sheet' in wb.sheetnames:
            wb.remove(wb['Sheet'])
        
        # Calculate date range for testing
        start_date = datetime.now() - timedelta(days=180)
        end_date = datetime.now()
        
        # Create consolidated sheets
        temp_files = report_generator._create_consolidated_category_sheets(
            wb, test_data, start_date, end_date
        )
        
        # Save the workbook
        wb.save(output_path)
        
        print(f"\n✅ Success! Created consolidated sheets in: {output_path}")
        print(f"   📋 Sheets created: {wb.sheetnames}")
        print(f"   🗂️ Temp files to cleanup: {len(temp_files)}")
        
        # Analyze the created sheets
        print("\n📋 Sheet Analysis:")
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            print(f"   📄 Sheet: '{sheet_name}'")
            print(f"      📏 Dimensions: {sheet.max_row} rows x {sheet.max_column} columns")
            
            # Check the structure
            if sheet_name in ['Food', 'Transport', 'Entertainment', 'Utilities']:
                print(f"      📝 A1 (Header): {sheet['A1'].value}")
                print(f"      📊 A3 (Charts area): {sheet['A3'].value}")
                print(f"      📋 A25 (Data headers): {sheet['A25'].value}")
        
        # Keep the file for manual inspection
        print(f"\n🔍 You can inspect the Excel file at: {output_path}")
        return True
        
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Cleanup temp files if they exist
        if 'temp_files' in locals():
            for temp_file in temp_files:
                try:
                    if os.path.exists(temp_file):
                        os.remove(temp_file)
                except Exception as e:
                    print(f"Warning: Could not cleanup temp file {temp_file}: {e}")

def test_integration_with_export():
    """Test the consolidated sheets integration with the full export process"""
    print("\n🔗 Testing Integration with Full Export Process")
    print("=" * 50)
    
    # Create test data
    test_data = create_test_data()
    
    # Create temporary file for output
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as temp_file:
        output_path = temp_file.name
    
    try:
        # Create report generator and set up data
        report_generator = ReportGenerator()
        report_generator._source_data = test_data
        
        # Create some mock summary data
        summary_data = {
            'summary_table': test_data.groupby('My Cat').agg({
                'Amount': 'sum',
                'Debit': 'sum', 
                'Credit': 'sum'
            }).reset_index(),
            'monthly_pivot': None  # Not needed for this test
        }
        
        # Calculate date range
        start_date = datetime.now() - timedelta(days=180)
        end_date = datetime.now()
        
        print("📤 Running full export with consolidated sheets...")
        
        # Run the full export process
        success = report_generator.export_to_excel(
            summary_data, 
            output_path,
            ui_filter_start_date=start_date,
            ui_filter_end_date=end_date
        )
        
        if success:
            print(f"✅ Full export successful! File saved to: {output_path}")
            
            # Analyze the exported file
            from openpyxl import load_workbook
            wb = load_workbook(output_path)
            
            print(f"\n📋 Exported sheets: {wb.sheetnames}")
            
            # Check for consolidated sheets
            category_sheets = [sheet for sheet in wb.sheetnames if sheet in ['Food', 'Transport', 'Entertainment', 'Utilities']]
            print(f"📊 Category sheets created: {category_sheets}")
            
            # Check for absence of old separate visual sheets
            visual_sheets = [sheet for sheet in wb.sheetnames if 'Visual' in sheet]
            if visual_sheets:
                print(f"⚠️  Found visual sheets (should not exist with consolidated approach): {visual_sheets}")
            else:
                print("✅ No separate visual sheets found (as expected with consolidated approach)")
            
        else:
            print("❌ Export failed!")
            return False
            
        print(f"\n🔍 You can inspect the full export file at: {output_path}")
        return True
        
    except Exception as e:
        print(f"❌ Error during integration test: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 Testing Consolidated Category Sheets Implementation")
    print("=" * 60)
    
    # Test 1: Direct consolidated sheet creation
    test1_success = test_consolidated_sheets()
    
    # Test 2: Integration with full export process
    test2_success = test_integration_with_export()
    
    print("\n📊 Test Results Summary")
    print("=" * 30)
    print(f"✅ Direct sheet creation: {'PASS' if test1_success else 'FAIL'}")
    print(f"✅ Full export integration: {'PASS' if test2_success else 'FAIL'}")
    
    if test1_success and test2_success:
        print("\n🎉 All tests passed! The consolidated sheets functionality is working.")
    else:
        print("\n❌ Some tests failed. Check the output above for details.")
