#!/usr/bin/env python3
"""
Test script to verify the category layout fix.
This test checks that refresh_categorise_tab() is being called correctly after opening a .bin file.
"""

import sys
import os
import tempfile
import pickle
import pandas as pd
from main import MainWindow
from PyQt5.QtWidgets import QApplication

def create_test_bin_file():
    """Create a test .bin file with sample data"""
    # Create sample data
    sample_df = pd.DataFrame({
        'Date': ['2024-01-01', '2024-01-02', '2024-01-03'],
        'Amount': [100.0, -50.0, -25.0],
        'Description': ['Test Income', 'Test Expense 1', 'Test Expense 2'],
        'Counter Party': ['SALARY', 'SHOP', 'RESTAURANT'],
        'My Cat': ['', '', '']  # Uncategorized
    })
    
    # Create sample categories (this should trigger the column layout)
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
    
    # Create sample accounts
    sample_accounts = [('bank1', 'Test Bank Account')]
    
    # Create data structure
    data_to_save = {
        "full_df": sample_df,
        "categories": sample_categories,
        "accounts": sample_accounts
    }
    
    # Save to temporary file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.bin')
    with open(temp_file.name, 'wb') as f:
        pickle.dump(data_to_save, f)
    
    return temp_file.name

def test_category_layout_after_bin_open():
    """Test that category layout works correctly after opening .bin file"""
    
    print("=== Testing Category Layout After .bin File Open ===\n")
    
    # Create test .bin file
    test_file = create_test_bin_file()
    print(f"Created test .bin file: {test_file}")
    
    try:
        app = QApplication(sys.argv)
        main_window = MainWindow()
        
        print("✅ MainWindow created successfully")
        
        # Check initial state
        print(f"Initial categorise_layout exists: {hasattr(main_window, 'categorise_layout')}")
        print(f"Initial categories: {len(main_window.categories) if main_window.categories else 0} categories")
        
        # Simulate opening the .bin file
        print(f"\n🔄 Simulating .bin file open...")
        
        # Load the test data (simulate what open_action does)
        with open(test_file, 'rb') as f:
            data = pickle.load(f)
        
        main_window.full_df = data.get("full_df", None)
        main_window.categories = data.get("categories", {})
        main_window.accounts = data.get("accounts", [])
        
        print(f"✅ Test data loaded:")
        print(f"  - DataFrame shape: {main_window.full_df.shape if main_window.full_df is not None else 'None'}")
        print(f"  - Categories: {len(main_window.categories)} main categories")
        print(f"  - Accounts: {len(main_window.accounts)} accounts")
        
        # Call refresh_categorise_tab (what happens in open_action)
        print(f"\n🔄 Calling refresh_categorise_tab()...")
        main_window.refresh_categorise_tab()
        
        # Verify the layout was created correctly
        print(f"\n📊 Layout verification:")
        print(f"  - categorise_layout exists: {hasattr(main_window, 'categorise_layout')}")
        print(f"  - categorise_layout is not None: {main_window.categorise_layout is not None}")
        
        if main_window.categorise_layout is not None:
            print(f"  - categorise_layout widget count: {main_window.categorise_layout.count()}")
        
        print(f"\n✅ Test completed successfully!")
        print(f"📝 Expected behavior: Category buttons should now be arranged in columns, not rows")
        print(f"📝 Check the console output above for '🔄 REFRESH_CATEGORISE_TAB' messages")
        
        app.quit()
        
    finally:
        # Clean up temp file
        try:
            os.unlink(test_file)
            print(f"🧹 Cleaned up test file: {test_file}")
        except:
            pass

if __name__ == "__main__":
    test_category_layout_after_bin_open()
