from PyQt5.QtWidgets import (QDialog, QTreeWidget, QTreeWidgetItem, QPushButton, 
                            QVBoxLayout, QHBoxLayout, QColorDialog, QLineEdit,
                            QInputDialog, QMessageBox)
from PyQt5.QtGui import QColor
from PyQt5.QtCore import Qt
import pickle
import os

# Import CSV_TYPE_MAPPING to get bank descriptions
try:
    from utils.panda_importer import CSV_TYPE_MAPPING
except ImportError:
    # Fallback if import fails
    CSV_TYPE_MAPPING = {
        1: {"description": "Monzo GBP Statement (2025 format)"},
        2: {"description": "Starling GBP Statement (2025 format)"},
        3: {"description": "Lloyds GBP Statement (2025 format)"},
    }

class CategoryEditor(QDialog):
    def __init__(self, pickle_path=None, categories_data=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Category Manager")
        self.resize(800, 500)  # Made wider to accommodate CSV columns
        self.pickle_path = pickle_path
        self.csv_type_columns = {}  # Maps CSV type ID to column index

        # Main Widgets
        self.tree = QTreeWidget()
        # Start with basic columns, will add CSV columns dynamically
        self.tree.setHeaderLabels(["Name", "Color"])
        self.tree.setColumnCount(2)

        # Buttons
        self.add_category_btn = QPushButton("Add Category")
        self.add_subcategory_btn = QPushButton("Add Subcategory")
        self.edit_btn = QPushButton("Edit")
        self.delete_btn = QPushButton("Delete")
        self.color_btn = QPushButton("Set Color")
        self.save_btn = QPushButton("Save")
        self.exit_btn = QPushButton("Exit")

        # Setup UI
        self.setup_ui()

        # Load categories from provided data first, otherwise try file
        if categories_data:
            try:
                self.setup_csv_columns(categories_data)  # Set up CSV columns based on data
                self.load_categories(categories_data)
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to load categories from data: {e}")
        elif self.pickle_path and os.path.exists(self.pickle_path):
            try:
                with open(self.pickle_path, "rb") as f:
                    data = pickle.load(f)
                self.setup_csv_columns(data)  # Set up CSV columns based on data
                self.load_categories(data)
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to load categories from file: {e}")

    def setup_ui(self):
        # Layout
        main_layout = QVBoxLayout()
        button_layout = QHBoxLayout()
        bottom_layout = QHBoxLayout()

        button_layout.addWidget(self.add_category_btn)
        button_layout.addWidget(self.add_subcategory_btn)
        button_layout.addWidget(self.edit_btn)
        button_layout.addWidget(self.color_btn)
        button_layout.addWidget(self.delete_btn)

        bottom_layout.addStretch()
        bottom_layout.addWidget(self.save_btn)
        bottom_layout.addWidget(self.exit_btn)

        main_layout.addWidget(self.tree)
        main_layout.addLayout(button_layout)
        main_layout.addLayout(bottom_layout)
        self.setLayout(main_layout)

        # Connections
        self.add_category_btn.clicked.connect(self.add_category)
        self.add_subcategory_btn.clicked.connect(self.add_subcategory)
        self.edit_btn.clicked.connect(self.edit_item)
        self.delete_btn.clicked.connect(self.delete_item)
        self.color_btn.clicked.connect(self.set_color)
        self.save_btn.clicked.connect(self.save_categories)
        self.exit_btn.clicked.connect(self.close)

        # Enable/disable buttons based on selection
        self.tree.itemSelectionChanged.connect(self.update_buttons)
        self.update_buttons()

    def setup_csv_columns(self, data):
        """Set up columns for CSV types that have associations"""
        csv_types_with_associations = set()
        
        # Find all CSV types that have associations
        for cat_data in data.values():
            for sub_name, sub_data in cat_data.get('subcategories', {}).items():
                if isinstance(sub_data, dict) and 'csvMappings' in sub_data:
                    csv_types_with_associations.update(sub_data['csvMappings'].keys())
        
        # Add columns for each CSV type with associations
        headers = ["Name", "Color"]
        self.csv_type_columns = {}
        
        for csv_type_id in sorted(csv_types_with_associations):
            # Parse composite key (bank_type_id_nickname) or simple bank_type_id
            if '_' in str(csv_type_id):
                # Composite key format: "bank_type_id_nickname"
                parts = str(csv_type_id).split('_', 1)  # Split only on first underscore
                bank_type_id = int(parts[0])
                nickname_from_key = parts[1]
            else:
                # Simple bank_type_id format
                bank_type_id = int(csv_type_id)
                nickname_from_key = None
            
            # Get bank description
            description = CSV_TYPE_MAPPING.get(bank_type_id, {}).get('description', f'CSV Type {bank_type_id}')
            
            # Use nickname from composite key, or try to find from main window's accounts
            if nickname_from_key:
                nickname = nickname_from_key
            else:
                nickname = self.get_nickname_for_csv_type(bank_type_id)
            
            # Format header with description and nickname (if available)
            if nickname:
                header_text = f"{description}\n({nickname})"
            else:
                header_text = description
                
            headers.append(header_text)
            self.csv_type_columns[csv_type_id] = len(headers) - 1
        
        self.tree.setHeaderLabels(headers)
        self.tree.setColumnCount(len(headers))
        
        # Auto-resize columns for better readability
        self.resize_columns_optimally()
        
        # Enable rich text rendering for HTML formatting
        self.tree.setTextElideMode(Qt.ElideNone)
    
    def get_nickname_for_csv_type(self, csv_type_id):
        """Get nickname for a CSV type from the main window's accounts"""
        try:
            # Get the parent main window to access accounts
            if self.parent() and hasattr(self.parent(), 'accounts'):
                for bank_type_id, nickname in self.parent().accounts:
                    if bank_type_id == csv_type_id:
                        return nickname
        except Exception as e:
            print(f"Could not get nickname for CSV type {csv_type_id}: {e}")
        return None
    
    def resize_columns_optimally(self):
        """Optimize column sizes for better readability"""
        # Resize all columns to contents first
        for i in range(self.tree.columnCount()):
            self.tree.resizeColumnToContents(i)
        
        # Set minimum width for Name column to ensure readability
        name_column_min_width = 200  # Minimum width for Name column
        current_name_width = self.tree.columnWidth(0)
        if current_name_width < name_column_min_width:
            self.tree.setColumnWidth(0, name_column_min_width)
        
        # Set reasonable width for Color column
        self.tree.setColumnWidth(1, 80)
        
        # For CSV columns, set a minimum width to show content properly
        csv_column_min_width = 150
        for csv_type_id, column_index in self.csv_type_columns.items():
            current_width = self.tree.columnWidth(column_index)
            if current_width < csv_column_min_width:
                self.tree.setColumnWidth(column_index, csv_column_min_width)

    def update_buttons(self):
        """Enable/disable buttons based on selection"""
        selected = self.tree.selectedItems()
        has_selection = bool(selected)
        is_category = has_selection and (selected[0].parent() is None)
        
        self.add_subcategory_btn.setEnabled(is_category)
        self.edit_btn.setEnabled(has_selection)
        self.delete_btn.setEnabled(has_selection)
        self.color_btn.setEnabled(has_selection)
    
    def add_category(self):
        name, ok = QInputDialog.getText(self, "New Category", "Category name:")
        if ok and name:
            item = QTreeWidgetItem(self.tree)
            item.setText(0, name)
            item.setData(0, Qt.UserRole, QColor(Qt.gray))  # Default color
            self.update_color_display(item)
    
    def add_subcategory(self):
        parent = self.tree.selectedItems()[0]
        name, ok = QInputDialog.getText(self, "New Subcategory", "Subcategory name:")
        if ok and name:
            item = QTreeWidgetItem(parent)
            item.setText(0, name)
            item.setData(0, Qt.UserRole, parent.data(0, Qt.UserRole))  # Inherit parent color
            self.update_color_display(item)
            parent.setExpanded(True)
    
    def edit_item(self):
        item = self.tree.selectedItems()[0]
        new_name, ok = QInputDialog.getText(self, "Rename", "New name:", text=item.text(0))
        if ok and new_name:
            item.setText(0, new_name)
    
    def delete_item(self):
        item = self.tree.selectedItems()[0]
        parent = item.parent()
        
        if parent:
            parent.removeChild(item)
        else:
            self.tree.takeTopLevelItem(self.tree.indexOfTopLevelItem(item))
    
    def set_color(self):
        item = self.tree.selectedItems()[0]
        color = QColorDialog.getColor(initial=item.data(0, Qt.UserRole), parent=self)
        if color.isValid():
            item.setData(0, Qt.UserRole, color)
            self.update_color_display(item)
            
            # Apply to all subcategories if this is a parent
            if not item.parent():
                for i in range(item.childCount()):
                    child = item.child(i)
                    child.setData(0, Qt.UserRole, color)
                    self.update_color_display(child)
    
    def update_color_display(self, item):
        """Update the color column display"""
        color = item.data(0, Qt.UserRole)
        # removing the text column for color, using background instead
        # item.setText(1, color.name())
        item.setBackground(1, color)
        item.setForeground(1, QColor(Qt.black) if color.lightness() > 128 else QColor(Qt.white))
    
    def get_categories(self):
        """Returns the category structure as a nested dictionary, preserving new format"""
        categories = {}
        for i in range(self.tree.topLevelItemCount()):
            top_item = self.tree.topLevelItem(i)
            subcategories = {}
            
            for j in range(top_item.childCount()):
                child_item = top_item.child(j)
                sub_name = child_item.text(0)
                sub_color = child_item.data(0, Qt.UserRole)
                
                # Check if this subcategory has CSV mappings (indicated by text in CSV columns)
                has_csv_mappings = False
                csv_mappings = {}
                
                for csv_type_id, column_index in self.csv_type_columns.items():
                    csv_text = child_item.text(column_index)
                    if csv_text.strip():
                        has_csv_mappings = True
                        # Parse the CSV text back into the mappings format, handling star symbols
                        raw_categories = [cat.strip() for cat in csv_text.split(',') if cat.strip()]
                        csv_mappings[csv_type_id] = []
                        
                        for raw_cat in raw_categories:
                            if raw_cat.startswith('★'):
                                # Remove star and set forceAssociation to True
                                bank_cat = raw_cat[1:]  # Remove the star symbol
                                force_association = True
                            else:
                                # No star, forceAssociation is False
                                bank_cat = raw_cat
                                force_association = False
                            
                            csv_mappings[csv_type_id].append({
                                'category': bank_cat,
                                'forceAssociation': force_association
                            })
                
                # Use new format if there are CSV mappings, old format otherwise
                if has_csv_mappings:
                    subcategories[sub_name] = {
                        'name': sub_name,
                        'color': sub_color.name() if hasattr(sub_color, 'name') else str(sub_color),
                        'csvMappings': csv_mappings
                    }
                else:
                    # Keep old format for subcategories without CSV mappings
                    # Convert QColor to string
                    color_string = sub_color.name() if hasattr(sub_color, 'name') else str(sub_color)
                    subcategories[sub_name] = color_string
            
            # Convert category color to string
            cat_color = top_item.data(0, Qt.UserRole)
            cat_color_string = cat_color.name() if hasattr(cat_color, 'name') else str(cat_color)
            
            categories[top_item.text(0)] = {
                'color': cat_color_string,
                'subcategories': subcategories
            }
        return categories
    
    def save_categories(self):
        # For in-memory category management, we don't save to file
        # Instead, we just accept the dialog so the main application can retrieve the data
        try:
            # Validate that we have some categories
            data = self.get_categories()
            
            # Close the dialog with accept status so main application knows data is ready
            self.accept()
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Error validating categories: {e}")

    def load_categories(self, data):
        """Load categories from a nested dictionary, handling both old and new formats"""
        self.tree.clear()
        for cat_name, cat_data in data.items():
            top_item = QTreeWidgetItem(self.tree)
            top_item.setText(0, cat_name)
            color = QColor(cat_data['color']) if isinstance(cat_data['color'], str) else cat_data['color']
            top_item.setData(0, Qt.UserRole, color)
            self.update_color_display(top_item)

            for sub_name, sub_data in cat_data['subcategories'].items():
                sub_item = QTreeWidgetItem(top_item)
                sub_item.setText(0, sub_name)
                
                # Handle both old format (string) and new format (object)
                if isinstance(sub_data, str):
                    # Old format: subcategory is just a color string
                    color = QColor(sub_data)
                    sub_item.setData(0, Qt.UserRole, color)
                    self.update_color_display(sub_item)
                else:
                    # New format: subcategory is an object with color and csvMappings
                    color = QColor(sub_data.get('color', '#FFFFFF'))
                    sub_item.setData(0, Qt.UserRole, color)
                    self.update_color_display(sub_item)
                    
                    # Populate CSV mapping columns
                    csv_mappings = sub_data.get('csvMappings', {})
                    for csv_type_id, column_index in self.csv_type_columns.items():
                        if csv_type_id in csv_mappings:
                            # Format the bank categories for display, applying visual indicators for forceAssociation items
                            mappings = csv_mappings[csv_type_id]
                            display_parts = []
                            
                            for mapping in mappings:
                                bank_category = mapping['category']
                                if mapping.get('forceAssociation', False):
                                    # Use asterisk or other visual indicator for force association items
                                    display_parts.append(f"★{bank_category}")
                                else:
                                    display_parts.append(bank_category)
                            
                            display_text = ', '.join(display_parts) if display_parts else ''
                            sub_item.setText(column_index, display_text)

            top_item.setExpanded(True)
        
        # Apply optimal column sizing after loading data
        self.resize_columns_optimally()