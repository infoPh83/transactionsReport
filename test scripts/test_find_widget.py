#!/usr/bin/env python3
"""
Test script to specifically debug the find_widget_in_layouts function
"""

import sys
from PyQt5.QtWidgets import QApplication, QDialog, QVBoxLayout, QListWidget, QLayout
from PyQt5.QtCore import Qt

try:
    from ui.my_interface import Ui_Dialog
    
    def find_widget_in_layouts_test(parent_widget, target_widget):
        """Test version of find_widget_in_layouts with debug output"""
        
        def search_layout(layout, depth=0):
            """Recursively search a layout for the target widget"""
            indent = "  " * depth
            print(f"{indent}Searching layout: {type(layout)} with {layout.count()} items")
            
            if not layout:
                return None, -1
                
            # Check direct children of this layout
            for i in range(layout.count()):
                item = layout.itemAt(i)
                if not item:
                    print(f"{indent}  Item {i}: None")
                    continue
                    
                print(f"{indent}  Item {i}: {type(item)}")
                
                # Check if this item is our target widget
                if item.widget() == target_widget:
                    print(f"{indent}    ✓ FOUND target widget at index {i}!")
                    return layout, i
                elif item.widget():
                    widget = item.widget()
                    print(f"{indent}    Widget: {widget.objectName()} ({type(widget)})")
                
                # If this item contains a sub-layout, search it recursively
                if item.layout():
                    print(f"{indent}    Has sub-layout, searching recursively...")
                    sub_layout, sub_index = search_layout(item.layout(), depth + 1)
                    if sub_layout:
                        return sub_layout, sub_index
            
            return None, -1
        
        # Start with the parent widget's main layout
        main_layout = parent_widget.layout()
        print(f"Parent widget: {parent_widget.objectName()}")
        print(f"Main layout: {type(main_layout)}")
        
        if main_layout:
            result = search_layout(main_layout)
            if result[0] is not None:  # Found in main layout
                return result
        
        # If no main layout, check if any child widgets have layouts
        print("No main layout or not found in main layout, checking child layouts...")
        for child in parent_widget.findChildren(QLayout):
            print(f"Checking child layout: {type(child)}")
            layout, index = search_layout(child)
            if layout:
                return layout, index
        
        return None, -1
    
    def test_find_widget():
        print("=== Find Widget in Layouts Test ===")
        
        app = QApplication(sys.argv)
        
        # Create dialog and setup UI
        dialog = QDialog()
        ui_dialog = Ui_Dialog()
        ui_dialog.setupUi(dialog)
        
        # Test finding nativeCategoriesList_2
        print("\n--- Testing nativeCategoriesList_2 ---")
        native_parent = ui_dialog.nativeCategoriesList_2.parent()
        result = find_widget_in_layouts_test(native_parent, ui_dialog.nativeCategoriesList_2)
        print(f"Result: layout={type(result[0]) if result[0] else None}, index={result[1]}")
        
        # Test finding myCategoriesList_2
        print("\n--- Testing myCategoriesList_2 ---")
        my_parent = ui_dialog.myCategoriesList_2.parent()
        result = find_widget_in_layouts_test(my_parent, ui_dialog.myCategoriesList_2)
        print(f"Result: layout={type(result[0]) if result[0] else None}, index={result[1]}")
        
        app.quit()
        return True
        
    if __name__ == "__main__":
        test_find_widget()
        
except Exception as e:
    print(f"Test failed: {e}")
    import traceback
    traceback.print_exc()
