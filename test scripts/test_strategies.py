#!/usr/bin/env python3
"""
Test script to demonstrate the 4 layout strategies.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import MainWindow
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

def test_strategy_1():
    """Test Strategy 1: No scrolls (everything fits perfectly)"""
    return {
        'Personal': {
            'subcategories': {
                'Eating out': {'color': '#FF6B6B'},
                'Entertainment': {'color': '#4ECDC4'},
                'Bills': {'color': '#45B7D1'},
                'Family': {'color': '#FFA07A'}
            }
        },
        'Business': {
            'subcategories': {
                'Office': {'color': '#98D8C8'},
                'Travel': {'color': '#F7DC6F'},
                'Equipment': {'color': '#DDA0DD'}
            }
        }
    }

def test_strategy_2():
    """Test Strategy 2: Horizontal scroll only (too many main categories)"""
    categories = {}
    for i in range(10):  # 10 main categories (more than can fit horizontally)
        categories[f'Category_{i+1}'] = {
            'subcategories': {
                f'Sub_{j+1}': {'color': '#FF6B6B'} for j in range(3)
            }
        }
    return categories

def test_strategy_3():
    """Test Strategy 3: Vertical scroll only (optimize subcategories)"""
    return {
        'Personal': {
            'subcategories': {
                f'Personal_{i+1}': {'color': '#FF6B6B'} for i in range(21)  # 21 subcategories
            }
        },
        'Business': {
            'subcategories': {
                f'Business_{i+1}': {'color': '#4ECDC4'} for i in range(17)  # 17 subcategories
            }
        }
    }

def test_strategy_4():
    """Test Strategy 4: Both scrolls (extreme case)"""
    categories = {}
    for i in range(12):  # Many main categories
        categories[f'Category_{i+1}'] = {
            'subcategories': {
                f'Sub_{j+1}': {'color': '#FF6B6B'} for j in range(25)  # Many subcategories each
            }
        }
    return categories

def run_test(strategy_name, categories_data):
    """Run a test with specific categories"""
    print(f"\n{'='*60}")
    print(f"TESTING {strategy_name}")
    print(f"{'='*60}")
    
    app = QApplication(sys.argv)
    
    # Create main window
    window = MainWindow()
    
    # Set the test categories
    window.categories = categories_data
    
    # Show the window
    window.show()
    
    # Use a timer to refresh the layout after window is shown
    def refresh_layout():
        print(f"Refreshing layout for {strategy_name}...")
        window.refresh_categorise_tab()
    
    QTimer.singleShot(500, refresh_layout)  # Wait 500ms for window to be ready
    
    print(f"Window shown for {strategy_name}. Press Ctrl+C to continue to next test.")
    
    try:
        app.exec_()
    except KeyboardInterrupt:
        print(f"\n{strategy_name} test finished.")

if __name__ == '__main__':
    strategies = [
        ("STRATEGY 1: No scrolls", test_strategy_1()),
        ("STRATEGY 2: Horizontal scroll", test_strategy_2()),
        ("STRATEGY 3: Vertical scroll", test_strategy_3()),
        ("STRATEGY 4: Both scrolls", test_strategy_4())
    ]
    
    print("This will test all 4 layout strategies.")
    print("Each test will open a window - close it to continue to the next test.")
    
    for strategy_name, categories_data in strategies:
        run_test(strategy_name, categories_data)
    
    print("\nAll strategy tests completed!")
