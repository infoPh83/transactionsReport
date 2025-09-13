#!/usr/bin/env python3

def test_chart_detection():
    """Test chart detection logic for categories with only negative amounts"""
    
    print("🔍 Testing chart detection logic for negative-only categories...")
    
    # Simulate negative-only category data (like assistants, b. expenses, gym)
    monthly_data = {
        'Jan': -100.0,
        'Feb': -150.0, 
        'Mar': -75.0,
        'Apr': -200.0
    }
    
    category_name = "assistants"
    invertDisplay = True  # This is what's set for expense categories
    
    print(f"\n📊 Testing category: {category_name}")
    print(f"📊 Original monthly data: {monthly_data}")
    print(f"📊 invertDisplay: {invertDisplay}")
    
    # Simulate the display value calculation logic from the function
    display_positive_values = []
    display_negative_values = []
    
    for v in monthly_data.values():
        display_value = -v if invertDisplay else v
        if display_value > 0:
            display_positive_values.append(display_value)
        elif display_value < 0:
            display_negative_values.append(display_value)
    
    print(f"\n📈 Display positive values: {display_positive_values}")
    print(f"📉 Display negative values: {display_negative_values}")
    
    # Simulate chart creation logic
    fixed_positive_row = 5
    fixed_negative_row = 9
    
    print(f"\n🎯 Chart creation logic:")
    
    if display_positive_values and fixed_positive_row > 0:
        print(f"   ✅ Would create POSITIVE chart for '{category_name}' at row {fixed_positive_row}")
        print(f"   💡 This shows expenses as positive bars (which is correct for invertDisplay=True)")
    else:
        print(f"   ❌ Would NOT create positive chart")
        print(f"   🔍 display_positive_values: {len(display_positive_values) if display_positive_values else 0}")
        print(f"   🔍 fixed_positive_row: {fixed_positive_row}")
    
    if display_negative_values and fixed_negative_row > 0:
        print(f"   ✅ Would create NEGATIVE chart for '{category_name}' at row {fixed_negative_row}")
    else:
        print(f"   ⏭️ Would skip negative chart - no negative display values")
        print(f"   🔍 display_negative_values: {len(display_negative_values) if display_negative_values else 0}")

if __name__ == "__main__":
    test_chart_detection()
