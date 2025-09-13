#!/usr/bin/env python3
"""
Test script for Notes field editing functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QTableView, QLabel
from PyQt5.QtCore import Qt

# Import our custom model
from main import DataFrameTableModel, show_dataframe_in_table

def test_notes_editing():
    """Test the Notes field editing functionality"""
    
    app = QApplication(sys.argv)
    
    # Create test data with Notes column
    test_data = {
        'ID': [1, 2, 3, 4],
        'Date': ['2025-01-15', '2025-01-16', '2025-01-17', '2025-01-18'],
        'Counter Party': ['Store A', 'Store B', 'Store C', 'Store D'], 
        'Description': ['Purchase 1', 'Purchase 2', 'Purchase 3', 'Purchase 4'],
        'Amount': [-25.50, -45.00, 150.75, -12.30],
        'My Cat': ['Shopping', '', 'Income', 'Food'],
        'Notes': ['', 'Monthly subscription', '', 'Lunch with colleagues']
    }
    
    df = pd.DataFrame(test_data)
    
    # Create main window
    window = QMainWindow()
    window.setWindowTitle("Notes Editing Test")
    window.resize(800, 400)
    
    # Create central widget and layout
    central_widget = QWidget()
    window.setCentralWidget(central_widget)
    layout = QVBoxLayout(central_widget)
    
    # Add instructions
    instructions = QLabel("""
    📝 Notes Field Editing Test
    
    Instructions:
    • The Notes column should have a light blue background
    • Double-click on any Notes cell to edit it
    • Press Enter to save your changes
    • Empty Notes cells will show "Click to add notes (editable)" tooltip
    • Notes with content will show "Click to edit notes" tooltip
    """)
    instructions.setWordWrap(True)
    instructions.setStyleSheet("padding: 10px; background-color: #f0f0f0; border: 1px solid #ccc;")
    layout.addWidget(instructions)
    
    # Create table view
    table_view = QTableView()
    layout.addWidget(table_view)
    
    # Use our show_dataframe_in_table function to display the data
    show_dataframe_in_table(df, table_view, mode="highlight_negative", enable_sorting=True)
    
    # Enable selection of individual cells
    table_view.setSelectionBehavior(QTableView.SelectItems)
    table_view.setSelectionMode(QTableView.SingleSelection)
    
    window.show()
    
    print("✅ Notes editing test window created")
    print("📝 Try editing the Notes column cells")
    print("💡 Look for the light blue background in Notes cells")
    print("🔧 Double-click to edit, Enter to save changes")
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    test_notes_editing()
