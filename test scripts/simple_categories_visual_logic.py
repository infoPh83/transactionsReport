#!/usr/bin/env python3
"""
SIMPLIFIED Categories Visual Logic - Clean Implementation

This implements the straightforward logic:
- 1 chart needed: 4 rows (chart, empty, data, separator)
- 2 charts needed: 6 rows (upper_chart, empty, data, empty, lower_chart, separator)
- Sequential allocation - no complex positioning logic
"""

def calculate_simple_categories_visual_layout(categories_data):
    """
    Calculate simple, sequential layout for Categories Visual
    
    Args:
        categories_data: dict with category names as keys and data indicating chart needs
    
    Returns:
        dict: category_name -> {'data_row': int, 'upper_chart_row': int|None, 'lower_chart_row': int|None, 'total_rows': int}
    """
    layout = {}
    current_row = 5  # Start at row 5 (after headers)
    
    for category_name, data in categories_data.items():
        # Determine chart needs based on data
        has_positive = any(v > 0 for v in data.values() if isinstance(v, (int, float)))
        has_negative = any(v < 0 for v in data.values() if isinstance(v, (int, float)))
        
        if has_positive and has_negative:
            # TWO CHARTS NEEDED: 6 rows total
            # Row allocation:
            # current_row: upper chart
            # current_row + 1: empty
            # current_row + 2: data
            # current_row + 3: empty  
            # current_row + 4: lower chart
            # current_row + 5: separator (empty)
            
            layout[category_name] = {
                'data_row': current_row + 2,
                'upper_chart_row': current_row,
                'lower_chart_row': current_row + 4,
                'total_rows': 6,
                'chart_count': 2
            }
            current_row += 6  # Move to next category block
            
        elif has_positive or has_negative:
            # ONE CHART NEEDED: 4 rows total
            # Two possible layouts:
            
            if has_positive:
                # Positive chart goes above data
                # current_row: chart
                # current_row + 1: empty
                # current_row + 2: data
                # current_row + 3: separator (empty)
                
                layout[category_name] = {
                    'data_row': current_row + 2,
                    'upper_chart_row': current_row,
                    'lower_chart_row': None,
                    'total_rows': 4,
                    'chart_count': 1
                }
                
            else:  # has_negative
                # Negative chart goes below data
                # current_row: data
                # current_row + 1: empty
                # current_row + 2: chart
                # current_row + 3: separator (empty)
                
                layout[category_name] = {
                    'data_row': current_row,
                    'upper_chart_row': None,
                    'lower_chart_row': current_row + 2,
                    'total_rows': 4,
                    'chart_count': 1
                }
                
            current_row += 4  # Move to next category block
            
        else:
            # NO CHARTS NEEDED: 2 rows (data + separator)
            layout[category_name] = {
                'data_row': current_row,
                'upper_chart_row': None,
                'lower_chart_row': None,
                'total_rows': 2,
                'chart_count': 0
            }
            current_row += 2
    
    return layout

def test_simple_layout():
    """Test the simple layout logic"""
    print("Testing Simple Categories Visual Layout")
    print("=" * 50)
    
    # Test data
    test_categories = {
        'bills': {1: -100, 2: -120, 3: -90},  # Only negative
        'grocery': {1: -80, 2: 150, 3: -60}, # Both positive and negative  
        'income': {1: 2000, 2: 2000, 3: 2000}, # Only positive
        'gym': {1: -50, 2: -50, 3: -50}, # Only negative
    }
    
    layout = calculate_simple_categories_visual_layout(test_categories)
    
    print("Layout Results:")
    for category, info in layout.items():
        print(f"\n{category}:")
        print(f"  Data row: {info['data_row']}")
        print(f"  Upper chart: {info['upper_chart_row']}")
        print(f"  Lower chart: {info['lower_chart_row']}")
        print(f"  Total rows: {info['total_rows']}")
        print(f"  Charts needed: {info['chart_count']}")
    
    print(f"\nTotal rows used: {max(info['data_row'] + info['total_rows'] - 1 for info in layout.values())}")
    
    # Verify no overlaps
    all_used_rows = []
    for category, info in layout.items():
        if info['upper_chart_row']:
            all_used_rows.append(('upper_chart', category, info['upper_chart_row']))
        if info['lower_chart_row']:
            all_used_rows.append(('lower_chart', category, info['lower_chart_row']))
        all_used_rows.append(('data', category, info['data_row']))
    
    # Check for conflicts
    row_usage = {}
    for usage_type, category, row in all_used_rows:
        if row in row_usage:
            print(f"CONFLICT: Row {row} used by both {row_usage[row]} and {usage_type}({category})")
        else:
            row_usage[row] = f"{usage_type}({category})"
    
    if not any("CONFLICT" in str(usage) for usage in row_usage.values()):
        print("✅ No row conflicts detected - layout is valid!")

if __name__ == "__main__":
    test_simple_layout()
