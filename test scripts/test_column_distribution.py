#!/usr/bin/env python3
"""
Test script to verify the column distribution logic for category buttons.
This simulates the scenario where we have 7 subcategories and want to verify
they get distributed as 2 columns × 5 rows instead of 3 columns × 3 rows.
"""

def test_column_distribution():
    """Test the column distribution algorithm"""
    
    # Simulate the parameters from our real scenario
    num_subcategories = 7
    max_buttons_per_column_height = 5  # Based on 192px height ÷ 35px per button
    max_subcat_columns = 10  # Width allows many columns
    
    print(f"Testing with {num_subcategories} subcategories")
    print(f"Max buttons per column (height): {max_buttons_per_column_height}")
    print(f"Max columns (width): {max_subcat_columns}")
    print()
    
    # Apply our new algorithm
    # ALWAYS prefer to use available height optimally instead of spreading horizontally
    # Calculate minimum columns needed to utilize height fully
    min_columns_needed = max(1, (num_subcategories + max_buttons_per_column_height - 1) // max_buttons_per_column_height)
    
    # Ensure we don't exceed width constraint
    columns_needed = min(min_columns_needed, max_subcat_columns)
    
    # Calculate buttons per column based on chosen columns
    buttons_per_column = max(1, (num_subcategories + columns_needed - 1) // columns_needed)
    
    # Cap by available height
    buttons_per_column = min(buttons_per_column, max_buttons_per_column_height)
    
    print("Case: Height-optimized layout")
    print(f"  min_columns_needed = max(1, ({num_subcategories} + {max_buttons_per_column_height} - 1) // {max_buttons_per_column_height}) = {min_columns_needed}")
    print(f"  chosen_columns = min({min_columns_needed}, {max_subcat_columns}) = {columns_needed}")
    print(f"  buttons_per_column = max(1, ({num_subcategories} + {columns_needed} - 1) // {columns_needed}) = {buttons_per_column}")
    print(f"  capped_buttons_per_column = min({buttons_per_column}, {max_buttons_per_column_height}) = {buttons_per_column}")
    
    print()
    print(f"RESULT: {columns_needed} columns × {buttons_per_column} buttons per column")
    
    # Calculate how many buttons in each column
    remaining_buttons = num_subcategories
    column_distributions = []
    for col in range(columns_needed):
        buttons_in_this_col = min(buttons_per_column, remaining_buttons)
        column_distributions.append(buttons_in_this_col)
        remaining_buttons -= buttons_in_this_col
    
    print(f"Column distribution: {' + '.join(map(str, column_distributions))} = {sum(column_distributions)}")
    
    # Verify this is better than the old algorithm
    print()
    print("=== COMPARISON WITH OLD ALGORITHM ===")
    
    # Old algorithm
    old_ideal_buttons_per_column = min(max_buttons_per_column_height, max(2, num_subcategories // 2))
    old_columns_needed = max(1, (num_subcategories + old_ideal_buttons_per_column - 1) // old_ideal_buttons_per_column)
    
    print(f"Old algorithm:")
    print(f"  ideal_buttons_per_column = min({max_buttons_per_column_height}, max(2, {num_subcategories} // 2)) = {old_ideal_buttons_per_column}")
    print(f"  columns_needed = max(1, ({num_subcategories} + {old_ideal_buttons_per_column} - 1) // {old_ideal_buttons_per_column}) = {old_columns_needed}")
    
    # Calculate old distribution
    old_remaining = num_subcategories
    old_distribution = []
    for col in range(old_columns_needed):
        buttons_in_col = min(old_ideal_buttons_per_column, old_remaining)
        old_distribution.append(buttons_in_col)
        old_remaining -= buttons_in_col
    
    print(f"Old result: {old_columns_needed} columns × {old_ideal_buttons_per_column} buttons per column")
    print(f"Old distribution: {' + '.join(map(str, old_distribution))} = {sum(old_distribution)}")
    
    print()
    print("=== COMPARISON SUMMARY ===")
    print(f"New: {columns_needed} columns, distribution: {column_distributions}")
    print(f"Old: {old_columns_needed} columns, distribution: {old_distribution}")
    
    if columns_needed < old_columns_needed:
        print("✅ NEW ALGORITHM IS BETTER: Uses fewer columns (better height utilization)")
    elif columns_needed == old_columns_needed:
        print("⚖️ SAME COLUMN COUNT: Both algorithms produce similar results")
    else:
        print("❌ OLD ALGORITHM WAS BETTER: New algorithm uses more columns")

def test_multiple_scenarios():
    """Test multiple scenarios to verify the algorithm works well"""
    
    scenarios = [
        (7, 5, 10, "Original problem case"),
        (5, 5, 10, "Exact fit in one column"),
        (6, 5, 10, "Just over one column"),
        (10, 5, 10, "Two full columns"),
        (12, 5, 3, "Width constrained"),
        (3, 5, 10, "Small number of items"),
        (15, 5, 10, "Many items")
    ]
    
    for num_subcategories, max_buttons_per_column_height, max_subcat_columns, description in scenarios:
        print(f"\n=== {description} ===")
        print(f"Items: {num_subcategories}, Max per column: {max_buttons_per_column_height}, Max columns: {max_subcat_columns}")
        
        # New algorithm
        min_columns_needed = max(1, (num_subcategories + max_buttons_per_column_height - 1) // max_buttons_per_column_height)
        columns_needed = min(min_columns_needed, max_subcat_columns)
        buttons_per_column = max(1, (num_subcategories + columns_needed - 1) // columns_needed)
        buttons_per_column = min(buttons_per_column, max_buttons_per_column_height)
        
        # Calculate distribution using NEW logic: fill first column to max capacity first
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
        
        print(f"Result: {columns_needed} columns × {buttons_per_column} max per column")
        print(f"Distribution: {' + '.join(map(str, distribution))} = {sum(distribution)}")
        
        # Check if all items are placed
        if sum(distribution) != num_subcategories:
            print(f"❌ ERROR: Distribution doesn't add up! Expected {num_subcategories}, got {sum(distribution)}")
        else:
            print("✅ All items placed correctly")

if __name__ == "__main__":
    test_column_distribution()
    test_multiple_scenarios()
