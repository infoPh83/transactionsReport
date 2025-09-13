#!/usr/bin/env python3
"""
Quick test to show the expected layout calculation with 7 subcategories
"""

def test_layout_calculation():
    """Test the layout calculation logic with 7 subcategories"""
    
    print("=== Layout Calculation Test ===")
    
    # Your actual data
    total_subcategories = 7
    button_width = 120
    spacing_h = 15
    
    # Test different available widths
    test_widths = [260, 600, 800, 1000]
    
    for available_width in test_widths:
        print(f"\n--- Available width: {available_width}px ---")
        
        # Calculate columns
        column_width = button_width + spacing_h  # 135px per column
        max_possible_columns = max(1, available_width // column_width)
        
        print(f"Column width needed: {column_width}px")
        print(f"Max possible columns: {max_possible_columns}")
        
        # Calculate buttons per column
        if total_subcategories <= max_possible_columns:
            buttons_per_column = 1
        else:
            buttons_per_column = max(1, (total_subcategories + max_possible_columns - 1) // max_possible_columns)
        
        # Apply override for better layout
        if total_subcategories >= 4 and buttons_per_column > 3:
            buttons_per_column = min(4, max(2, total_subcategories // 2))
            print(f"Override applied: buttons_per_column = {buttons_per_column}")
        
        # Calculate actual columns needed
        columns_needed = max(1, (total_subcategories + buttons_per_column - 1) // buttons_per_column)
        
        print(f"Buttons per column: {buttons_per_column}")
        print(f"Columns needed: {columns_needed}")
        print(f"Layout: {columns_needed} columns × {buttons_per_column} rows (max)")
        
        # Show the actual distribution
        for col in range(columns_needed):
            start_btn = col * buttons_per_column
            end_btn = min(start_btn + buttons_per_column, total_subcategories)
            count = end_btn - start_btn
            print(f"  Column {col + 1}: {count} buttons")

if __name__ == "__main__":
    test_layout_calculation()
