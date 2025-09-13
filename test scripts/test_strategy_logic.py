#!/usr/bin/env python3
"""
Test the strategy selection logic directly without GUI dependencies
"""

def test_strategy_selection():
    """Test the strategy selection logic with different scenarios"""
    
    def calculate_strategy(num_main_categories, total_columns_needed, max_main_categories_no_hscroll, available_width, min_button_width, subcat_spacing_h):
        """Simulate the strategy calculation logic"""
        
        if num_main_categories > max_main_categories_no_hscroll:
            return "Strategy 2: Horizontal scroll only (too many main categories)"
        
        elif total_columns_needed <= available_width // (min_button_width + subcat_spacing_h):
            return "Strategy 1: No scrolls (everything fits perfectly)"
        
        else:
            return "Strategy 3: Vertical scroll only (optimize subcategories)"
    
    # Test scenarios
    scenarios = [
        {
            'name': 'Small categories (Strategy 1)',
            'num_main_categories': 2,
            'total_columns_needed': 6,
            'max_main_categories_no_hscroll': 8,
            'available_width': 800,
            'min_button_width': 80,
            'subcat_spacing_h': 12
        },
        {
            'name': 'Too many main categories (Strategy 2)',
            'num_main_categories': 10,
            'total_columns_needed': 15,
            'max_main_categories_no_hscroll': 8,
            'available_width': 800,
            'min_button_width': 80,
            'subcat_spacing_h': 12
        },
        {
            'name': 'Personal(21) + Business(17) = 38 subcats (Strategy 3)',
            'num_main_categories': 2,
            'total_columns_needed': 9,  # Personal needs 5 cols, Business needs 4 cols
            'max_main_categories_no_hscroll': 8,
            'available_width': 800,
            'min_button_width': 80,
            'subcat_spacing_h': 12
        }
    ]
    
    print("STRATEGY SELECTION TEST")
    print("=" * 60)
    
    for scenario in scenarios:
        strategy = calculate_strategy(
            scenario['num_main_categories'],
            scenario['total_columns_needed'],
            scenario['max_main_categories_no_hscroll'],
            scenario['available_width'],
            scenario['min_button_width'],
            scenario['subcat_spacing_h']
        )
        
        print(f"\n📋 {scenario['name']}:")
        print(f"   Main categories: {scenario['num_main_categories']}")
        print(f"   Total columns needed: {scenario['total_columns_needed']}")
        print(f"   Max main categories without scroll: {scenario['max_main_categories_no_hscroll']}")
        print(f"   Available width: {scenario['available_width']}px")
        
        # Calculate max columns that fit
        max_columns_fit = scenario['available_width'] // (scenario['min_button_width'] + scenario['subcat_spacing_h'])
        print(f"   Max columns that fit: {max_columns_fit}")
        
        print(f"   🎯 RESULT: {strategy}")
        
        # Show the logic
        if scenario['num_main_categories'] > scenario['max_main_categories_no_hscroll']:
            print(f"   📝 Logic: {scenario['num_main_categories']} main categories > {scenario['max_main_categories_no_hscroll']} max → Strategy 2")
        elif scenario['total_columns_needed'] <= max_columns_fit:
            print(f"   📝 Logic: {scenario['total_columns_needed']} total columns <= {max_columns_fit} fit → Strategy 1")
        else:
            print(f"   📝 Logic: {scenario['num_main_categories']} main categories <= {scenario['max_main_categories_no_hscroll']} max BUT {scenario['total_columns_needed']} total columns > {max_columns_fit} fit → Strategy 3")

if __name__ == '__main__':
    test_strategy_selection()
