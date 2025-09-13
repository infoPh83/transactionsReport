#!/usr/bin/env python3
"""
Test script to verify widget replacement logic works correctly
"""

import sys
from PyQt5.QtWidgets import QApplication, QDialog, QVBoxLayout, QListWidget
from PyQt5.QtCore import Qt

# Import our UI and DragDropListWidget
try:
    from ui.my_interface import Ui_Dialog
    # Import DragDropListWidget from main.py (we'll need to extract it)
    # For now, let's just test the basic structure
    
    def test_widget_replacement():
        print("=== Widget Replacement Test ===")
        
        app = QApplication(sys.argv)
        
        # Create dialog and setup UI
        dialog = QDialog()
        ui_dialog = Ui_Dialog()
        ui_dialog.setupUi(dialog)
        
        print(f"Original nativeCategoriesList_2 type: {type(ui_dialog.nativeCategoriesList_2)}")
        print(f"Original myCategoriesList_2 type: {type(ui_dialog.myCategoriesList_2)}")
        
        # Check parents and layouts
        native_parent = ui_dialog.nativeCategoriesList_2.parent()
        my_parent = ui_dialog.myCategoriesList_2.parent()
        
        print(f"Native parent: {native_parent.objectName() if native_parent else None}")
        print(f"My parent: {my_parent.objectName() if my_parent else None}")
        
        if native_parent:
            parent_layout = native_parent.layout()
            print(f"Parent layout type: {type(parent_layout)}")
            
            if parent_layout:
                print(f"Layout item count: {parent_layout.count()}")
                for i in range(parent_layout.count()):
                    item = parent_layout.itemAt(i)
                    if item and item.widget():
                        widget = item.widget()
                        print(f"  Item {i}: {widget.objectName()} ({type(widget)})")
                        
                        # Check if this is one of our widgets
                        if widget == ui_dialog.nativeCategoriesList_2:
                            print(f"    ^ This is nativeCategoriesList_2 at index {i}")
                        elif widget == ui_dialog.myCategoriesList_2:
                            print(f"    ^ This is myCategoriesList_2 at index {i}")
        
        app.quit()
        return True
        
    if __name__ == "__main__":
        test_widget_replacement()
        
except Exception as e:
    print(f"Test failed: {e}")
    import traceback
    traceback.print_exc()
