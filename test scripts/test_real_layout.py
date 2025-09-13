#!/usr/bin/env python3
"""
Create a simple test to verify the category layout with actual data.
This creates a mock categories structure to test the layout.
"""

import sys
import os

# Add the main app directory to path so we can import from main.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def create_test_categories():
    """Create test categories structure similar to what the app expects"""
    return {
        'Food & Drinks': {
            'subcategories': {
                'Restaurants': {'color': '#ff6b6b'},
                'Groceries': {'color': '#4ecdc4'},
                'Coffee & Tea': {'color': '#45b7d1'},
                'Fast Food': {'color': '#96ceb4'},
                'Bars & Pubs': {'color': '#feca57'},
                'Delivery': {'color': '#ff9ff3'},
                'Snacks': {'color': '#54a0ff'}
            }
        }
    }

def test_layout_calculation():
    """Test the layout calculation logic directly"""
    categories = create_test_categories()
    
    # Simulate the parameters from the app
    available_width = 891
    available_height = 242
    header_height = 30
    button_height = 30
    spacing_v = 5
    spacing_h = 10
    
    # Calculate parameters like the real app does
    usable_height = available_height - header_height - 20
    max_buttons_per_column_height = max(1, usable_height // (button_height + spacing_v))
    
    print(f"Available dimensions: {available_width} × {available_height}")
    print(f"Usable height: {usable_height}px")
    print(f"Max buttons per column (height): {max_buttons_per_column_height}")
    print()
    
    for cat_name, cat_data in categories.items():
        subcategories = list(cat_data.get('subcategories', {}).items())
        num_subcategories = len(subcategories)
        
        print(f"Category: {cat_name}")
        print(f"Subcategories: {num_subcategories}")
        print(f"Names: {[name for name, _ in subcategories]}")
        
        # Calculate layout using our new algorithm
        min_columns_needed = max(1, (num_subcategories + max_buttons_per_column_height - 1) // max_buttons_per_column_height)
        max_subcat_columns = 10  # Assuming width allows many columns
        columns_needed = min(min_columns_needed, max_subcat_columns)
        buttons_per_column = max(1, (num_subcategories + columns_needed - 1) // columns_needed)
        buttons_per_column = min(buttons_per_column, max_buttons_per_column_height)
        
        print(f"Layout: {columns_needed} columns × {buttons_per_column} buttons per column")
        
        # Show distribution using the NEW button placement logic
        # Fill first column to max capacity first
        remaining = num_subcategories
        distribution = []
        
        for col in range(columns_needed):
            if col == 0:
                # First column gets max capacity
                buttons_in_col = min(max_buttons_per_column_height, remaining)
            else:
                # Subsequent columns distribute remaining evenly
                remaining_cols = columns_needed - col
                buttons_in_col = min(max_buttons_per_column_height, (remaining + remaining_cols - 1) // remaining_cols)
            
            distribution.append(buttons_in_col)
            remaining -= buttons_in_col
        
        print(f"Distribution: {' + '.join(map(str, distribution))} = {sum(distribution)}")
        
        # Show actual button placement
        print("Button placement:")
        for i in range(num_subcategories):
            if i < max_buttons_per_column_height:
                col = 0
                row = i
            else:
                remaining_items = i - max_buttons_per_column_height
                col = 1 + (remaining_items // max_buttons_per_column_height)
                row = remaining_items % max_buttons_per_column_height
            
            col = min(col, columns_needed - 1)
            print(f"  Button {i}: row {row}, col {col}")
        
        print()

if __name__ == "__main__":
    test_layout_calculation()
