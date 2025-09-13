"""
Restore original categories after testing Strategy 3
"""
import json
import os

# Restore from backup
if os.path.exists('categories_backup.json'):
    with open('categories_backup.json', 'r') as f:
        categories = json.load(f)
    
    with open('categories.json', 'w') as f:
        json.dump(categories, f, indent=2)
    
    os.remove('categories_backup.json')
    print("✅ Original categories restored")
    print("Personal back to 20 subcategories")
    print("Switch to categorise tab to see normal layout")
else:
    print("❌ No backup found")
