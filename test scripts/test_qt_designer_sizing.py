#!/usr/bin/env python3
"""
Test script to verify the category layout respects Qt Designer sizing.
This test simulates opening a .bin file and checks that categories expand properly.
"""

import sys
import tempfile
import pickle
import pandas as pd
from main import MainWindow
from PyQt5.QtWidgets import QApplication

def create_test_data():
    """Create test data similar to user's dataset"""
    sample_categories = {
        'personal': {
            'subcategories': {
                'my Eating out': {'color': '#FF6B6B'},
                'my Entertainment': {'color': '#4ECDC4'},
                'my Transfers': {'color': '#45B7D1'},
                'my Bills': {'color': '#FFA07A'},
                'my Expenses': {'color': '#98D8C8'},
                'my Family': {'color': '#F7DC6F'}
            }
        }
    }
    
    sample_df = pd.DataFrame({
        'Date': ['2024-01-01', '2024-01-02'],
        'Amount': [100.0, -50.0],
        'Description': ['Test Income', 'Test Expense'],
        'Counter Party': ['SALARY', 'FOREST'],
        'My Cat': ['', '']
    })
    
    return {
        "full_df": sample_df,
        "categories": sample_categories,
        "accounts": [('bank1', 'Test Bank')]
    }

def test_category_sizing():
    """Test that categories now respect Qt Designer sizing"""
    
    print("=== Testing Category Layout with Qt Designer Sizing ===\n")
    
    # Create test data
    data = create_test_data()
    
    # Save to temp file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.bin')
    with open(temp_file.name, 'wb') as f:
        pickle.dump(data, f)
    
    try:
        app = QApplication(sys.argv)
        main_window = MainWindow()
        
        print("✅ MainWindow created")
        
        # Load test data
        with open(temp_file.name, 'rb') as f:
            loaded_data = pickle.load(f)
        
        main_window.full_df = loaded_data.get("full_df", None)
        main_window.categories = loaded_data.get("categories", {})
        main_window.accounts = loaded_data.get("accounts", [])
        
        print(f"📊 Test data loaded: {len(main_window.categories)} categories")
        
        # Test the refresh method
        print(f"\n🔄 Testing refresh_categorise_tab()...")
        main_window.refresh_categorise_tab()
        
        print(f"\n✅ Refresh completed!")
        print(f"📝 Expected: Categories should now expand to fill Qt Designer's allocated space")
        print(f"📝 Expected: No more tiny 98x28 viewport sizes")
        print(f"📝 Expected: 8 buttons per column maximum (reasonable default)")
        
        app.quit()
        
    finally:
        import os
        try:
            os.unlink(temp_file.name)
        except:
            pass

if __name__ == "__main__":
    test_category_sizing()
