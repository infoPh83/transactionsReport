#!/usr/bin/env python3
"""
Test the smart width allocation with realistic data matching the user's scenario.
"""

def test_smart_allocation():
    """Test with much more conservative calculations to account for all margins"""
    
    # User's data
    categories = {
        'Personal': 14,    # subcategories
        'Business': 6,     # subcategories  
        'Household': 2     # subcategories
    }
    
    # Parameters with VERY CONSERVATIVE calculations
    available_width = 891  # From debug output
    max_buttons_per_column_height = 5
    spacing_h = 10  # Match actual grid spacing
    subcat_spacing_h = 12  # Keep the same
    
    # Much more conservative calculation accounting for ALL margins
    min_button_width = 80  # Narrower (was 100)
    max_button_width = 140  # Narrower (was 200)
    category_margin_overhead = 15  # Account for all category-level margins
    
    min_category_width = min_button_width + spacing_h + category_margin_overhead
    max_main_categories_no_hscroll = max(1, available_width // min_category_width)
    
    print("=== ULTRA CONSERVATIVE SPACING TEST ===")
    print(f"Available width: {available_width}px")
    print(f"Max buttons per column: {max_buttons_per_column_height}")
    print(f"Min button width: {min_button_width}px (narrower)")
    print(f"Max button width: {max_button_width}px (narrower)")
    print(f"Min category width: {min_category_width}px")
    print(f"Max main categories without scroll: {max_main_categories_no_hscroll}")
    print()
    
    # First pass: Calculate optimal column needs
    category_column_needs = {}
    total_columns_needed = 0
    
    for cat_name, num_subcategories in categories.items():
        min_columns_needed = max(1, (num_subcategories + max_buttons_per_column_height - 1) // max_buttons_per_column_height)
        category_column_needs[cat_name] = min_columns_needed
        total_columns_needed += min_columns_needed
        
        print(f"{cat_name} ({num_subcategories} subcats) needs {min_columns_needed} columns")
    
    print(f"\nTotal columns needed: {total_columns_needed}")
    print(f"Available space: {max_main_categories_no_hscroll}")
    
    # Check if we can fit optimally
    if total_columns_needed <= max_main_categories_no_hscroll:
        print("\n✅ OPTIMAL LAYOUT POSSIBLE WITH ULTRA CONSERVATIVE SPACING")
        
        for cat_name, num_subcategories in categories.items():
            columns_needed = category_column_needs[cat_name]
            width_for_this_category = (available_width * columns_needed) // total_columns_needed
            
            # Account for ALL spacing and margins
            spacing_overhead = (columns_needed - 1) * subcat_spacing_h + 25  # 10px grid + 15px overhead
            usable_width_per_category = width_for_this_category - spacing_overhead
            button_width = min(max_button_width, max(min_button_width, usable_width_per_category // columns_needed))
            
            # Calculate distribution
            remaining = num_subcategories
            distribution = []
            for col in range(columns_needed):
                if col == 0:
                    buttons_in_col = min(max_buttons_per_column_height, remaining)
                else:
                    remaining_cols = columns_needed - col
                    buttons_in_col = min(max_buttons_per_column_height, (remaining + remaining_cols - 1) // remaining_cols)
                distribution.append(buttons_in_col)
                remaining -= buttons_in_col
            
            print(f"{cat_name}: {columns_needed} cols, {width_for_this_category}px total, {usable_width_per_category}px usable, {button_width}px buttons, dist: {distribution}")
    else:
        print(f"\n❌ NOT ENOUGH SPACE - need {total_columns_needed} but only have {max_main_categories_no_hscroll}")
        print("Would fall back to equal distribution")

if __name__ == "__main__":
    test_smart_allocation()
