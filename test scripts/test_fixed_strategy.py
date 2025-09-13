#!/usr/bin/env python3
"""
Test the fixed Strategy 3 implementation
"""

def test_strategy_debug_messages():
    """Test that debug messages show correct information"""
    
    # Test configuration
    available_width = 891
    min_button_width = 80
    subcat_spacing_h = 12
    spacing_h = 10
    category_margin_overhead = 20
    
    # Calculate the same values as the actual code
    min_category_width = min_button_width + spacing_h + category_margin_overhead
    max_main_categories_no_hscroll = max(1, available_width // min_category_width)
    max_total_columns_fit = available_width // (min_button_width + subcat_spacing_h)
    
    print("FIXED DEBUG MESSAGE CALCULATION")
    print("=" * 50)
    print(f"Available width: {available_width}px")
    print(f"Min button width: {min_button_width}px")
    print(f"Subcat spacing: {subcat_spacing_h}px")
    print(f"Category margin overhead: {category_margin_overhead}px")
    print(f"")
    print(f"Min category width: {min_category_width}px")
    print(f"Max main categories without horizontal scroll: {max_main_categories_no_hscroll}")
    print(f"Max total subcategory columns that fit: {max_total_columns_fit}")
    print("")
    
    # Test scenarios
    scenarios = [
        {
            'name': 'Original 9 columns scenario',
            'num_main_categories': 2,
            'total_columns_needed': 9,
            'personal_subcats': 20,
            'business_subcats': 21
        },
        {
            'name': 'Overflow scenario (10 columns)',
            'num_main_categories': 2,
            'total_columns_needed': 10,
            'personal_subcats': 21,
            'business_subcats': 21
        }
    ]
    
    for scenario in scenarios:
        print(f"SCENARIO: {scenario['name']}")
        print("-" * 40)
        
        # Strategy logic
        if scenario['num_main_categories'] > max_main_categories_no_hscroll:
            strategy = "Strategy 2: Horizontal scroll only"
            reason = f"{scenario['num_main_categories']} main categories > {max_main_categories_no_hscroll} available"
        elif scenario['total_columns_needed'] <= max_total_columns_fit:
            strategy = "Strategy 1: No scrolls needed"
            reason = f"All {scenario['total_columns_needed']} columns fit in {max_total_columns_fit} available columns"
        else:
            strategy = "Strategy 3: Vertical scroll only"
            reason = f"Main categories fit ({scenario['num_main_categories']} <= {max_main_categories_no_hscroll}), but total columns needed ({scenario['total_columns_needed']}) > available ({max_total_columns_fit})"
        
        print(f"Result: {strategy}")
        print(f"Logic: {reason}")
        print(f"Personal subcategories: {scenario['personal_subcats']}")
        print(f"Business subcategories: {scenario['business_subcats']}")
        print()

def test_strategy_3_column_allocation():
    """Test Strategy 3 proportional column allocation"""
    
    print("STRATEGY 3 COLUMN ALLOCATION TEST")
    print("=" * 50)
    
    # Scenario: Personal(21) + Business(21) = 42 total, max 8 columns available
    max_total_columns_fit = 8
    personal_subcats = 21
    business_subcats = 21
    total_subcategories = personal_subcats + business_subcats
    max_buttons_per_column_height = 5
    
    print(f"Total subcategories: {total_subcategories}")
    print(f"Max columns available: {max_total_columns_fit}")
    print(f"Max buttons per column (height): {max_buttons_per_column_height}")
    print()
    
    # Calculate for Personal
    personal_proportional_share = personal_subcats / total_subcategories
    personal_max_columns = int(max_total_columns_fit * personal_proportional_share)
    personal_max_columns = max(1, personal_max_columns)
    personal_min_columns_needed = max(1, (personal_subcats + max_buttons_per_column_height - 1) // max_buttons_per_column_height)
    personal_columns_used = min(personal_min_columns_needed, personal_max_columns)
    personal_buttons_per_column = max(1, (personal_subcats + personal_columns_used - 1) // personal_columns_used)
    
    # Calculate for Business  
    business_proportional_share = business_subcats / total_subcategories
    business_max_columns = int(max_total_columns_fit * business_proportional_share)
    business_max_columns = max(1, business_max_columns)
    business_min_columns_needed = max(1, (business_subcats + max_buttons_per_column_height - 1) // max_buttons_per_column_height)
    business_columns_used = min(business_min_columns_needed, business_max_columns)
    business_buttons_per_column = max(1, (business_subcats + business_columns_used - 1) // business_columns_used)
    
    print(f"PERSONAL ({personal_subcats} subcategories):")
    print(f"  Proportional share: {personal_proportional_share:.2f}")
    print(f"  Max columns allowed: {personal_max_columns}")
    print(f"  Min columns needed: {personal_min_columns_needed}")
    print(f"  Columns used: {personal_columns_used}")
    print(f"  Buttons per column: {personal_buttons_per_column}")
    print()
    
    print(f"BUSINESS ({business_subcats} subcategories):")
    print(f"  Proportional share: {business_proportional_share:.2f}")
    print(f"  Max columns allowed: {business_max_columns}")
    print(f"  Min columns needed: {business_min_columns_needed}")
    print(f"  Columns used: {business_columns_used}")
    print(f"  Buttons per column: {business_buttons_per_column}")
    print()
    
    total_columns_used = personal_columns_used + business_columns_used
    print(f"TOTAL COLUMNS USED: {total_columns_used} (of {max_total_columns_fit} available)")
    print(f"Expected layout distribution:")
    print(f"  Personal: {personal_columns_used} columns × {personal_buttons_per_column} rows = {personal_columns_used * personal_buttons_per_column} buttons ({personal_subcats} needed)")
    print(f"  Business: {business_columns_used} columns × {business_buttons_per_column} rows = {business_columns_used * business_buttons_per_column} buttons ({business_subcats} needed)")

if __name__ == '__main__':
    test_strategy_debug_messages()
    print()
    test_strategy_3_column_allocation()
