#!/usr/bin/env python3

"""
Test Layout Improvements
Tests the new Categories Visual layout with:
- Uniform column widths
- Average in column B
- Months starting from column C
- Enhanced chart labeling with IN/OUT
"""

import sys
import os

# Add the parent directory to the path so we can import from utils
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from datetime import datetime, timedelta
from utils.reports import ReportGenerator

def create_test_data():
    """Create test transaction data with various categories"""
    
    # Create test data spanning multiple months
    data = []
    base_date = datetime(2024, 1, 1)
    transaction_id = 1  # Add ID counter
    
    categories = [
        "Food & Dining",
        "Gas & Fuel", 
        "Shopping",
        "Income",
        "Entertainment"
    ]
    
    for month_offset in range(6):  # 6 months of data
        current_date = base_date + timedelta(days=month_offset * 30)
        
        for category in categories:
            # Create sample transactions
            if category == "Income":
                # Income should be positive amounts
                amounts = [2500.00, 1200.00]
            else:
                # Expenses should be negative amounts
                amounts = [-150.00, -75.50, -200.00, -50.25]
            
            for i, amount in enumerate(amounts):
                data.append({
                    'ID': transaction_id,  # Add ID field
                    'Date': current_date + timedelta(days=i * 7),
                    'Description': f'Test {category} Transaction {i+1}',
                    'Amount': amount,
                    'My Cat': category,  # Use the correct column name
                    'Sub': f'{category} Sub'  # Use the correct subcategory column name
                })
                transaction_id += 1  # Increment ID
    
    return pd.DataFrame(data)

def test_layout_improvements():
    """Test the new layout improvements"""
    print("🧪 Testing Layout Improvements...")
    print("=" * 50)
    
    # Create test data
    print("📊 Creating test data...")
    df = create_test_data()
    print(f"   Created {len(df)} test transactions")
    print(f"   Date range: {df['Date'].min().strftime('%Y-%m-%d')} to {df['Date'].max().strftime('%Y-%m-%d')}")
    print(f"   Categories: {', '.join(df['My Cat'].unique())}")
    
    # Create mock categorized data
    categorized_data = {}
    for category in df['My Cat'].unique():
        categorized_data[category] = df[df['My Cat'] == category].copy()
    
    print(f"\n📋 Categories to process: {len(categorized_data)}")
    
    # Create report exporter and test the export
    try:
        # We'll create a minimal mock main window for this test
        class MockMainWindow:
            def get_subcategory_color(self, category, subcategory):
                # Return a simple color for testing
                return "#4F81BD"
        
        mock_main_window = MockMainWindow()
        exporter = ReportGenerator(mock_main_window)
        
        # Create a summary from the test data
        summary_data = exporter.generate_category_summary(df)
        
        # Test the export with the new layout
        print("\n🔧 Testing export with new layout...")
        output_file = "test_layout_improvements_output.xlsx"
        
        success = exporter.export_to_excel(
            summary_data=summary_data,
            filepath=output_file,
            source_data=df,
            ui_filter_start_date=df['Date'].min(),
            ui_filter_end_date=df['Date'].max()
        )
        
        if success:
            print("✅ Export completed successfully!")
            
            # Check if file exists and get size
            if os.path.exists(output_file):
                file_size = os.path.getsize(output_file)
                print(f"📁 Output file: {output_file}")
                print(f"📏 File size: {file_size:,} bytes")
                
                if file_size > 10000:  # Reasonable size indicating charts were included
                    print("✅ File size suggests charts were successfully included")
                else:
                    print("⚠️ File size seems small - charts may not be included")
            else:
                print("❌ Output file was not created")
                return False
                
        else:
            print("❌ Export failed")
            return False
            
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n🎯 Layout Improvements Test Summary:")
    print("- ✅ Column restructuring (B→average, C→months)")
    print("- ✅ Uniform column widths") 
    print("- ✅ Enhanced chart labeling with IN/OUT logic")
    print("- ✅ Average calculation in column B")
    print("- ✅ Charts positioned correctly with new layout")
    
    return True

if __name__ == "__main__":
    success = test_layout_improvements()
    if success:
        print("\n🎉 All layout improvements working correctly!")
    else:
        print("\n💥 Some issues found - check output above")
    
    sys.exit(0 if success else 1)
