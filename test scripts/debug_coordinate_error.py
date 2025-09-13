#!/usr/bin/env python3
"""
Quick test to debug the coordinate error specifically
"""
import pandas as pd
from utils.reports import ReportGenerator

def test_coordinate_error():
    """Test to reproduce and fix the coordinate error"""
    print("🔍 Testing Coordinate Error Debug")
    print("=" * 50)
    
    # Create simple test data
    test_data = [
        {'Date': '01/01/2024', 'Amount': -50.0, 'My Cat': 'Test', 'Description': 'Test 1', 'Notes': ''},
        {'Date': '02/01/2024', 'Amount': -75.0, 'My Cat': 'Test', 'Description': 'Test 2', 'Notes': ''},
    ]
    
    try:
        # Create the report generator and test export
        rg = ReportGenerator()
        df = pd.DataFrame(test_data)
        
        print("✅ Test data created")
        print(f"📊 Categories: {df['My Cat'].unique().tolist()}")
        
        # Test the export - this should trigger the coordinate error
        result = rg.create_optimized_report(df, 'debug_coordinate_test.xlsx')
        
        if result:
            print("✅ Export completed!")
            return True
        else:
            print("❌ Export failed")
            return False
            
    except Exception as e:
        print(f"🎯 Caught error: {e}")
        print(f"🔍 Error type: {type(e).__name__}")
        
        # If it's the coordinate error, we've reproduced it
        if "not a valid coordinate" in str(e):
            print("🎯 SUCCESS: Reproduced the coordinate error!")
            print("💡 This confirms the issue is in cell reference construction")
            return True
        else:
            print("❌ Different error than expected")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    success = test_coordinate_error()
    print(f"\n🎯 Debug test {'FOUND ISSUE' if success else 'INCOMPLETE'}")
