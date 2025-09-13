#!/usr/bin/env python3
"""
Test script to validate the unsaved changes detection functionality.
This script tests the has_unsaved_changes() and save_original_data_state() methods.
"""

import sys
import pandas as pd
from main import MainWindow
from PyQt5.QtWidgets import QApplication

def test_unsaved_changes_detection():
    """Test the unsaved changes detection functionality"""
    
    app = QApplication(sys.argv)
    main_window = MainWindow()
    
    print("=== Testing Unsaved Changes Detection ===\n")
    
    # Test 1: No data loaded - should have no changes
    print("Test 1: Initial state (no data)")
    result = main_window.has_unsaved_changes()
    print(f"Has unsaved changes: {result}")
    assert result == False, "Should have no changes initially"
    print("✅ PASS\n")
    
    # Test 2: Add some data and save original state
    print("Test 2: Add data and save as original")
    main_window.full_df = pd.DataFrame({
        'Date': ['2023-01-01', '2023-01-02'],
        'Amount': [100.0, -50.0],
        'Description': ['Test 1', 'Test 2']
    })
    main_window.categories = {
        'Income': {
            'subcategories': {
                'Salary': {'color': '#00FF00'}
            }
        }
    }
    main_window.accounts = [('bank1', 'My Bank')]
    
    main_window.save_original_data_state()
    result = main_window.has_unsaved_changes()
    print(f"Has unsaved changes after saving original: {result}")
    assert result == False, "Should have no changes after saving original state"
    print("✅ PASS\n")
    
    # Test 3: Modify DataFrame
    print("Test 3: Modify DataFrame")
    main_window.full_df.loc[0, 'Amount'] = 200.0  # Change first amount
    result = main_window.has_unsaved_changes()
    print(f"Has unsaved changes after modifying DataFrame: {result}")
    assert result == True, "Should detect DataFrame changes"
    print("✅ PASS\n")
    
    # Test 4: Reset DataFrame and modify categories
    print("Test 4: Reset DataFrame, modify categories")
    main_window.full_df.loc[0, 'Amount'] = 100.0  # Reset back
    main_window.categories['Expenses'] = {
        'subcategories': {
            'Food': {'color': '#FF0000'}
        }
    }
    result = main_window.has_unsaved_changes()
    print(f"Has unsaved changes after modifying categories: {result}")
    assert result == True, "Should detect category changes"
    print("✅ PASS\n")
    
    # Test 5: Reset categories and modify accounts
    print("Test 5: Reset categories, modify accounts")
    del main_window.categories['Expenses']  # Reset back
    main_window.accounts.append(('bank2', 'Second Bank'))
    result = main_window.has_unsaved_changes()
    print(f"Has unsaved changes after modifying accounts: {result}")
    assert result == True, "Should detect account changes"
    print("✅ PASS\n")
    
    # Test 6: Save state again - should clear changes
    print("Test 6: Save state again")
    main_window.save_original_data_state()
    result = main_window.has_unsaved_changes()
    print(f"Has unsaved changes after saving state again: {result}")
    assert result == False, "Should have no changes after saving state"
    print("✅ PASS\n")
    
    # Test 7: Set DataFrame to None
    print("Test 7: Set DataFrame to None")
    main_window.full_df = None
    result = main_window.has_unsaved_changes()
    print(f"Has unsaved changes after setting DataFrame to None: {result}")
    assert result == True, "Should detect DataFrame change to None"
    print("✅ PASS\n")
    
    print("=== All Tests Passed! ===")
    
    app.quit()

if __name__ == "__main__":
    test_unsaved_changes_detection()
