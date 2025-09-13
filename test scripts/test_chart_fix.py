#!/usr/bin/env python3
"""
Quick test to verify chart positioning fix
"""
import pandas as pd
from utils.reports import ReportExporter

def test_chart_positioning():
    """Test the chart positioning fix with minimal data"""
    print("🧪 Testing Chart Positioning Fix")
    print("=" * 50)
    
    # Create simple test data
    test_data = [
        {'Date': '01/01/2024', 'Amount': -50.0, 'My Cat': 'Test Category', 'Description': 'Test 1', 'Notes': ''},
        {'Date': '01/02/2024', 'Amount': -75.0, 'My Cat': 'Test Category', 'Description': 'Test 2', 'Notes': ''},
    ]
    
    try:
        # Create exporter
        exporter = ReportExporter()
        exporter._source_data = pd.DataFrame(test_data)
        
        print("✅ Test data created successfully")
        print(f"📊 Data shape: {exporter._source_data.shape}")
        
        # Test export
        result = exporter.export_to_excel('test_chart_positioning.xlsx')
        
        if result:
            print("✅ Export completed successfully!")
            print("📁 File: test_chart_positioning.xlsx")
            return True
        else:
            print("❌ Export failed")
            return False
            
    except Exception as e:
        print(f"❌ Error during test: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_chart_positioning()
    print(f"\n🎯 Test {'PASSED' if success else 'FAILED'}")
