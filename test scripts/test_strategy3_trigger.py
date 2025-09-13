"""
Test to trigger Strategy 3 by temporarily adding more subcategories
"""
import json

# Load current categories
with open('categories.json', 'r') as f:
    categories = json.load(f)

# Backup original
with open('categories_backup.json', 'w') as f:
    json.dump(categories, f, indent=2)

# Add one more subcategory to Personal to trigger Strategy 3
# This will make Personal need 5 columns instead of 4, totaling 10 columns (5+5)
# which exceeds the 9 available, triggering Strategy 3
categories['Personal']['subcategories']['Extra Test'] = "no associations"

# Save modified categories
with open('categories.json', 'w') as f:
    json.dump(categories, f, indent=2)

print("Added 'Extra Test' subcategory to Personal")
print("Personal now has 21 subcategories (was 20)")
print("This should trigger Strategy 3: Vertical scroll only")
print("Expected layout:")
print("  Personal: 21 subcats → 4 cols × 6 rows")  
print("  Business: 21 subcats → 4 cols × 6 rows")
print("")
print("Now switch to the categorise tab in the application to see Strategy 3 in action!")
print("When done testing, run: python restore_categories.py")
