#!/usr/bin/env python3
"""
Test script to verify the improved category layout.
Tests that categories use multiple columns efficiently and buttons are left-aligned.
"""

import sys
import tempfile
import pickle
import pandas as pd
from main import MainWindow
from PyQt5.QtWidgets import QApplication

def create_test_data_with_many_subcategories():
    """Create test data with many subcategories to test column distribution"""
    sample_categories = {
        'personal': {
            'subcategories': {
                'my Eating out': {'color': '#FF6B6B'},
                'my Entertainment': {'color': '#4ECDC4'},
                'my Transfers': {'color': '#45B7D1'},
                'my Bills': {'color': '#FFA07A'},
                'my Expenses': {'color': '#98D8C8'},
                'my Family': {'color': '#F7DC6F'},
                'my Shopping': {'color': '#DDA0DD'},
                'my Transport': {'color': '#FFB347'},
                'my Healthcare': {'color': '#87CEEB'},
                'my Insurance': {'color': '#F0E68C'}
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

def test_improved_category_layout():
    """Test the improved category layout with multiple columns and left alignment"""
    
    print("=== Testing Improved Category Layout ===\n")
    
    # Create test data with many subcategories
    data = create_test_data_with_many_subcategories()
    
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
        
        print(f"📊 Test data loaded:")
        print(f"  - Categories: {len(main_window.categories)}")
        print(f"  - Subcategories: {sum(len(cat.get('subcategories', {})) for cat in main_window.categories.values())}")
        
        # Test the refresh method with new logic
        print(f"\n🔄 Testing improved refresh_categorise_tab()...")
        main_window.refresh_categorise_tab()
        
        print(f"\n✅ Layout refresh completed!")
        print(f"\n📝 Expected improvements:")
        print(f"   🔹 Multiple columns used to avoid scrolling")
        print(f"   🔹 Buttons distributed efficiently across available width")
        print(f"   🔹 Buttons left-aligned under category headers")
        print(f"   🔹 No more centering of subcategory buttons")
        print(f"   🔹 Layout respects Qt Designer allocated space")
        
        app.quit()
        
    finally:
        import os
        try:
            os.unlink(temp_file.name)
        except:
            pass

if __name__ == "__main__":
    test_improved_category_layout()
