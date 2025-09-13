from datetime import datetime, date
import os
import pickle
import shutil
import traceback
import sys
from typing import Optional, Union, List, Dict, Any, cast

from PyQt5.QtWidgets import (QApplication, QDialog, QColorDialog, QMainWindow, QFileDialog, 
                             QLineEdit, QVBoxLayout, QWidget, QTableView, QLabel, QScrollArea, 
                             QHBoxLayout, QPushButton, QSizePolicy, QHeaderView, QListWidget, 
                             QListWidgetItem, QAbstractItemView, QCheckBox, QFrame, QGridLayout)
from PyQt5.QtGui import (QColor, QStandardItemModel, QStandardItem, QDrag, QPixmap,
                        QDragEnterEvent, QDropEvent, QDragMoveEvent, QPainter)
from PyQt5.QtCore import (QDate, QSortFilterProxyModel, QItemSelectionModel,
                         QModelIndex, Qt, QMimeData, pyqtSignal, QTimer)

import sys
from enum import IntEnum, IntFlag
from typing import Union, Optional, List, Dict, Any, cast

from PyQt5.QtCore import (Qt, QSortFilterProxyModel, QModelIndex, QMimeData,
                         QObject, pyqtSignal)
from PyQt5.QtWidgets import (QListWidget, QListWidgetItem, QWidget, QTreeWidget,
                           QTreeWidgetItem, QLabel, QVBoxLayout, QPushButton)
from PyQt5.QtGui import QDrag, QStandardItem

# Define constants
USER_ROLE = 0x0100  # Qt.UserRole
CHECKED = 2  # Qt.Checked
# QItemSelectionModel selection flags
SELECT_CURRENT = 0x0010  # QItemSelectionModel.Select
SELECT_ROWS = 0x0020     # QItemSelectionModel.Rows
UNCHECKED = 0  # Qt.Unchecked
MOVE_ACTION = 2  # Qt.MoveAction
NO_FLAGS = 0  # Qt.NoItemFlags
SELECTABLE = 0x1  # Qt.ItemIsSelectable
DRAG_ENABLED = 0x4  # Qt.ItemIsDragEnabled 
DROP_ENABLED = 0x8  # Qt.ItemIsDropEnabled
VERTICAL = 2  # Qt.Vertical
CASE_INSENSITIVE = 1  # Qt.CaseInsensitive
DESCENDING = 1  # Qt.DescendingOrder
ALIGN_TOP = 0x20  # Qt.AlignTop
ALIGN_LEFT = 0x1  # Qt.AlignLeft

# Aliases for undefined constants
MoveAction = MOVE_ACTION
ItemIsSelectable = SELECTABLE
ITEM_IS_SELECTABLE = SELECTABLE
ITEM_IS_DRAG_ENABLED = DRAG_ENABLED
ITEM_IS_DROP_ENABLED = DROP_ENABLED

# Qt specific enums
Vertical = Qt.Orientation.Vertical
CaseInsensitive = Qt.CaseSensitivity.CaseInsensitive
DescendingOrder = Qt.SortOrder.DescendingOrder

# Type aliases to help type checking
from typing import Union, Optional, List, Dict, Any

# Import constants namespace
from PyQt5.QtCore import Qt, QItemSelectionModel
from PyQt5.QtWidgets import QItemDelegate
ItemSelectionModel = QItemSelectionModel
from pandas import to_datetime
import pandas as pd
import numpy as np

# Define missing Qt constants as module-level constants
ALIGN_RIGHT = 0x0002
ALIGN_VCENTER = 0x0080
CASE_INSENSITIVE = 1
CASE_SENSITIVE = 0
SELECT_CURRENT = 0x0010
SELECT_ROWS = 0x0020

from ui.saveInterface import Ui_SaveDialog  # Import the generated UI class
from ui.my_interface import Ui_Dialog  # Import the generated UI class for the main window
from utils.panda_importer import sayHello, read_sheet_data, BEGINNING_OF_TIME, END_OF_TIME, CSV_TYPE_MAPPING
from utils.categoryManager import CategoryEditor  # Import the category manager dialog
from ui.menuWindow import Ui_menuWindow  # Import the generated UI class for the menu window
from utils.progress_bar_generator import generate_timeline_progress_bar, create_empty_progress_bar  # Import progress bar generator
from utils.reports import ReportGenerator  # Import report functionality

SHEET_NAME = "All Statements"


class DataFrameTableModel(QStandardItemModel):
    """Custom table model for DataFrames that handles proper data types for sorting"""
    
    def __init__(self, df, mode="default", categories=None, parent=None):
        super().__init__(parent)
        self.df = df.copy() if df is not None else pd.DataFrame()
        self.mode = mode
        self.cat_color_map = self._load_category_colors(categories)
        self._setup_model()
    
    def _load_category_colors(self, categories=None):
        """Load category color mapping from in-memory categories or categories.pkl"""
        cat_color_map = {}
        
        # First, try to use provided in-memory categories
        if categories:
            try:
                for cat_data in categories.values():
                    for sub_name, sub_data in cat_data.get('subcategories', {}).items():
                        # Handle both old format (string) and new format (object)
                        if isinstance(sub_data, str):
                            cat_color_map[sub_name] = sub_data
                        else:
                            cat_color_map[sub_name] = sub_data.get('color', '#FFFFFF')
                print(f"Loaded {len(cat_color_map)} category colors from in-memory categories")
                return cat_color_map
            except Exception as e:
                print(f"Error loading category colors from in-memory categories: {e}")
        
        # Fallback: try to load from categories.pkl file
        pickle_path = os.path.join(os.path.dirname(__file__), "categories.pkl")
        if os.path.exists(pickle_path):
            try:
                with open(pickle_path, "rb") as f:
                    data = pickle.load(f)
                for cat_data in data.values():
                    for sub_name, sub_data in cat_data['subcategories'].items():
                        # Handle both old format (string) and new format (object)
                        if isinstance(sub_data, str):
                            cat_color_map[sub_name] = sub_data
                        else:
                            cat_color_map[sub_name] = sub_data.get('color', '#FFFFFF')
                print(f"Loaded {len(cat_color_map)} category colors from categories.pkl file")
            except Exception as e:
                print(f"Error loading category colors from file: {e}")
        else:
            print("No categories.pkl file found and no in-memory categories provided")
        
        return cat_color_map
    
    def _setup_model(self):
        """Setup the model with DataFrame data"""
        if self.df.empty:
            return
        
        # Apply mode filtering
        filtered_df = self.df.copy()
        if self.mode == "positive_only":
            filtered_df = filtered_df[filtered_df["Amount"] > 0]
        elif self.mode == "negative_only":
            filtered_df = filtered_df[filtered_df["Amount"] < 0]
        
        self.filtered_df = filtered_df
        
        # Set headers
        self.setHorizontalHeaderLabels(filtered_df.columns.tolist())
        
        # Populate data
        for row_idx, (_, row) in enumerate(filtered_df.iterrows()):
            items = []
            for col_idx, (col, val) in enumerate(zip(filtered_df.columns, row)):
                item = self._create_item(col, val, row)
                items.append(item)
            self.appendRow(items)
    
    def _create_item(self, col_name, value, row_data):
        """Create a QStandardItem with proper data type and formatting"""
        item = QStandardItem()
        
        # Handle different data types for proper sorting
        if pd.isnull(value):
            display_val = ""
            sort_val = None
        elif col_name == "Date" and pd.api.types.is_datetime64_any_dtype(self.df[col_name].dtype):
            # Date column - store datetime for sorting, display formatted string
            try:
                if hasattr(value, 'strftime'):
                    display_val = value.strftime("%d/%m/%Y")
                    sort_val = value
                else:
                    dt_val = pd.to_datetime(value)
                    display_val = dt_val.strftime("%d/%m/%Y")
                    sort_val = dt_val
                # Store the datetime object for proper sorting
                item.setData(sort_val, USER_ROLE)
            except:
                display_val = str(value)
                sort_val = str(value)
        elif col_name == "Amount":
            # Amount column - store numeric value for sorting
            try:
                numeric_val = float(value)
                display_val = str(value)
                sort_val = numeric_val
                # Store the numeric value for proper sorting
                item.setData(sort_val, USER_ROLE)
            except (ValueError, TypeError):
                display_val = str(value)
                sort_val = str(value)
        else:
            # Other columns - treat as strings
            display_val = str(value)
            sort_val = str(value)
        
        item.setText(display_val)
        
        # Apply formatting
        self._apply_formatting(item, col_name, value, row_data)
        
        # Make Notes column editable, all others read-only
        if col_name == "Notes":
            item.setEditable(True)
        else:
            item.setEditable(False)
        return item
    
    def _apply_formatting(self, item, col_name, value, row_data):
        """Apply visual formatting to the item"""
        # Check if row should be bold (has category assigned)
        bold_row = "My Cat" in self.df.columns and pd.notnull(row_data.get("My Cat"))
        
        # Special formatting for Notes column to indicate it's editable
        if col_name == "Notes":
            # Light blue background to indicate editable field
            if pd.isnull(value) or str(value).strip() == "":
                # Empty notes - use very light blue background
                item.setBackground(QColor("#f0f8ff"))  # AliceBlue
                item.setToolTip("Click to add notes (editable)")
            else:
                # Has notes - use slightly darker blue background
                item.setBackground(QColor("#e6f3ff"))  # Light blue
                item.setToolTip("Click to edit notes")
            item.setForeground(QColor("black"))
        
        # Color "My Cat" cells based on category colors
        elif col_name == "My Cat" and pd.notnull(value) and str(value).strip():
            category_name = str(value).strip()
            if category_name in self.cat_color_map:
                category_color = self.cat_color_map[category_name]
                item.setBackground(QColor(category_color))
                # Set contrasting text color
                bg_color = QColor(category_color)
                luminance = (0.299 * bg_color.red() + 0.587 * bg_color.green() + 0.114 * bg_color.blue()) / 255
                if luminance > 0.5:
                    item.setForeground(QColor("black"))
                else:
                    item.setForeground(QColor("white"))
        
        # Amount highlighting based on mode
        elif self.mode == "highlight_negative" and col_name == "Amount" and pd.notnull(value):
            try:
                amount_val = float(value)
                if amount_val > 0:
                    item.setBackground(QColor("lightgreen"))
                    item.setForeground(QColor("black"))
            except (ValueError, TypeError):
                pass
        elif self.mode == "highlight_positive" and col_name == "Amount" and pd.notnull(value):
            try:
                amount_val = float(value)
                if amount_val > 0:
                    item.setBackground(QColor("lightgreen"))
                    item.setForeground(QColor("black"))
            except (ValueError, TypeError):
                pass
        
        # Bold formatting for categorized rows
        if bold_row:
            font = item.font()
            font.setBold(True)
            item.setFont(font)
    
    def lessThan(self, left: QModelIndex, right: QModelIndex) -> bool:
        """Custom sorting logic that uses stored data types"""
        left_item = self.itemFromIndex(left)
        right_item = self.itemFromIndex(right)
        
        if not left_item or not right_item:
            return left.data() < right.data() if left.data() and right.data() else False
        
        # Get stored sort values (UserRole data)
        left_data = left_item.data(USER_ROLE)
        right_data = right_item.data(USER_ROLE)
        
        # If we have custom sort data, use it
        if left_data is not None and right_data is not None:
            try:
                if isinstance(left_data, pd.Timestamp) and isinstance(right_data, pd.Timestamp):
                    return left_data < right_data
                elif isinstance(left_data, (int, float)) and isinstance(right_data, (int, float)):
                    return left_data < right_data
            except:
                pass
        
        # Fallback to string comparison
        return left_item.text() < right_item.text()

    def setData(self, index, value, role=Qt.EditRole):
        """Handle data changes when user edits cells"""
        if role == Qt.EditRole:
            # Get the column name
            col_name = self.df.columns[index.column()]
            
            # Only allow editing of Notes column
            if col_name == "Notes":
                # Get the row index in the DataFrame
                row_idx = index.row()
                
                # Update the DataFrame
                if hasattr(self, 'main_window') and self.main_window:
                    # Update all related DataFrames in main window
                    self._update_notes_in_dataframes(row_idx, str(value))
                else:
                    # Fallback: update just this DataFrame
                    self.df.iloc[row_idx, index.column()] = str(value)
                
                # Update the model item
                result = super().setData(index, value, role)
                
                # Update the item's tooltip and formatting after editing
                item = self.itemFromIndex(index)
                if item:
                    if pd.isnull(value) or str(value).strip() == "":
                        item.setBackground(QColor("#f0f8ff"))  # AliceBlue for empty
                        item.setToolTip("Click to add notes (editable)")
                    else:
                        item.setBackground(QColor("#e6f3ff"))  # Light blue for content
                        item.setToolTip("Click to edit notes")
                
                print(f"✅ Notes updated for row {row_idx}: '{value}'")
                return result
        
        return super().setData(index, value, role)
    
    def _update_notes_in_dataframes(self, row_idx, new_notes_value):
        """Update Notes field in all related DataFrames using ID to match rows"""
        try:
            # Get the ID of the row being edited
            if "ID" in self.df.columns:
                row_id = self.df.iloc[row_idx]["ID"]
                
                # Update in main window's DataFrames
                if hasattr(self, 'main_window') and self.main_window:
                    # Update full_df
                    if (hasattr(self.main_window, 'full_df') and 
                        self.main_window.full_df is not None and 
                        "ID" in self.main_window.full_df.columns and
                        "Notes" in self.main_window.full_df.columns):
                        
                        mask = self.main_window.full_df["ID"] == row_id
                        if mask.any():
                            self.main_window.full_df.loc[mask, "Notes"] = new_notes_value
                            print(f"✅ Updated Notes in full_df for ID {row_id}")
                    
                    # Update filtered_df
                    if (hasattr(self.main_window, 'filtered_df') and 
                        self.main_window.filtered_df is not None and 
                        "ID" in self.main_window.filtered_df.columns and
                        "Notes" in self.main_window.filtered_df.columns):
                        
                        mask = self.main_window.filtered_df["ID"] == row_id
                        if mask.any():
                            self.main_window.filtered_df.loc[mask, "Notes"] = new_notes_value
                            print(f"✅ Updated Notes in filtered_df for ID {row_id}")
                    
                    # Update selected_df if it exists
                    if (hasattr(self.main_window, 'selected_df') and 
                        self.main_window.selected_df is not None and 
                        "ID" in self.main_window.selected_df.columns and
                        "Notes" in self.main_window.selected_df.columns):
                        
                        mask = self.main_window.selected_df["ID"] == row_id
                        if mask.any():
                            self.main_window.selected_df.loc[mask, "Notes"] = new_notes_value
                            print(f"✅ Updated Notes in selected_df for ID {row_id}")
                
                # Also update this model's DataFrame
                self.df.iloc[row_idx, self.df.columns.get_loc("Notes")] = new_notes_value
                
        except Exception as e:
            print(f"❌ Error updating Notes in DataFrames: {e}")
            # Fallback: just update the current DataFrame
            if "Notes" in self.df.columns:
                self.df.iloc[row_idx, self.df.columns.get_loc("Notes")] = new_notes_value


class DataFrameSortFilterProxyModel(QSortFilterProxyModel):
    """Custom proxy model for proper sorting of DataFrame data"""
    
    def lessThan(self, left: QModelIndex, right: QModelIndex) -> bool:
        """Custom sorting logic that handles different data types properly"""
        # Get the source model
        source_model = self.sourceModel()
        if not isinstance(source_model, DataFrameTableModel):
            return super().lessThan(left, right)
        
        # Get the items from source model
        left_item = source_model.itemFromIndex(left)
        right_item = source_model.itemFromIndex(right)
        
        if not left_item or not right_item:
            return super().lessThan(left, right)
        
        # Get stored sort values (UserRole data)
        left_data = left_item.data(USER_ROLE)
        right_data = right_item.data(USER_ROLE)
        
        # Handle None values (put them at the end)
        if left_data is None and right_data is None:
            return left_item.text() < right_item.text()
        elif left_data is None:
            return False  # None goes to the end
        elif right_data is None:
            return True   # None goes to the end
        
        # Handle datetime sorting
        if isinstance(left_data, (pd.Timestamp, datetime)) and isinstance(right_data, (pd.Timestamp, datetime)):
            try:
                return left_data < right_data
            except:
                return str(left_data) < str(right_data)
        
        # Handle numeric sorting
        if isinstance(left_data, (int, float)) and isinstance(right_data, (int, float)):
            return left_data < right_data
        
        # Fallback to string comparison
        return str(left_data) < str(right_data)


class CategoryItemWidget(QWidget):
    """Custom widget for category items with checkbox and label"""
    checkboxChanged = pyqtSignal(str, bool)  # Signal emitted when checkbox state changes
    
    def __init__(self, text, is_checked=False, parent=None):
        super().__init__(parent)
        self.category_text = text
        
        # Create layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)  # Small margins
        layout.setSpacing(4)  # Small spacing between checkbox and label
        
        # Create checkbox
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(is_checked)
        self.checkbox.setToolTip("Force Association: Check to enforce this category mapping")
        
        # Create label
        self.label = QLabel(text)
        self.label.setWordWrap(False)
        
        # Add widgets to layout
        layout.addWidget(self.checkbox)
        layout.addWidget(self.label)
        layout.addStretch()  # Push everything to the left
        
        # Connect checkbox signal
        self.checkbox.stateChanged.connect(self.on_checkbox_changed)
        
        # Set size policy
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.setMaximumHeight(24)  # Keep it compact
    
    def on_checkbox_changed(self, state):
        """Handle checkbox state change"""
        is_checked = state == CHECKED
        self.checkboxChanged.emit(self.category_text, is_checked)  # type: ignore
    
    def is_checked(self):
        """Get the checkbox state"""
        return self.checkbox.isChecked()
    
    def set_checked(self, checked):
        """Set the checkbox state"""
        self.checkbox.setChecked(checked)
    
    def get_text(self):
        """Get the category text"""
        return self.category_text


class DragDropListWidget(QListWidget):
    def __init__(self, parent=None, allow_drag=True, allow_drop=True, list_type="generic"):
        super().__init__(parent)
        self.allow_drag = allow_drag
        self.allow_drop = allow_drop
        self.list_type = list_type  # "source" for nativeCategoriesList, "target" for myCategoriesList
        self.draggable_items = set()  # Track items that can be dragged
        
        if allow_drag and allow_drop:
            self.setDragDropMode(QAbstractItemView.DragDrop)
        elif allow_drag:
            self.setDragDropMode(QAbstractItemView.DragOnly)
        elif allow_drop:
            self.setDragDropMode(QAbstractItemView.DropOnly)
        else:
            self.setDragDropMode(QAbstractItemView.NoDragDrop)
            
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setAcceptDrops(allow_drop)
        
        # Enable internal drag and drop for reordering
        if allow_drag and allow_drop:
            self.setDragDropOverwriteMode(False)
    
    def add_draggable_item(self, text):
        """Add an item that can be dragged"""
        item = QListWidgetItem(text)
        self.addItem(item)
        self.draggable_items.add(text)
        return item
    
    def add_draggable_item_with_checkbox(self, text, is_checked=False):
        """Add a draggable item with checkbox widget"""
        item = QListWidgetItem()
        
        # Create the custom widget
        widget = CategoryItemWidget(text, is_checked)
        widget.checkboxChanged.connect(self.on_checkbox_changed)
        
        # Set appropriate size hint based on the widget
        item.setSizeHint(widget.sizeHint())
        
        # Add item to list and set the widget
        self.addItem(item)
        self.setItemWidget(item, widget)
        
        # Track as draggable
        self.draggable_items.add(text)
        
        return item, widget
    
    def on_checkbox_changed(self, category_text, is_checked):
        """Handle checkbox state changes"""
        print(f"Checkbox for '{category_text}' changed to: {is_checked}")
        # This will be used later to update the data structure
    
    def get_checkbox_states(self):
        """Get all checkbox states for draggable items with checkboxes"""
        checkbox_states = {}
        
        for i in range(self.count()):
            item = self.item(i)
            widget = self.itemWidget(item)
            
            if isinstance(widget, CategoryItemWidget):
                text = widget.get_text()
                if text in self.draggable_items:  # Only include draggable items
                    checkbox_states[text] = widget.is_checked()
        
        return checkbox_states
    
    def add_fixed_item(self, text):
        """Add an item that cannot be dragged"""
        item = QListWidgetItem(text)
        self.addItem(item)
        return item
    
    def add_spacer(self):
        """Add a spacer (empty item) for visual separation"""
        spacer = QListWidgetItem("")  # Empty item as spacer
        # Make spacer non-selectable by removing selectable flag
        current_flags = spacer.flags()
        spacer.setFlags(current_flags & ~SELECTABLE)  # type: ignore
        spacer.setBackground(QColor(240, 240, 240))  # Light gray background
        self.addItem(spacer)
        return spacer

    def add_category_header(self, text):
        """Add a category header that is display-only (non-draggable, non-selectable)"""
        from PyQt5.QtGui import QFont
        
        item = QListWidgetItem(text)
        
        # Make it non-selectable and non-draggable
        item.setFlags(item.flags() & ~ITEM_IS_SELECTABLE & ~ITEM_IS_DRAG_ENABLED & ~ITEM_IS_DROP_ENABLED)  # type: ignore
        
        # Style as a header - bold font and different background
        font = item.font()
        font.setBold(True)
        font.setPointSize(font.pointSize() + 1)  # Slightly larger
        item.setFont(font)
        
        # Set background color to distinguish from regular items
        item.setBackground(QColor(220, 220, 220))  # Light gray background
        
        self.addItem(item)
        return item
    
    def is_category_header(self, item):
        """Check if an item is a category header"""
        if not item or not item.text():
            return False
        return item.text().strip().startswith("📁")
    
    def is_item_draggable(self, item):
        """Check if an item can be dragged"""
        if not self.allow_drag:
            return False
            
        # Category headers cannot be dragged
        if self.is_category_header(item):
            return False
            
        # Get the text - either from the item directly or from the custom widget
        item_text = ""
        widget = self.itemWidget(item)
        if isinstance(widget, CategoryItemWidget):
            # This is a custom widget with checkbox
            item_text = widget.get_text()
        else:
            # This is a regular item
            item_text = item.text()
            
        # Spacer items (empty text) cannot be dragged
        if not item_text or item_text.strip() == "":
            return False
            
        return item_text in self.draggable_items
        
    def startDrag(self, supportedActions):
        """Start the drag operation"""
        if not self.allow_drag:
            return
            
        item = self.currentItem()
        if not item:
            return
            
        # Get the text - either from the item directly or from the custom widget
        item_text = ""
        widget = self.itemWidget(item)
        if isinstance(widget, CategoryItemWidget):
            # This is a custom widget with checkbox
            item_text = widget.get_text()
        else:
            # This is a regular item
            item_text = item.text()
        
        # Don't allow dragging of spacer items or non-draggable items
        if item_text and item_text.strip() and self.is_item_draggable(item):
            drag = QDrag(self)
            mimeData = QMimeData()
            mimeData.setText(item_text)
            mimeData.setData("application/x-listwidgetitem", item_text.encode())
            # Add a flag to identify the source widget
            mimeData.setData("application/x-source-widget-id", str(id(self)).encode())
            drag.setMimeData(mimeData)
            
            # Store reference to source widget and item for removal later
            self._drag_source_item = item
            self._drag_source_widget = self
            
            # Execute drag with move action
            result = drag.exec_(Qt.DropAction.MoveAction)
            
            # Only remove from source if this was an external move (to another widget)
            # Internal moves are handled by the dropEvent method
            if result == MOVE_ACTION:
                # We'll let the dropEvent handle the removal logic
                pass
    
    def dragEnterEvent(self, e: Optional[QDragEnterEvent]) -> None:
        """Accept drag events from other list widgets"""
        if e is None:
            return
        mime_data = e.mimeData()
        if mime_data and (mime_data.hasText() or mime_data.hasFormat("application/x-listwidgetitem")):
            e.acceptProposedAction()
        else:
            e.ignore()
    
    def dragMoveEvent(self, e: Optional[QDragMoveEvent]) -> None:
        """Handle drag move events"""
        if e is None:
            return
        mime_data = e.mimeData()
        if mime_data and (mime_data.hasText() or mime_data.hasFormat("application/x-listwidgetitem")):
            e.acceptProposedAction()
        else:
            e.ignore()
    
    def dropEvent(self, event: Optional[QDropEvent]) -> None:
        """Handle drop events"""
        if event is None:
            return
            
        mime_data = event.mimeData()
        if not mime_data:
            event.ignore()
            return
            
        if mime_data.hasText() or mime_data.hasFormat("application/x-listwidgetitem"):
            # Get the text from the dropped item
            text = ""
            if mime_data.hasFormat("application/x-listwidgetitem"):
                item_data = mime_data.data("application/x-listwidgetitem")
                if item_data:
                    text = item_data.data().decode()
            else:
                text = mime_data.text()
            
            # Check if this is an internal move (reordering within the same list)
            source_widget_id = None
            if mime_data.hasFormat("application/x-source-widget-id"):
                id_data = mime_data.data("application/x-source-widget-id")
                if id_data:
                    source_widget_id = id_data.data().decode()
            
            is_internal_move = (source_widget_id == str(id(self)))
            
            if is_internal_move:
                # For internal moves (reordering), use custom logic to respect spacers
                # but only if the item being moved is draggable
                current_item = self.currentItem()
                if current_item and self.is_item_draggable(current_item) and current_item.text() != "":
                    # Remove the item from its current position
                    current_row = self.row(current_item)
                    self.takeItem(current_row)
                    
                    # Find the new position, respecting spacer structure
                    drop_position = None
                    if event:
                        drop_position = self.indexAt(event.pos())
                    if drop_position and drop_position.isValid():
                        new_row = drop_position.row()
                        # Adjust for the removed item if dropping after the original position
                        if new_row > current_row:
                            new_row -= 1
                        
                        # Handle different drop targets for internal moves
                        target_item = self.item(new_row) if new_row < self.count() else None
                        
                        if target_item and self.is_category_header(target_item):
                            # If dropping on a category header, find the end of its subcategories
                            new_row += 1  # Start after the category header
                            while new_row < self.count():
                                next_item = self.item(new_row)
                                if (not next_item or not next_item.text() or 
                                    next_item.text() == "" or self.is_category_header(next_item)):
                                    break
                                new_row += 1
                        elif target_item and target_item.text() == "":
                            # Spacer line - place before it
                            pass  # new_row is already correct
                        elif target_item and not self.is_item_draggable(target_item) and not self.is_category_header(target_item):
                            # Subcategory or other fixed item - place after it
                            new_row += 1
                        elif target_item and not self.is_item_draggable(target_item):
                            # Other fixed item - place after it
                            new_row += 1
                        elif target_item and self.is_item_draggable(target_item):
                            # Draggable item - find the next spacer
                            while new_row < self.count():
                                item = self.item(new_row)
                                if not item or item.text() == "":
                                    break
                                new_row += 1
                    else:
                        # If dropped in empty space, place before the last spacer
                        new_row = self.count()
                        for i in range(self.count() - 1, -1, -1):
                            item = self.item(i)
                            if item and item.text() == "":
                                new_row = i
                                break
                    
                    # Insert the item at the new position
                    self.insertItem(new_row, current_item)
                    event.accept()
                else:
                    event.ignore()
                return
            
            # Handle external drops (from other widgets)
            # Find the drop position
            drop_position = self.indexAt(event.pos())
            if drop_position.isValid():
                row = drop_position.row()
                target_item = self.item(row)
                
                # If dropping on a category header, find the appropriate position within that category
                if target_item and self.is_category_header(target_item):
                    # Find the end of this category's subcategories (next category header or spacer)
                    row += 1  # Start after the category header
                    while row < self.count():
                        next_item = self.item(row)
                        if (not next_item or not next_item.text() or 
                            next_item.text() == "" or self.is_category_header(next_item)):
                            break
                        row += 1
                    # Insert before the spacer or next category
                elif target_item and target_item.text() == "":
                    # This is a spacer, insert before it
                    pass  # row is already correct
                elif target_item and not self.is_item_draggable(target_item) and not self.is_category_header(target_item):
                    # Subcategory or other fixed item - insert after it
                    row += 1
                elif target_item and not self.is_item_draggable(target_item):
                    # Other fixed item - insert after it
                    row += 1
                elif target_item and self.is_item_draggable(target_item):
                    # Find the next spacer to insert before it
                    while row < self.count():
                        item = self.item(row)
                        if not item or item.text() == "":
                            break
                        row += 1
            else:
                # If dropped in empty space, find the last target group
                row = self.count()
                # Find the last spacer and insert before it
                for i in range(self.count() - 1, -1, -1):
                    item = self.item(i)
                    if item and item.text() == "":
                        row = i
                        break
            
            # Create new item with checkbox ONLY if this is the target list (myCategoriesList)
            # We check if the item is being dragged from a list that has draggable items
            source_widget = event.source()
            source_list = cast(QListWidget, source_widget) if source_widget and isinstance(source_widget, QListWidget) else None
            is_from_draggable_source = (source_list and hasattr(source_list, 'draggable_items') and text in getattr(source_list, 'draggable_items', []))
            
            if self.list_type == "target" and is_from_draggable_source:
                # This is myCategoriesList - create item with checkbox
                new_item = QListWidgetItem()
                
                # Create the custom widget with checkbox (default unchecked)
                widget = CategoryItemWidget(text, is_checked=False)
                widget.checkboxChanged.connect(self.on_checkbox_changed)
                
                # Set the size hint based on the widget
                new_item.setSizeHint(widget.sizeHint())
                
                # Insert at the calculated position first
                self.insertItem(row, new_item)
                
                # Set the widget for this item
                self.setItemWidget(new_item, widget)
            else:
                # Regular item without checkbox
                new_item = QListWidgetItem(text)
                # Insert at the calculated position
                self.insertItem(row, new_item)
            
            # Mark the item as draggable since it came from a drag operation
            self.draggable_items.add(text)
            
            # Now remove the item from the source widget (external move)
            source_widget = event.source()
            if source_widget and hasattr(source_widget, '_drag_source_item'):
                if source_widget and isinstance(source_widget, QListWidget):
                    source_list = cast(QListWidget, source_widget)
                    drag_source_item = getattr(source_list, '_drag_source_item', None)
                    if drag_source_item and isinstance(drag_source_item, QListWidgetItem):
                        source_row = source_list.row(drag_source_item)
                        if source_row >= 0:
                            source_list.takeItem(source_row)
            
            # Accept the drop
            event.setDropAction(Qt.DropAction.MoveAction)
            event.accept()
        else:
            event.ignore()


class CategoryHeaderView(QHeaderView):
    def __init__(self, orientation, parent, cat_colors):
        super().__init__(orientation, parent)
        self.cat_colors = cat_colors  # List of QColor objects per row
        
        # Ensure the header shows section labels (row numbers)
        self.setVisible(True)
        self.setDefaultSectionSize(30)

    def paintSection(self, painter, rect, logicalIndex):
        # First, fill the background with category color if available
        if logicalIndex < len(self.cat_colors):
            color = self.cat_colors[logicalIndex]
            if isinstance(painter, QPainter):
                painter.save()
                painter.fillRect(rect, color)
                painter.restore()
        
        # Then paint the default section content (row numbers) on top
        super().paintSection(painter, rect, logicalIndex)
    
    def sectionSizeFromContents(self, logicalIndex):
        # Ensure sections have a minimum width to display row numbers properly
        size = super().sectionSizeFromContents(logicalIndex)
        if self.orientation() == Qt.Orientation.Vertical:
            # For vertical header, ensure minimum width for row numbers
            size.setWidth(max(size.width(), 40))
        return size

class PandasTableView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Create widgets
        self.mainTable = QTableView()
        
        # Set up layout
        layout = QVBoxLayout()
        layout.addWidget(self.mainTable)
        self.setLayout(layout)
        
        # Initialize models
        self.source_model = QStandardItemModel()
        self.proxy_model = QSortFilterProxyModel()
        self.proxy_model.setSourceModel(self.source_model)
        self.mainTable.setModel(self.proxy_model)
        
        # Connect signals for filtering
        # If you want to use keywordInput from your UI, connect its signal:
        # self.keywordInput.textChanged.connect(self.apply_keyword_filter)
        # For date edits:
        # self.dateEditFrom.dateChanged.connect(self.apply_date_filter)
        # self.dateEditTo.dateChanged.connect(self.apply_date_filter)

        self.ui_dialog.dateEditFrom_2.dateChanged.connect(self.on_filter_changed)
        self.ui_dialog.dateEditTo_2.dateChanged.connect(self.on_filter_changed)
        self.ui_dialog.keywordInput_2.textChanged.connect(self.on_filter_changed)

        # Setup bank accounts combo box for filtering
        self.setup_bank_accounts_combo()

    def load_dataframe(self, df):
        """Load a pandas DataFrame into the view with sorting/filtering support"""
        self.df = df

        # Clear existing data
        self.source_model.clear()

        # Set headers
        self.source_model.setHorizontalHeaderLabels(df.columns.tolist())

        # Populate model
        for _, row in df.iterrows():
            items = [QStandardItem(str(val)) for val in row]
            for item in items:
                item.setEditable(False)  # Make items non-editable
            self.source_model.appendRow(items)

        # Enable sorting
        self.mainTable.setSortingEnabled(True)

        # Set filter properties
        self.proxy_model.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.proxy_model.setFilterKeyColumn(-1)  # Filter all columns

    def apply_filter(self, text):
        """Filter all columns by text input"""
        self.proxy_model.setFilterFixedString(text)

    def apply_keyword_filter(self, text):
        """Filter only the Description column by keyword"""
        # Assuming 'Description' is a column in your DataFrame
        if "Description" in self.df.columns:
            col_idx = self.df.columns.get_loc("Description")
            self.proxy_model.setFilterKeyColumn(col_idx)
            self.proxy_model.setFilterFixedString(text)
        else:
            self.proxy_model.setFilterKeyColumn(-1)
            self.proxy_model.setFilterFixedString(text)

    def apply_date_filter(self):
        """Filter rows by date range using QDateEdit widgets"""
        from_date = self.dateEditFrom.date().toPyDate()
        to_date = self.dateEditTo.date().toPyDate()
        # Filter DataFrame and reload
        mask = (self.df["Date"] >= from_date) & (self.df["Date"] <= to_date)
        filtered_df = self.df[mask]
        self.load_dataframe(filtered_df)

def show_dataframe_in_table(df, table_view, mode="default", enable_sorting=False, categories=None, main_window=None):
    """
    Display a DataFrame in a QTableView with proper data type sorting.
    """
    print(f"DEBUG: show_dataframe_in_table called with {len(df)} rows, mode='{mode}'")
    
    if df is None or df.empty:
        print("DEBUG: DataFrame is None or empty, clearing table")
        # Clear the table if no data
        table_view.setModel(QStandardItemModel())
        return
    
    # Prepare DataFrame for display (convert bank_type_id to description)
    if main_window:
        display_df = main_window.prepare_dataframe_for_display(df)
    else:
        display_df = df
    
    # Create the custom model with categories for color mapping
    model = DataFrameTableModel(display_df, mode, categories)
    
    # Store reference to main window in model for Notes editing
    if main_window:
        model.main_window = main_window
    
    # Debug: Check selection model before setting new model
    old_selection_model = table_view.selectionModel()
    
    if enable_sorting:
        # Use proxy model for proper sorting
        proxy_model = DataFrameSortFilterProxyModel()
        proxy_model.setSourceModel(model)
        table_view.setModel(proxy_model)
        table_view.setSortingEnabled(True)
        
        # Set initial sort order by Date column (most recent first) if available
        if "Date" in display_df.columns:
            date_col_idx = display_df.columns.get_loc("Date")
            table_view.sortByColumn(date_col_idx, Qt.SortOrder.DescendingOrder)
        print("Column sorting enabled for table with proper data type handling")
    else:
        # Use model directly without sorting
        table_view.setModel(model)
        table_view.setSortingEnabled(False)
    
    # Debug: Check selection model after setting new model
    new_selection_model = table_view.selectionModel()

    # --- Ensure vertical header (row counter) is always visible ---
    table_view.verticalHeader().setVisible(True)
    table_view.verticalHeader().setDefaultSectionSize(30)  # Set a reasonable row height
    
    # --- Configure editing behavior for Notes column ---
    table_view.setEditTriggers(QTableView.DoubleClicked | QTableView.SelectedClicked | QTableView.EditKeyPressed)
    table_view.setSelectionBehavior(QTableView.SelectItems)  # Allow individual cell selection for better editing UX
    
    # --- Hide the "ID" column if it exists ---
    if "ID" in df.columns:
        col_idx = df.columns.get_loc("ID")
        table_view.hideColumn(col_idx)

    # --- Set index column background color based on "My Cat" and categoryManager mapping ---
    # Build color list for each row based on "My Cat" (using same cat_color_map)
    if "My Cat" in df.columns:
        cat_color_map = model.cat_color_map
        
        # Get the actual displayed dataframe (after filtering)
        displayed_df = model.filtered_df
        
        cat_colors = []
        for cat_val in displayed_df["My Cat"]:
            if pd.notnull(cat_val) and str(cat_val).strip() and str(cat_val).strip() in cat_color_map:
                color = QColor(cat_color_map[str(cat_val).strip()])
            else:
                color = QColor("white")
            cat_colors.append(color)
        # Set custom header with row numbers preserved
        header = CategoryHeaderView(Qt.Orientation.Vertical, table_view, cat_colors)
        header.setVisible(True)  # Ensure it remains visible
        table_view.setVerticalHeader(header)
    else:
        # If no "My Cat" column, ensure standard vertical header is visible
        table_view.verticalHeader().setVisible(True)

    # --- If you want per-row coloring for the index column, use a delegate ---
    # Example delegate for vertical header coloring:
    from PyQt5.QtWidgets import QStyledItemDelegate

    class IndexColorDelegate(QStyledItemDelegate):
        def __init__(self, colors, parent=None):
            super().__init__(parent)
            self.colors = colors

        def paint(self, painter, option, index):
            row = index.row()
            color = self.colors[row] if row < len(self.colors) else QColor("white")
            option.backgroundBrush = color
            super().paint(painter, option, index)

    if "My Cat" in df.columns:
        colors = [QColor(val) if val and isinstance(val, str) else QColor("white") for val in df["My Cat"]]
        delegate = IndexColorDelegate(colors, table_view)
        table_view.setItemDelegateForColumn(0, delegate)  # This colors the first column (not the index)
        # For vertical header, PyQt does not support delegates directly.
        # You can subclass QHeaderView for advanced behavior if needed.



class MainWindow(QMainWindow, Ui_menuWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        # Load your existing dialog
        self.dialog = QDialog()
        self.ui_dialog = Ui_Dialog()
        self.ui_dialog.setupUi(self.dialog)
        self.setCentralWidget(self.dialog)
        
        # Adjust main window size to fit the dialog content
        # Get the size from the dialog UI and add some padding for window decorations
        dialog_size = self.dialog.sizeHint()
        if dialog_size.isValid():
            # Add padding for window decorations, menu bar, etc.
            padding_width = 50
            padding_height = 100  # More height for menu bar and window decorations
            self.resize(dialog_size.width() + padding_width, dialog_size.height() + padding_height)
        else:
            # Fallback to the size defined in the UI file (from Ui_Dialog)
            self.resize(1200, 900)  # Slightly larger than the 1188x849 from the UI file
        
        # Ensure the dialog can expand properly within the main window
        from PyQt5.QtWidgets import QSizePolicy
        self.dialog.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Also adjust the tabWidget size policy to ensure it fits properly
        if hasattr(self.ui_dialog, 'tabWidget'):
            self.ui_dialog.tabWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.ui_dialog.tabWidget.setUsesScrollButtons(False)  # Disable scroll buttons if tabs are too wide

        # Replace default QListWidget with custom DragDropListWidget
        self.setup_drag_drop_lists()

        # DataFrames for data management
        self.full_df = None         # The complete, unfiltered DataFrame
        self.filtered_df = None     # The DataFrame after filters are applied
        self.selected_df = None     # Sub-selection from filtered_df (for future use)
        self.youngest_date = None
        self.oldest_date = None
        self.categories = {}        # category structure - starts empty, loaded from .bin files
        self.accounts = []          # List of tuples: (bank_type_id, nickname) for existing accounts
        self.pending_account_info = None  # Temporary storage for account info during CSV preparation
        self.current_uncategorized_index = 0  # Track current position in uncategorized items
        self.current_suggested_category = None  # Track currently suggested category for clearing
        self._categories_cache = None  # Cache for categories.pkl to avoid repeated file loading
        self._categories_cache_mtime = None  # Track file modification time for cache invalidation
        self.change_category_mode = False  # Track if we're in change category mode
        self.selected_rows_for_change = None  # Store selected rows when in change category mode
        self.selected_row_ids_for_change = None  # Store selected row IDs to restore selection
        self.original_filtered_df = None  # Store original filtered_df to restore when exiting change mode
        self._categorization_complete_shown = False  # Flag to show categorization complete message only once
        
        # Original data tracking for unsaved changes detection
        self.original_full_df = None      # Original DataFrame when file was opened/saved
        self.original_categories = {}     # Original categories when file was opened/saved
        self.original_accounts = []       # Original accounts when file was opened/saved
        
        # Populate myCategoriesList_2 with actual subcategories from category manager
        # NOTE: This will be empty at startup - categories loaded only when opening .bin files
        # Use association method with empty associations to get proper spacing
        existing_associations = {}  # Empty associations at startup
        self.populate_my_categories_list_with_associations(None, existing_associations)

        # Connect filter signals
        self.ui_dialog.dateEditFrom_2.dateChanged.connect(self.on_filter_changed)
        self.ui_dialog.dateEditTo_2.dateChanged.connect(self.on_filter_changed)
        self.ui_dialog.keywordInput_2.textChanged.connect(self.on_filter_changed)
        
        # Set date format for date edit widgets to dd/MM/yyyy
        self.ui_dialog.dateEditFrom_2.setDisplayFormat("dd/MM/yyyy")
        self.ui_dialog.dateEditTo_2.setDisplayFormat("dd/MM/yyyy")
        
        # Connect descriptionInput_2 if it exists
        if hasattr(self.ui_dialog, 'descriptionInput_2'):
            self.ui_dialog.descriptionInput_2.textChanged.connect(self.on_filter_changed)

        # Setup placeholder text for input fields
        self.setup_placeholder_text()

        # Configure table views to always show row counter (vertical header)
        self.setup_table_headers()

        # Connect menu actions
        self.actionSave.triggered.connect(self.save_action)
        self.actionOpen.triggered.connect(self.open_action)
        self.actionCategories_Manager.triggered.connect(self.open_category_manager)
        self.actionExport_Categories.triggered.connect(self.export_categories_action)
        self.actionImport_Categories.triggered.connect(self.import_categories_action)
        
        # Connect CSV import button
        self.ui_dialog.select_csv_button_2.clicked.connect(self.select_csv_file)
        self.ui_dialog.import_csv_button_2.clicked.connect(self.prepare_csv_for_category_association)  # type: ignore
        
        # Connect date calendar buttons
        if hasattr(self.ui_dialog, 'dateFromButton_2'):
            self.ui_dialog.dateFromButton_2.clicked.connect(self.show_from_date_calendar)
        if hasattr(self.ui_dialog, 'dateToButton_2'):
            self.ui_dialog.dateToButton_2.clicked.connect(self.show_to_date_calendar)
        
        # Initialize CSV import functionality
        self.selected_csv_path = None
        self.setup_csv_import()
        
        # Add associate categories button to page_3 - REMOVED: Create button in Qt Designer instead
        # self.setup_associate_button()  # Commented out - use Qt Designer button
        
        # Initialize stackedWidget_2 navigation state
        self.max_unlocked_page = 0  # Track the highest page user has reached
        self.ui_dialog.stackedWidget_2.setCurrentIndex(0)  # Start on page_0
        
        # Setup navigation buttons for stackedWidget (if they exist in your UI)
        self.setup_stacked_widget_navigation()
        
        self.categorise_layout = None
        self.setup_categorise_tab()
        self.refresh_categorise_tab()
        
        # Setup reports tab
        self.setup_reports_tab()
        
        # Connect the Associate Categories button from Qt Designer
        # This will try to connect the button if it exists, or show helpful instructions if not
        self.connect_associate_button()
        
        # Connect the row navigation buttons for counter party navigation
        self.setup_row_navigation_buttons()
        
        # Connect the change category button for selected rows functionality
        self.connect_change_category_button()
        
        # Connect the checkBoxAllCounterParty for table selection control
        self.connect_counter_party_checkbox()
        
        # Setup tab change listener to refresh mainTable when tab_4 is accessed
        self.setup_tab_change_listener()

    # ============================================================================
    # TAB NAVIGATION SYSTEM - Robust tab handling using names instead of indices
    # ============================================================================
    # Tab Structure (index -> name mapping):
    # 0: import_tab      - CSV import and account management 
    # 1: filter_tab      - Data filtering and counterPartyTable
    # 2: categorise_tab  - Category assignment and mainTable
    # 3: report_tab      - Reports and analytics
    # 
    # Use these methods instead of hardcoded indices for robust navigation:
    # - switch_to_tab('tab_name') - Switch to tab by name
    # - get_current_tab_name() - Get current tab name  
    # - is_tab_active('tab_name') - Check if specific tab is active
    # - ensure_tab_functionality('tab_name', 'action') - Validate correct tab
    # ============================================================================


    # Tab helper methods for robust tab navigation by name
    def get_tab_index_by_name(self, tab_name):
        """Get tab index by tab object name (more robust than hardcoded indices)"""
        tab_mapping = {
            'import_tab': 0,
            'filter_tab': 1, 
            'categorise_tab': 2,
            'report_tab': 3
        }
        return tab_mapping.get(tab_name, -1)
    
    def get_tab_name_by_index(self, index):
        """Get tab name by index"""
        index_mapping = {
            0: 'import_tab',
            1: 'filter_tab',
            2: 'categorise_tab', 
            3: 'report_tab'
        }
        return index_mapping.get(index, f'unknown_tab_{index}')
    
    def switch_to_tab(self, tab_name):
        """Switch to tab by name instead of hardcoded index"""
        try:
            if hasattr(self.ui_dialog, 'tabWidget'):
                tab_index = self.get_tab_index_by_name(tab_name)
                if tab_index >= 0:
                    self.ui_dialog.tabWidget.setCurrentIndex(tab_index)
                    print(f"Switched to {tab_name} (index {tab_index})")
                    return True
                else:
                    print(f"Unknown tab name: {tab_name}")
                    return False
            else:
                print("No tabWidget found")
                return False
        except Exception as e:
            print(f"Error switching to tab {tab_name}: {e}")
            return False
    
    def get_current_tab_name(self):
        """Get the name of the currently active tab"""
        try:
            if hasattr(self.ui_dialog, 'tabWidget'):
                current_index = self.ui_dialog.tabWidget.currentIndex()
                return self.get_tab_name_by_index(current_index)
            else:
                return 'no_tabWidget_found'
        except Exception as e:
            print(f"Error getting current tab name: {e}")
            return 'error_getting_tab'
    
    def is_tab_active(self, tab_name):
        """Check if a specific tab is currently active"""
        return self.get_current_tab_name() == tab_name
    
    def ensure_tab_functionality(self, required_tab, action_description):
        """
        Ensure we're on the correct tab for a specific functionality.
        Returns True if on correct tab, False otherwise.
        """
        current_tab = self.get_current_tab_name()
        if current_tab != required_tab:
            print(f"Warning: {action_description} requires {required_tab} but currently on {current_tab}")
            return False
        return True
    
    def demo_tab_navigation(self):
        """
        Demo method showing how to use the new tab navigation system.
        Call this method from console to test tab switching functionality.
        """
        print("=== Tab Navigation Demo ===")
        print(f"Current tab: {self.get_current_tab_name()}")
        
        # Demonstrate tab switching
        for tab_name in ['import_tab', 'filter_tab', 'categorise_tab', 'report_tab']:
            print(f"Switching to {tab_name}...")
            success = self.switch_to_tab(tab_name)
            if success:
                print(f"✅ Successfully switched to {tab_name}")
                print(f"Current tab: {self.get_current_tab_name()}")
            else:
                print(f"❌ Failed to switch to {tab_name}")
        
        # Demonstrate tab validation
        print("\n=== Tab Functionality Validation ===")
        print(f"Is filter_tab active? {self.is_tab_active('filter_tab')}")
        print(f"Ensuring report functionality on current tab...")
        result = self.ensure_tab_functionality('report_tab', 'Generate report')
        print(f"Tab validation result: {result}")
        
        print("=== Demo Complete ===")

    def setup_table_headers(self):
        """Configure table views to always show row counters (vertical headers)"""
        try:
            # Configure mainTable_2
            if hasattr(self.ui_dialog, 'mainTable_2'):
                self.ui_dialog.mainTable_2.verticalHeader().setVisible(True)  # type: ignore
                self.ui_dialog.mainTable_2.verticalHeader().setDefaultSectionSize(25)  # type: ignore
                self.ui_dialog.mainTable_2.verticalHeader().setMinimumSectionSize(20)  # type: ignore
                print("mainTable_2 vertical header configured")
            
            # Configure counterPartyTable_2
            if hasattr(self.ui_dialog, 'counterPartyTable_2'):
                self.ui_dialog.counterPartyTable_2.verticalHeader().setVisible(True)  # type: ignore
                self.ui_dialog.counterPartyTable_2.verticalHeader().setDefaultSectionSize(25)  # type: ignore
                self.ui_dialog.counterPartyTable_2.verticalHeader().setMinimumSectionSize(20)  # type: ignore
                print("counterPartyTable_2 vertical header configured")
                
                # Connect selection change signal for category suggestions
                # Check if selection model exists first
                selection_model = self.ui_dialog.counterPartyTable_2.selectionModel()
                if selection_model is not None:
                    selection_model.selectionChanged.connect(self.on_counter_party_selection_changed)
                    print("counterPartyTable_2 selection signal connected")
                else:
                    print("Selection model is None - will connect later when table gets data")
                    # We'll connect the signal later when the table gets its model
                
        except Exception as e:
            print(f"Error setting up table headers: {e}")
            traceback.print_exc()

    def setup_placeholder_text(self):
        """Setup placeholder text for QPlainTextEdit widgets"""
        try:
            # Setup placeholder text for keywordInput
            if hasattr(self.ui_dialog, 'keywordInput_2'):
                self.setup_plain_text_placeholder(
                    self.ui_dialog.keywordInput_2, 
                    "Counter Party",
                    self.on_filter_changed
                )
                print("keywordInput placeholder text configured")
            
            # Setup placeholder text for descriptionInput
            if hasattr(self.ui_dialog, 'descriptionInput_2'):
                self.setup_plain_text_placeholder(
                    self.ui_dialog.descriptionInput_2, 
                    "Description",
                    self.on_filter_changed  # Add callback for filtering
                )
                print("descriptionInput placeholder text configured")
                
        except Exception as e:
            print(f"Error setting up placeholder text: {e}")
            traceback.print_exc()

    def setup_plain_text_placeholder(self, text_edit, placeholder_text, text_changed_callback=None):
        """Setup placeholder text functionality for a QPlainTextEdit widget"""
        try:
            from PyQt5.QtGui import QColor, QPalette
            
            # Store the placeholder text and state
            text_edit._placeholder_text = placeholder_text
            text_edit._is_placeholder_active = True
            text_edit._text_changed_callback = text_changed_callback
            
            # Set initial placeholder text and style
            text_edit.setPlainText(placeholder_text)
            self.set_placeholder_style(text_edit, True)
            
            # Disconnect existing textChanged signal temporarily to avoid triggering filter
            if text_changed_callback:
                try:
                    text_edit.textChanged.disconnect(text_changed_callback)
                except:
                    pass  # Signal wasn't connected yet
            
            # Connect focus and text change events
            text_edit.focusInEvent = lambda event: self.on_placeholder_focus_in(text_edit, event)
            text_edit.focusOutEvent = lambda event: self.on_placeholder_focus_out(text_edit, event)
            
            # Create a custom textChanged handler
            def handle_text_changed():
                self.on_placeholder_text_changed(text_edit)
                
            text_edit.textChanged.connect(handle_text_changed)
            
        except Exception as e:
            print(f"Error setting up placeholder for text edit: {e}")
            traceback.print_exc()

    def set_placeholder_style(self, text_edit, is_placeholder):
        """Set the visual style for placeholder text"""
        try:
            from PyQt5.QtGui import QColor
            
            if is_placeholder:
                # Gray color for placeholder text
                text_edit.setStyleSheet("QPlainTextEdit { color: #888888; }")
            else:
                # Normal color for user text
                text_edit.setStyleSheet("QPlainTextEdit { color: black; }")
                
        except Exception as e:
            print(f"Error setting placeholder style: {e}")

    def on_placeholder_focus_in(self, text_edit, event):
        """Handle focus in event for placeholder text"""
        try:
            # Call original focusInEvent first
            from PyQt5.QtWidgets import QPlainTextEdit
            QPlainTextEdit.focusInEvent(text_edit, event)
            
            # Clear placeholder text when user focuses
            if hasattr(text_edit, '_is_placeholder_active') and text_edit._is_placeholder_active:
                text_edit._is_placeholder_active = False
                text_edit.clear()
                self.set_placeholder_style(text_edit, False)
                
        except Exception as e:
            print(f"Error in placeholder focus in: {e}")

    def on_placeholder_focus_out(self, text_edit, event):
        """Handle focus out event for placeholder text"""
        try:
            # Call original focusOutEvent first
            from PyQt5.QtWidgets import QPlainTextEdit
            QPlainTextEdit.focusOutEvent(text_edit, event)
            
            # Restore placeholder text if field is empty
            if text_edit.toPlainText().strip() == "":
                text_edit._is_placeholder_active = True
                text_edit.setPlainText(text_edit._placeholder_text)
                self.set_placeholder_style(text_edit, True)
                
        except Exception as e:
            print(f"Error in placeholder focus out: {e}")

    def on_placeholder_text_changed(self, text_edit):
        """Handle text changed event for placeholder text"""
        try:
            # If placeholder is active and text doesn't match placeholder, user is typing
            if (hasattr(text_edit, '_is_placeholder_active') and 
                text_edit._is_placeholder_active and 
                text_edit.toPlainText() != text_edit._placeholder_text):
                
                text_edit._is_placeholder_active = False
                self.set_placeholder_style(text_edit, False)
            
            # Call the original callback only if placeholder is not active
            if (hasattr(text_edit, '_text_changed_callback') and 
                text_edit._text_changed_callback and
                not getattr(text_edit, '_is_placeholder_active', False)):
                
                text_edit._text_changed_callback()
                
        except Exception as e:
            print(f"Error in placeholder text changed: {e}")

    def get_plain_text_value(self, text_edit):
        """Get the actual text value from a QPlainTextEdit with placeholder functionality"""
        try:
            if hasattr(text_edit, '_is_placeholder_active') and text_edit._is_placeholder_active:
                return ""  # Return empty string if placeholder is active
            else:
                return text_edit.toPlainText()
        except:
            return text_edit.toPlainText()  # Fallback to normal behavior

    def ensure_counter_party_selection_signal_connected(self):
        """Ensure the counterPartyTable selection signal is connected"""
        try:
            if not hasattr(self.ui_dialog, 'counterPartyTable_2'):
                return
                
            table = self.ui_dialog.counterPartyTable_2
            selection_model = table.selectionModel()
            
            if selection_model is not None:
                # OPTIMIZATION: Check if signal is already connected before disconnecting/reconnecting
                # This avoids unnecessary disconnect/reconnect cycles
                signal = selection_model.selectionChanged
                
                # Check if our method is already connected
                is_connected = False
                try:
                    # Try to disconnect - if it succeeds, it was connected
                    signal.disconnect(self.on_counter_party_selection_changed)
                    is_connected = True
                except:
                    # If disconnect fails, it wasn't connected
                    is_connected = False
                
                # Always reconnect (whether it was connected or not)
                signal.connect(self.on_counter_party_selection_changed)
                
                if not is_connected:
                    print("counterPartyTable selection signal connected for first time")
                
        except Exception as e:
            print(f"Error connecting counter party selection signal: {e}")
            import traceback
            traceback.print_exc()

    def on_counter_party_selection_changed(self, selected, deselected):
        """Handle selection changes in counterPartyTable to suggest categories"""
        try:
            print("DEBUG: on_counter_party_selection_changed called!")
            
            # Get selected rows
            selection_model = self.ui_dialog.counterPartyTable_2.selectionModel()
            selected_indexes = selection_model.selectedRows() if selection_model else []  # type: ignore
            
            print(f"DEBUG: Found {len(selected_indexes)} selected rows")
            
            # Only proceed if exactly one row is selected
            if len(selected_indexes) != 1:
                print("DEBUG: Not exactly one row selected, clearing suggestions")
                self.clear_category_suggestions()
                return
            
            # Get the selected row data using ID-based approach to handle sorted tables
            model = self.ui_dialog.counterPartyTable_2.model()
            index = selected_indexes[0]
            
            # Get the ID from the selected row (assuming ID is in first column)
            id_index = model.index(index.row(), 0)  # type: ignore
            id_value = model.data(id_index)  # type: ignore
            
            if id_value is None or self.selected_df is None:
                return
            
            # Find the row in selected_df using the ID
            matching_rows = self.selected_df[self.selected_df['ID'] == id_value]
            if matching_rows.empty:
                return
            
            # Extract "Bank Category" from the matching row
            bank_category = matching_rows.iloc[0].get("Bank Category", None)
            
            print(f"DEBUG: Selected row bank category: '{bank_category}'")
            
            if pd.isna(bank_category) or not str(bank_category).strip():
                print("DEBUG: Bank category is empty or NaN, clearing suggestions")
                self.clear_category_suggestions()
                return
                
            bank_category = str(bank_category).strip()
            print(f"DEBUG: Processing bank category: '{bank_category}'")
            
            # Check category associations for this bank category
            suggested_subcategory = self.find_suggested_category(bank_category)
            
            if suggested_subcategory:
                print(f"DEBUG: Found suggested subcategory: '{suggested_subcategory}'")
                self.highlight_suggested_category(suggested_subcategory)
            else:
                print("DEBUG: No suggested subcategory found, clearing suggestions")
                self.clear_category_suggestions()
                
        except Exception as e:
            print(f"ERROR in on_counter_party_selection_changed: {e}")
            import traceback
            traceback.print_exc()

    def find_suggested_category(self, bank_category):
        """Find the suggested subcategory for a given bank category"""
        try:
            # Use cached category loading for better performance
            categories_data = self.load_categories_cached()
            
            if not categories_data:
                print("DEBUG: No categories data available")
                return None
            
            print(f"DEBUG: Searching for bank category '{bank_category}' in {len(categories_data)} categories")
            
            # We also need to determine the current bank type to look in the right CSV mappings
            current_bank_type = None
            if (hasattr(self.ui_dialog, 'selectBankCombo_2') and 
                self.ui_dialog.selectBankCombo_2.currentData() is not None):
                bank_data = self.ui_dialog.selectBankCombo_2.currentData()
                print(f"DEBUG: Raw bank data: {bank_data}")
                
                # Extract the numeric bank type ID from the tuple
                if isinstance(bank_data, tuple) and len(bank_data) >= 2:
                    current_bank_type = str(bank_data[1])  # Get the numeric ID and convert to string
                else:
                    current_bank_type = str(bank_data)
                    
                print(f"DEBUG: Extracted bank type ID: {current_bank_type}")
            else:
                print("DEBUG: No current bank type selected")
            
            # Search through all subcategories for CSV mappings
            for cat_name, cat_data in categories_data.items():
                subcategories = cat_data.get('subcategories', {})
                print(f"DEBUG: Checking category '{cat_name}' with {len(subcategories)} subcategories")
                
                for sub_name, sub_data in subcategories.items():
                    print(f"DEBUG: Checking subcategory '{sub_name}'")
                    
                    # Handle both old format (string) and new format (object)
                    if isinstance(sub_data, str):
                        print(f"DEBUG: Skipping '{sub_name}' - old format (string)")
                        continue  # Old format doesn't have CSV mappings
                    
                    # Check CSV mappings in the subcategory (note: key is 'csvMappings' not 'csv_mappings')
                    csv_mappings = sub_data.get('csvMappings', {})
                    print(f"DEBUG: '{sub_name}' has csvMappings for bank types: {list(csv_mappings.keys())}")
                    
                    # If we have a current bank type, only check mappings for that bank type
                    if current_bank_type is not None:
                        if current_bank_type in csv_mappings:
                            mappings = csv_mappings[current_bank_type]
                            print(f"DEBUG: Found {len(mappings)} mappings for bank type {current_bank_type}")
                            
                            for i, mapping in enumerate(mappings):
                                mapping_category = mapping.get('category')
                                force_association = mapping.get('forceAssociation')
                                print(f"DEBUG: Mapping {i}: category='{mapping_category}', forceAssociation={force_association}")
                                
                                # Check if this bank category matches and forceAssociation is False (suggestion mode)
                                if (mapping_category == bank_category and force_association == False):
                                    print(f"DEBUG: Found matching category '{sub_name}' for bank category '{bank_category}' with forceAssociation=False (suggestion mode)")
                                    return sub_name
                        else:
                            print(f"DEBUG: No mappings found for current bank type {current_bank_type}")
                    else:
                        # No current bank type, check all mappings
                        for csv_type, mappings in csv_mappings.items():
                            print(f"DEBUG: Checking mappings for bank type {csv_type}")
                            for mapping in mappings:
                                mapping_category = mapping.get('category')
                                force_association = mapping.get('forceAssociation')
                                print(f"DEBUG: Mapping: category='{mapping_category}', forceAssociation={force_association}")
                                
                                # Check if this bank category matches and forceAssociation is False (suggestion mode)
                                if (mapping_category == bank_category and force_association == False):
                                    print(f"DEBUG: Found matching category '{sub_name}' for bank category '{bank_category}' with forceAssociation=False (suggestion mode)")
                                    return sub_name
            
            print(f"DEBUG: No matching mapping found for bank category '{bank_category}'")
            return None
            
        except Exception as e:
            print(f"ERROR in find_suggested_category: {e}")
            import traceback
            traceback.print_exc()
            return None

    def highlight_suggested_category(self, subcategory_name):
        """Highlight the suggested subcategory button with its assigned color"""
        try:
            # Clear any existing suggestions first
            self.clear_category_suggestions()
            
            # Check if categorise_layout exists
            if not hasattr(self, 'categorise_layout'):
                return
                
            if self.categorise_layout is None:
                return
            
            # Store the suggested category for clearing later
            self.current_suggested_category = subcategory_name
            
            print(f"DEBUG: Looking for button '{subcategory_name}' to highlight")
            
            # NEW LAYOUT STRUCTURE: categorise_layout -> container_widget -> main_grid -> subcat_frame -> subcat_grid -> buttons
            for main_item_idx in range(self.categorise_layout.count()):
                main_item = self.categorise_layout.itemAt(main_item_idx)
                if main_item and main_item.widget():
                    # This should be our container widget
                    container = main_item.widget()
                    if hasattr(container, 'layout') and container.layout():
                        main_grid = container.layout()  # This is the main_grid layout
                        
                        # Search through the main_grid layout for subcat_frames
                        for i in range(main_grid.count()):
                            item = main_grid.itemAt(i)
                            if item and item.widget():
                                widget = item.widget()
                                
                                # Check if this is a QFrame (subcat_frame) containing subcategory buttons
                                if isinstance(widget, QFrame) and hasattr(widget, 'layout') and widget.layout():
                                    subcat_grid = widget.layout()  # This is the subcat_grid layout
                                    
                                    # Search through subcategory grid for buttons
                                    for j in range(subcat_grid.count()):
                                        subitem = subcat_grid.itemAt(j)
                                        if subitem and subitem.widget():
                                            button = subitem.widget()
                                            if isinstance(button, QPushButton) and button.text() == subcategory_name:
                                                # Get the category color
                                                color = self.get_subcategory_color(subcategory_name)
                                                
                                                if color:
                                                    # Store original style for restoration
                                                    original_style = button.styleSheet()
                                                    button.setProperty("originalStyle", original_style)
                                                    button.setProperty("isSuggested", True)
                                                    
                                                    # Apply suggestion styling (background color with highlight)
                                                    suggestion_style = f"""
                                                        QPushButton {{
                                                            background-color: {color};
                                                            border: 3px solid #FFD700;
                                                            border-radius: 4px;
                                                            padding: 5px;
                                                            text-align: left;
                                                            font-weight: bold;
                                                            color: black;
                                                        }}
                                                    """
                                                    button.setStyleSheet(suggestion_style)
                                                    print(f"DEBUG: Highlighted button '{subcategory_name}' with color {color}")
                                                    return
                                                
        except Exception as e:
            print(f"ERROR in highlight_suggested_category: {e}")
            import traceback
            traceback.print_exc()

    def clear_category_suggestions(self):
        """Clear any category suggestions by restoring original button styles"""
        try:
            if not hasattr(self, 'categorise_layout') or self.categorise_layout is None:
                return
                
            print("DEBUG: Clearing category suggestions")
            
            # NEW LAYOUT STRUCTURE: categorise_layout -> container_widget -> main_grid -> subcat_frame -> subcat_grid -> buttons
            for main_item_idx in range(self.categorise_layout.count()):
                main_item = self.categorise_layout.itemAt(main_item_idx)
                if main_item and main_item.widget():
                    # This should be our container widget
                    container = main_item.widget()
                    if hasattr(container, 'layout') and container.layout():
                        main_grid = container.layout()  # This is the main_grid layout
                        
                        # Search through the main_grid layout for subcat_frames
                        for i in range(main_grid.count()):
                            item = main_grid.itemAt(i)
                            if item and item.widget():
                                widget = item.widget()
                                
                                # Check if this is a QFrame (subcat_frame) containing subcategory buttons
                                if isinstance(widget, QFrame) and hasattr(widget, 'layout') and widget.layout():
                                    subcat_grid = widget.layout()  # This is the subcat_grid layout
                                    
                                    # Search through subcategory grid for buttons
                                    for j in range(subcat_grid.count()):
                                        subitem = subcat_grid.itemAt(j)
                                        if subitem and subitem.widget():
                                            button = subitem.widget()
                                            if isinstance(button, QPushButton) and button.property("isSuggested"):
                                                # Restore original style
                                                original_style = button.property("originalStyle")
                                                if original_style:
                                                    button.setStyleSheet(original_style)
                                                    print(f"DEBUG: Restored style for button '{button.text()}'")
                                                button.setProperty("originalStyle", None)
                                                button.setProperty("isSuggested", False)
            
            # Clear the current suggestion tracker
            self.current_suggested_category = None
            
        except Exception as e:
            print(f"Error clearing category suggestions: {e}")

    def load_categories_cached(self):
        """Load categories from in-memory cache instead of file for better performance"""
        try:
            # Return in-memory categories directly
            if self.categories:
                return self.categories
            else:
                print("No categories loaded in memory")
                return None
            
        except Exception as e:
            print(f"ERROR loading categories: {e}")
            return None

    def invalidate_categories_cache(self):
        """Invalidate the categories cache to force reload on next access"""
        self._categories_cache = None
        self._categories_cache_mtime = None

    def get_subcategory_color(self, subcategory_name):
        """Get the color assigned to a subcategory"""
        try:
            # Use cached category loading for better performance
            categories_data = self.load_categories_cached()
            
            if not categories_data:
                return None
            
            # Search for the subcategory
            for cat_name, cat_data in categories_data.items():
                for sub_name, sub_data in cat_data.get('subcategories', {}).items():
                    if sub_name == subcategory_name:
                        # Handle different data formats
                        if isinstance(sub_data, str):
                            return sub_data  # Old format: color is the string value
                        elif hasattr(sub_data, 'name') and callable(getattr(sub_data, 'name')):
                            # QColor object - convert to hex string
                            return sub_data.name()
                        elif hasattr(sub_data, 'get'):
                            # Dictionary format
                            color = sub_data.get('color', '#FFFFFF')
                            # Check if the color is also a QColor object
                            if hasattr(color, 'name') and callable(getattr(color, 'name')):
                                return color.name()
                            return color
                        else:
                            # Unknown format, try to convert to string
                            return str(sub_data)
            
            return None
            
        except Exception as e:
            print(f"ERROR in get_subcategory_color: {e}")
            import traceback
            traceback.print_exc()
            return None

    def setup_stacked_widget_navigation(self):
        """Setup navigation buttons for stackedWidget with proper state management"""
        try:
            # Check if import page navigation buttons exist in the UI
            if hasattr(self.ui_dialog, 'previousImportPageButton_2'):
                self.ui_dialog.previousImportPageButton_2.clicked.connect(self.go_to_previous_page)
            if hasattr(self.ui_dialog, 'nextImportPageButton_2'):
                self.ui_dialog.nextImportPageButton_2.clicked.connect(self.go_to_next_page)
            
            # Add keyboard shortcuts for navigation
            from PyQt5.QtWidgets import QShortcut
            from PyQt5.QtGui import QKeySequence
            
            # Ctrl+Left Arrow for previous page (stackedWidget navigation)
            prev_shortcut = QShortcut(QKeySequence("Ctrl+Left"), self)
            prev_shortcut.activated.connect(self.go_to_previous_page)
            
            # Ctrl+Right Arrow for next page (stackedWidget navigation)
            next_shortcut = QShortcut(QKeySequence("Ctrl+Right"), self)
            next_shortcut.activated.connect(self.go_to_next_page)
            
            # Ctrl+Up Arrow for previous uncategorized row (row navigation)
            prev_row_shortcut = QShortcut(QKeySequence("Ctrl+Up"), self)
            prev_row_shortcut.activated.connect(self.go_to_previous_uncategorized_row)
            
            # Ctrl+Down Arrow for next uncategorized row (row navigation)
            next_row_shortcut = QShortcut(QKeySequence("Ctrl+Down"), self)
            next_row_shortcut.activated.connect(self.go_to_next_uncategorized_row)
            
            # Connect stackedWidget page change signal to update navigation state
            self.ui_dialog.stackedWidget_2.currentChanged.connect(self.on_stacked_widget_page_changed)
            
            # Set initial navigation state
            self.update_navigation_buttons()
            
        except Exception as e:
            print(f"Navigation setup error: {e}")

    def on_stacked_widget_page_changed(self, index):
        """Handle stackedWidget page changes and update navigation state"""
        try:
            print(f"StackedWidget page changed to index: {index}")
            
            # Update max unlocked page if we're moving forward
            if index > self.max_unlocked_page:
                self.max_unlocked_page = index
                print(f"Max unlocked page updated to: {self.max_unlocked_page}")
            
            # Update navigation buttons based on new state
            self.update_navigation_buttons()
            
            # Check if this is page_6 and refresh drag-drop widgets if needed
            try:
                for i in range(self.ui_dialog.stackedWidget_2.count()):
                    widget = self.ui_dialog.stackedWidget_2.widget(i)
                    if widget and hasattr(widget, 'objectName') and widget.objectName() == 'page_6':
                        if i == index:  # page_6 is now visible
                            print(f"DEBUG: page_6 is now visible (index {index})")
                            if hasattr(self, 'refresh_drag_drop_widgets'):
                                self.refresh_drag_drop_widgets()
                        break
            except Exception as e:
                print(f"DEBUG: Error checking for page_6 visibility: {e}")
            
        except Exception as e:
            print(f"Error handling page change: {e}")

    def reset_navigation_state(self):
        """Reset navigation state to initial conditions"""
        try:
            self.max_unlocked_page = 0
            self.ui_dialog.stackedWidget_2.setCurrentIndex(0)
            self.update_navigation_buttons()
            
            # Clear the file path display when resetting navigation
            self.clear_file_path_display()
            
            print("Navigation state reset to initial conditions")
        except Exception as e:
            print(f"Error resetting navigation state: {e}")

    def unlock_next_page(self):
        """Unlock the next page for navigation (called when user completes required action)"""
        try:
            current_page = self.ui_dialog.stackedWidget_2.currentIndex()
            if current_page + 1 <= 2:  # We have pages 0, 1, 2
                self.max_unlocked_page = max(self.max_unlocked_page, current_page + 1)
                self.update_navigation_buttons()
                print(f"Unlocked page {current_page + 1}")
        except Exception as e:
            print(f"Error unlocking next page: {e}")

    def go_to_previous_page(self):
        """Navigate to previous page in stackedWidget (only if allowed)"""
        try:
            current_index = self.ui_dialog.stackedWidget_2.currentIndex()
            if current_index > 0:
                self.ui_dialog.stackedWidget_2.setCurrentIndex(current_index - 1)
                print(f"Navigated to page {current_index - 1}")
                # Note: update_navigation_buttons() will be called by on_stacked_widget_page_changed
        except Exception as e:
            print(f"Error navigating to previous page: {e}")

    def go_to_next_page(self):
        """Navigate to next page in stackedWidget (only if unlocked)"""
        try:
            current_index = self.ui_dialog.stackedWidget_2.currentIndex()
            # Only allow navigation if the next page is unlocked
            if current_index < self.max_unlocked_page:
                self.ui_dialog.stackedWidget_2.setCurrentIndex(current_index + 1)
                print(f"Navigated to page {current_index + 1}")
                # Note: update_navigation_buttons() will be called by on_stacked_widget_page_changed
            else:
                print(f"Page {current_index + 1} is locked - complete current page requirements first")
        except Exception as e:
            print(f"Error navigating to next page: {e}")

    def update_navigation_buttons(self):
        """Update the enabled state of navigation buttons based on current state"""
        try:
            current_index = self.ui_dialog.stackedWidget_2.currentIndex()
            
            # Previous button: enabled if we're not on the first page
            previous_enabled = current_index > 0
            
            # Next button: enabled if the next page is unlocked
            next_enabled = current_index < self.max_unlocked_page
            
            # Update previous import page button
            if hasattr(self.ui_dialog, 'previousImportPageButton_2'):
                self.ui_dialog.previousImportPageButton_2.setEnabled(previous_enabled)

            # Update next import page button
            if hasattr(self.ui_dialog, 'nextImportPageButton_2'):
                self.ui_dialog.nextImportPageButton_2.setEnabled(next_enabled)
            
            # Update page indicator label if it exists
            if hasattr(self.ui_dialog, 'pageIndicatorLabel'):
                page_text = f"Page {current_index + 1} of 3 (unlocked: {self.max_unlocked_page + 1})"
                self.ui_dialog.pageIndicatorLabel.setText(page_text)  # type: ignore
            
            print(f"Navigation buttons updated - Previous: {previous_enabled}, Next: {next_enabled}")
                
        except Exception as e:
            print(f"Error updating navigation buttons: {e}")

    def setup_drag_drop_lists(self):
        """Replace the default QListWidget with custom DragDropListWidget while preserving Qt Designer layout structure"""
        
        # Store references to original widgets
        native_original = self.ui_dialog.nativeCategoriesList_2
        my_original = self.ui_dialog.myCategoriesList_2
        
        # Replace each widget individually using a generic replacement function
        # This approach is independent of the specific layout structure
        
        try:
            # Replace nativeCategoriesList_2
            new_native = self.replace_widget_preserve_layout(
                native_original, 
                DragDropListWidget, 
                widget_kwargs={'allow_drag': True, 'allow_drop': True, 'list_type': "source"}
            )
            
            if new_native is None:
                print("ERROR: Failed to replace nativeCategoriesList_2 - continuing with second widget")
            
            # Replace myCategoriesList_2
            new_my = self.replace_widget_preserve_layout(
                my_original, 
                DragDropListWidget, 
                widget_kwargs={'allow_drag': True, 'allow_drop': True, 'list_type': "target"}
            )
            
            if new_my is None:
                print("ERROR: Failed to replace myCategoriesList_2")
                
        except Exception as e:
            print(f"ERROR in setup_drag_drop_lists: {e}")
            import traceback
            traceback.print_exc()
            return
        
        # Store a flag that widgets have been replaced
        self._drag_drop_widgets_replaced = True

    def refresh_drag_drop_widgets(self):
        """Force refresh and visibility of drag-drop widgets"""
        try:
            if hasattr(self, '_drag_drop_widgets_replaced') and self._drag_drop_widgets_replaced:
                
                if hasattr(self.ui_dialog, 'nativeCategoriesList_2'):
                    widget = self.ui_dialog.nativeCategoriesList_2
                    widget.setVisible(True)
                    widget.show()
                    widget.update()
                
                if hasattr(self.ui_dialog, 'myCategoriesList_2'):
                    widget = self.ui_dialog.myCategoriesList_2
                    widget.setVisible(True)
                    widget.show()
                    widget.update()
        except Exception as e:
            print(f"ERROR: Error refreshing drag-drop widgets: {e}")

    def replace_widget_preserve_layout(self, original_widget, new_widget_class, widget_kwargs=None):
        """
        Generic function to replace any widget while preserving its exact position and properties in the layout.
        This approach is completely independent of the specific layout structure used in Qt Designer.
        
        Args:
            original_widget: The widget to replace
            new_widget_class: The class to create the new widget from
            widget_kwargs: Keyword arguments to pass to the new widget constructor
            
        Returns:
            The new widget instance, or None if replacement failed
        """
        if widget_kwargs is None:
            widget_kwargs = {}
            
        try:
            # Get the parent widget (not layout parent)
            parent_widget = original_widget.parent()
            if not parent_widget:
                print("ERROR: Original widget has no parent")
                return None
            
            # Store original properties that we want to preserve
            original_geometry = original_widget.geometry()
            original_size_policy = original_widget.sizePolicy()
            original_object_name = original_widget.objectName()
            original_visible = original_widget.isVisible()
            original_enabled = original_widget.isEnabled()
            original_tooltip = original_widget.toolTip()
            original_style_sheet = original_widget.styleSheet()
            
            # Find the layout that contains this widget (if any)
            containing_layout = None
            widget_index_in_layout = -1
            
            # Search through all possible layouts in the parent widget
            containing_layout, widget_index_in_layout = self.find_widget_in_layouts(parent_widget, original_widget)
            
            if containing_layout:
                
                # Create new widget with the same parent
                new_widget = new_widget_class(parent_widget, **widget_kwargs)
                
                # Apply all the original properties
                new_widget.setObjectName(original_object_name)
                new_widget.setSizePolicy(original_size_policy)
                new_widget.setVisible(True)  # Force visible regardless of original state
                new_widget.setEnabled(original_enabled)
                new_widget.setToolTip(original_tooltip)
                new_widget.setStyleSheet(original_style_sheet)
                
                # Ensure the widget is visible
                new_widget.show()
                
                # CRITICAL: Update UI dialog reference BEFORE removing old widget
                if hasattr(self, 'ui_dialog'):
                    if original_object_name == 'nativeCategoriesList_2':
                        self.ui_dialog.nativeCategoriesList_2 = new_widget
                    elif original_object_name == 'myCategoriesList_2':
                        self.ui_dialog.myCategoriesList_2 = new_widget
                
                # Insert the new widget at the exact same position
                # Handle different layout types
                from PyQt5.QtWidgets import QGridLayout, QBoxLayout
                
                if isinstance(containing_layout, QGridLayout):
                    # For QGridLayout, we need to get the original position BEFORE removing the widget
                    try:
                        # Find the grid position of the original widget before removing it
                        original_row, original_col, original_rowspan, original_colspan = None, None, None, None
                        
                        # Search through all grid positions to find our widget
                        for i in range(containing_layout.count()):
                            item = containing_layout.itemAt(i)
                            if item and item.widget() == original_widget:
                                original_row, original_col, original_rowspan, original_colspan = containing_layout.getItemPosition(i)
                                break
                        
                        # Remove the original widget from the layout
                        containing_layout.removeWidget(original_widget)
                        
                        # Add the new widget at the exact same grid position
                        if original_row is not None and original_col is not None:
                            if original_rowspan is None or original_rowspan == 0:
                                original_rowspan = 1
                            if original_colspan is None or original_colspan == 0:
                                original_colspan = 1
                            containing_layout.addWidget(new_widget, original_row, original_col, original_rowspan, original_colspan)
                        else:
                            # Fallback: add at position 0,0
                            containing_layout.addWidget(new_widget, 0, 0)
                    except Exception as e:
                        # Remove the widget first if we haven't already
                        try:
                            containing_layout.removeWidget(original_widget)
                        except:
                            pass
                        # Fallback: add at position 0,0
                        containing_layout.addWidget(new_widget, 0, 0)
                        
                else:
                    # For non-grid layouts, remove first then insert
                    containing_layout.removeWidget(original_widget)
                    
                    if isinstance(containing_layout, QBoxLayout):
                        # For box layouts (QVBoxLayout, QHBoxLayout), use insertWidget
                        containing_layout.insertWidget(widget_index_in_layout, new_widget)
                    else:
                        # For other layout types, try the generic approach
                        try:
                            containing_layout.insertWidget(widget_index_in_layout, new_widget)
                        except AttributeError:
                            # If insertWidget doesn't exist, try addWidget
                            containing_layout.addWidget(new_widget)
                
                # CRITICAL: Force the layout to update and resize the widget properly
                containing_layout.activate()  # Force layout to recalculate
                containing_layout.update()
                parent_widget.updateGeometry()
                new_widget.updateGeometry()
                
                # Force Qt to process pending events for layout calculations
                from PyQt5.QtWidgets import QApplication
                QApplication.processEvents()
                
                # Force the widget to be visible and get proper size from layout
                new_widget.setVisible(True)
                new_widget.show()
                
                # Process events again after showing
                QApplication.processEvents()
                
                # If the size is still wrong, force a minimum size based on original
                if new_widget.size().width() < 200:  # Original was 308
                    new_widget.setMinimumSize(original_geometry.width(), original_geometry.height())
                    QApplication.processEvents()
                
                # Delete the original widget
                original_widget.deleteLater()
                
                return new_widget
                
            else:
                # Widget is not in a layout - it uses absolute positioning
                
                # Create new widget with the same parent
                new_widget = new_widget_class(parent_widget, **widget_kwargs)
                
                # Apply all the original properties including geometry
                new_widget.setObjectName(original_object_name)
                new_widget.setGeometry(original_geometry)
                new_widget.setSizePolicy(original_size_policy)
                new_widget.setVisible(True)  # Force visible regardless of original state
                new_widget.setEnabled(original_enabled)
                new_widget.setToolTip(original_tooltip)
                new_widget.setStyleSheet(original_style_sheet)
                
                # Ensure the widget is visible
                new_widget.show()
                
                # CRITICAL: Update UI dialog reference BEFORE removing old widget
                if hasattr(self, 'ui_dialog'):
                    if original_object_name == 'nativeCategoriesList_2':
                        self.ui_dialog.nativeCategoriesList_2 = new_widget
                    elif original_object_name == 'myCategoriesList_2':
                        self.ui_dialog.myCategoriesList_2 = new_widget
                
                # Delete the original widget
                original_widget.deleteLater()
                
                return new_widget
                
        except Exception as e:
            print(f"ERROR in replace_widget_preserve_layout: {e}")
            import traceback
            traceback.print_exc()
            return None

    def find_widget_in_layouts(self, parent_widget, target_widget):
        """
        Recursively search for a widget in all layouts within a parent widget.
        Returns (layout, index) if found, (None, -1) if not found.
        """
        from PyQt5.QtWidgets import QLayout
        
        def search_layout(layout):
            """Recursively search a layout for the target widget"""
            if not layout:
                return None, -1
                
            # Check direct children of this layout
            for i in range(layout.count()):
                item = layout.itemAt(i)
                if not item:
                    continue
                    
                # Check if this item is our target widget
                if item.widget() == target_widget:
                    return layout, i
                
                # If this item contains a sub-layout, search it recursively
                if item.layout():
                    sub_layout, sub_index = search_layout(item.layout())
                    if sub_layout:
                        return sub_layout, sub_index
            
            return None, -1
        
        # Start with the parent widget's main layout
        main_layout = parent_widget.layout()
        if main_layout:
            result = search_layout(main_layout)
            if result[0] is not None:  # Found in main layout
                return result
        
        # If no main layout, check if any child widgets have layouts
        for child in parent_widget.findChildren(QLayout):
            layout, index = search_layout(child)
            if layout:
                return layout, index
        
        print(f"DEBUG: Widget not found in any layout")
        return None, -1

    def safe_add_list_item(self, list_widget, text, is_header=False, is_draggable=False, has_checkbox=False, is_checked=False):
        """Safely add an item to a list widget, with fallback for standard QListWidget"""
        if hasattr(list_widget, 'add_draggable_item_with_checkbox') and has_checkbox:
            list_widget.add_draggable_item_with_checkbox(text, is_checked=is_checked)
        elif hasattr(list_widget, 'add_draggable_item') and is_draggable:
            list_widget.add_draggable_item(text)
        elif hasattr(list_widget, 'add_fixed_item') and not is_header:
            list_widget.add_fixed_item(text)
        elif hasattr(list_widget, 'add_category_header') and is_header:
            list_widget.add_category_header(text)
        elif hasattr(list_widget, 'add_spacer') and text == "":
            list_widget.add_spacer()
        else:
            # Fallback for standard QListWidget
            from PyQt5.QtWidgets import QListWidgetItem
            if text:  # Don't add empty spacer items in fallback mode
                item = QListWidgetItem(text)
                list_widget.addItem(item)

    def populate_categories_list(self):
        """Populate myCategoriesList_2 with categories and subcategories from in-memory categories"""
        # Clear the list first
        self.ui_dialog.myCategoriesList_2.clear()
        
        # Use in-memory categories instead of reading from file
        if not self.categories or all(not cat.get('subcategories', {}) for cat in self.categories.values()):
            # If no categories exist in memory, add a placeholder
            # Check if we have the custom widget with add_fixed_item method
            if hasattr(self.ui_dialog.myCategoriesList_2, 'add_fixed_item'):
                self.ui_dialog.myCategoriesList_2.add_fixed_item("No categories loaded - open a .bin file to load categories")
            else:
                # Fallback for standard QListWidget
                from PyQt5.QtWidgets import QListWidgetItem
                item = QListWidgetItem("No categories loaded - open a .bin file to load categories")
                self.ui_dialog.myCategoriesList_2.addItem(item)
            return
            
        # Get the current selected bank type (if any)
        current_bank_type = None
        if (hasattr(self.ui_dialog, 'selectBankCombo_2') and 
            self.ui_dialog.selectBankCombo_2.currentData() is not None):
            current_bank_type = self.ui_dialog.selectBankCombo_2.currentData()
            
        try:
            # Add categories and their subcategories from in-memory data
            for cat_index, (cat_name, cat_data) in enumerate(self.categories.items()):
                # Add empty line before each category (except the first one)
                if cat_index > 0:
                    self.safe_add_list_item(self.ui_dialog.myCategoriesList_2, "")  # Spacer
                
                # Add category as a header (display-only)
                self.safe_add_list_item(self.ui_dialog.myCategoriesList_2, f"📁 {cat_name}", is_header=True)
                
                # Add all subcategories under this category as fixed items
                subcategories = cat_data.get('subcategories', {})
                for sub_index, (sub_name, sub_data) in enumerate(subcategories.items()):
                    # Add empty line before each subcategory (except the first one in each category)
                    if sub_index > 0:
                        self.safe_add_list_item(self.ui_dialog.myCategoriesList_2, "")  # Spacer
                    # Handle both old format (string) and new format (object)
                    if isinstance(sub_data, str):
                        # Old format: subcategory is just a color string
                        self.ui_dialog.myCategoriesList_2.add_fixed_item(sub_name)
                    else:
                        # New format: subcategory is an object with potential CSV mappings
                        csv_mappings = sub_data.get('csvMappings', {})
                        
                        # If we have a current bank type, only show mappings for that bank type
                        if current_bank_type and csv_mappings and str(current_bank_type) in csv_mappings:
                            # Show subcategory with CSV mappings for current bank type only
                            bank_categories = csv_mappings[str(current_bank_type)]
                            if bank_categories:
                                # Get bank name from CSV_TYPE_MAPPING
                                from utils.panda_importer import CSV_TYPE_MAPPING
                                bank_name = CSV_TYPE_MAPPING.get(current_bank_type, {}).get('name', f'Bank {current_bank_type}')
                                
                                self.ui_dialog.myCategoriesList_2.add_fixed_item(f"{sub_name} → {bank_name}")
                                
                                for bank_cat in bank_categories:
                                    category_name = bank_cat.get('category', 'Unknown')
                                    force_assoc = bank_cat.get('forceAssociation', False)
                                    status_icon = "✓" if force_assoc else "○"
                                    self.ui_dialog.myCategoriesList_2.add_fixed_item(f"    {status_icon} {category_name}")
                            else:
                                # No mappings for current bank type, just show subcategory name
                                self.ui_dialog.myCategoriesList_2.add_fixed_item(sub_name)
                        elif not current_bank_type and csv_mappings:
                            # No current bank type selected, show all CSV mappings
                            self.ui_dialog.myCategoriesList_2.add_fixed_item(sub_name)
                            
                            # Add CSV mappings under the subcategory
                            for csv_type_id, bank_categories in csv_mappings.items():
                                # Get bank name from CSV_TYPE_MAPPING
                                from utils.panda_importer import CSV_TYPE_MAPPING
                                
                                # Parse composite key (bank_type_id_nickname) or simple bank_type_id
                                if '_' in str(csv_type_id):
                                    # Composite key format: "bank_type_id_nickname"
                                    parts = str(csv_type_id).split('_', 1)  # Split only on first underscore
                                    bank_type_id_for_lookup = int(parts[0])
                                    nickname_from_key = parts[1]
                                else:
                                    # Simple bank_type_id format
                                    bank_type_id_for_lookup = int(csv_type_id)
                                    nickname_from_key = None
                                
                                bank_name = CSV_TYPE_MAPPING.get(bank_type_id_for_lookup, {}).get('name', f'Bank {bank_type_id_for_lookup}')
                                
                                # Show bank name with nickname if available
                                if nickname_from_key:
                                    display_name = f"{bank_name} ({nickname_from_key})"
                                else:
                                    display_name = bank_name
                                
                                self.ui_dialog.myCategoriesList_2.add_fixed_item(f"  📋 {display_name}:")
                                
                                for bank_cat in bank_categories:
                                    category_name = bank_cat.get('category', 'Unknown')
                                    force_assoc = bank_cat.get('forceAssociation', False)
                                    status_icon = "✓" if force_assoc else "○"
                                    self.ui_dialog.myCategoriesList_2.add_fixed_item(f"    {status_icon} {category_name}")
                        else:
                            # No CSV mappings, just add the subcategory name
                            self.ui_dialog.myCategoriesList_2.add_fixed_item(sub_name)
                    
        except Exception as e:
            print(f"Error populating categories list: {e}")
            self.ui_dialog.myCategoriesList_2.add_fixed_item("Error loading categories")

    def setup_categorise_tab(self):
        from PyQt5.QtWidgets import QGridLayout, QScrollArea, QWidget, QVBoxLayout, QSizePolicy
        from PyQt5.QtCore import QTimer
        
        # Get the placeholder widget from the UI
        if not hasattr(self.ui_dialog, 'categoriesWidgetArea_2'):
            print("ERROR: categoriesWidgetArea_2 not found in UI!")
            return
            
        self.categories_placeholder = self.ui_dialog.categoriesWidgetArea_2

        if self.categories_placeholder is None:
            print("ERROR: categoriesWidgetArea_2 is None!")
            return

        # Get the layout of the placeholder (must be set in Designer)
        placeholder_layout = self.categories_placeholder.layout()
        if placeholder_layout is None:
            # If not set, create a layout (should be set in Designer ideally)
            placeholder_layout = QVBoxLayout(self.categories_placeholder)
            self.categories_placeholder.setLayout(placeholder_layout)

        # Ensure the placeholder widget can expand to fill available space
        self.categories_placeholder.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # Create the scroll area and container
        self.scroll_area = QScrollArea(self.categories_placeholder)
        self.scroll_area.setWidgetResizable(True)
        # Let Qt Designer's layout determine the size completely - no constraints
        
        self.categorise_container = QWidget()
        self.categorise_layout = QGridLayout(self.categorise_container)  # Use QGridLayout instead of QVBoxLayout
        self.categorise_layout.setHorizontalSpacing(10)  # Space between category columns (reduced from 20 to match calculations)
        self.categorise_layout.setVerticalSpacing(5)     # Space between subcategory buttons
        
        self.categorise_container.setLayout(self.categorise_layout)
        self.categorise_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)  # Expand to fill all available space
        self.scroll_area.setWidget(self.categorise_container)
        self.scroll_area.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)  # Expand to fill all available space

        # Add the scroll area to the placeholder's layout
        placeholder_layout.addWidget(self.scroll_area)
        
        # Install event filter to detect when the scroll area is resized
        self.scroll_area.installEventFilter(self)

    def eventFilter(self, a0, a1):
        """Event filter to detect when scroll area is resized"""
        from PyQt5.QtCore import QEvent, QTimer
        
        try:
            if a0 == self.scroll_area and a1 is not None and hasattr(a1, 'type'):
                if a1.type() == 14:  # QEvent.Resize value
                    print(f"DEBUG: Scroll area resized to {self.scroll_area.width()}×{self.scroll_area.height()}")
                    # Use a timer to avoid excessive updates during resize
                    if hasattr(self, '_resize_timer'):
                        self._resize_timer.stop()
                    self._resize_timer = QTimer()
                    self._resize_timer.setSingleShot(True)
                    self._resize_timer.timeout.connect(self.refresh_categorise_tab_when_ready)
                    self._resize_timer.start(200)  # Wait 200ms after resize stops
        except Exception as e:
            print(f"DEBUG: Event filter error: {e}")
            
        return super().eventFilter(a0, a1)
    
    def refresh_categorise_tab_when_ready(self):
        """Refresh categorise tab only when widgets have proper dimensions"""
        if not hasattr(self, 'scroll_area') or not self.scroll_area:
            print("DEBUG: Scroll area not ready, skipping refresh")
            return
            
        # Check if scroll area has reasonable dimensions
        if self.scroll_area.width() > 100 and self.scroll_area.height() > 50:
            print(f"DEBUG: Scroll area ready with dimensions {self.scroll_area.width()}×{self.scroll_area.height()}, refreshing layout")
            self.refresh_categorise_tab()
        else:
            print(f"DEBUG: Scroll area still too small ({self.scroll_area.width()}×{self.scroll_area.height()}), will wait for next resize")
    
    def get_actual_available_dimensions(self):
        """Get the actual available dimensions from rendered widgets"""
        margin = 20
        
        # Try scroll area viewport first (most accurate)
        if hasattr(self, 'scroll_area') and self.scroll_area:
            viewport = self.scroll_area.viewport()
            if viewport and viewport.width() > 100 and viewport.height() > 50:
                width = viewport.width() - margin
                height = viewport.height() - margin
                print(f"DEBUG: ✓ Using viewport dimensions: {viewport.width()}×{viewport.height()} → {width}×{height}")
                return width, height
                
            # Fallback to scroll area itself
            if self.scroll_area.width() > 100 and self.scroll_area.height() > 50:
                width = self.scroll_area.width() - margin
                height = self.scroll_area.height() - margin  
                print(f"DEBUG: ✓ Using scroll area dimensions: {self.scroll_area.width()}×{self.scroll_area.height()} → {width}×{height}")
                return width, height
        
        # Try placeholder widget
        if hasattr(self, 'categories_placeholder') and self.categories_placeholder:
            if self.categories_placeholder.width() > 100 and self.categories_placeholder.height() > 50:
                width = self.categories_placeholder.width() - margin
                height = self.categories_placeholder.height() - margin
                print(f"DEBUG: ✓ Using placeholder dimensions: {self.categories_placeholder.width()}×{self.categories_placeholder.height()} → {width}×{height}")
                return width, height
        
        # If no reliable dimensions available, return None to indicate we should wait
        print("DEBUG: ✗ No reliable dimensions available yet")
        return None, None

    def refresh_categorise_tab(self):
        from PyQt5.QtWidgets import QGridLayout, QLabel, QPushButton, QSpacerItem, QSizePolicy, QWidget, QVBoxLayout, QFrame, QHBoxLayout
        from PyQt5.QtCore import Qt
        from PyQt5.QtGui import QColor

        print("DEBUG: refresh_categorise_tab called")
        print(f"🔄 REFRESH_CATEGORISE_TAB: Starting category layout refresh...")
        print(f"DEBUG: categorise_layout exists: {hasattr(self, 'categorise_layout')}")
        print(f"DEBUG: categorise_layout is None: {self.categorise_layout is None if hasattr(self, 'categorise_layout') else 'No attribute'}")
        print(f"DEBUG: categories exists: {hasattr(self, 'categories')}")
        print(f"DEBUG: categories content: {len(self.categories) if hasattr(self, 'categories') and self.categories else 'None or empty'}")

        # Clear layout
        print(f"DEBUG: About to check categorise_layout - type: {type(self.categorise_layout)}")
        print(f"DEBUG: categorise_layout bool check: {bool(self.categorise_layout)}")
        if self.categorise_layout is not None:
            print("DEBUG: Clearing categorise_layout")
            while self.categorise_layout.count():
                child = self.categorise_layout.takeAt(0)
                if child and child.widget():
                    child.widget().deleteLater()  # type: ignore
        else:
            print("DEBUG: categorise_layout is None, cannot clear")

        # Use in-memory categories instead of reading from file
        if not self.categories or all(not cat.get('subcategories', {}) for cat in self.categories.values()):
            print("DEBUG: No categories loaded, showing message")
            label = QLabel("No categories loaded - open a .bin file or use CSV import to load categories")
            if self.categorise_layout is not None:
                self.categorise_layout.addWidget(label, 0, 0)
                print("DEBUG: Added 'no categories' label to layout")
            else:
                print("DEBUG: Cannot add label - categorise_layout is None")
            return

        # Get actual dimensions from rendered widgets
        available_width, available_height = self.get_actual_available_dimensions()
        
        # If dimensions aren't available yet, defer the layout
        if available_width is None or available_height is None:
            print("DEBUG: Widget dimensions not ready yet, deferring layout calculation")
            return
            
        print(f"DEBUG: Using actual widget dimensions: {available_width}w × {available_height}h")
        
        # Layout constants - make much more conservative to account for all spacing
        button_height = 32  # Fixed button height
        header_height = 30  # Header height
        spacing_v = 5  # Vertical spacing between buttons
        spacing_h = 10  # Horizontal spacing between categories (matches actual grid spacing)
        subcat_spacing_h = 12  # Horizontal spacing between subcategory columns
        
        # Calculate button width constraints - make narrower to fit more
        min_button_width = 80  # Narrower minimum (was 100)
        max_button_width = 130  # Even narrower maximum (was 140)
        
        # Account for ALL margins and padding we're missing:
        # - Main layout margins
        # - Subcategory grid margins (5px left + 5px right = 10px per category)
        # - Button padding (accounted for in button width)
        # - Header padding
        # - Safety margin for calculation errors
        category_margin_overhead = 20  # More conservative estimate (was 15)
        
        # Calculate how many main category columns we can fit without horizontal scroll
        min_category_width = min_button_width + spacing_h + category_margin_overhead
        max_main_categories_no_hscroll = max(1, available_width // min_category_width)
        
        # Calculate how many total subcategory columns can fit
        max_total_columns_fit = available_width // (min_button_width + subcat_spacing_h)
        
        print(f"DEBUG: Max main categories without horizontal scroll: {max_main_categories_no_hscroll}")
        print(f"DEBUG: Max total subcategory columns that fit: {max_total_columns_fit}")
        
        # Get main categories and their subcategory counts
        main_categories = list(self.categories.keys())
        num_main_categories = len(main_categories)
        
        # Calculate usable height for subcategory buttons (reserve space for headers and margins)
        usable_height = available_height - header_height - 20  # Reduced margin for more realistic height
        max_buttons_per_column_height = max(1, usable_height // (button_height + spacing_v))
        
        print(f"DEBUG: Usable height: {usable_height}px, Max buttons per column: {max_buttons_per_column_height}")
        
        # SMART WIDTH ALLOCATION: Calculate optimal columns needed for each category first
        # Then check if total columns fit without horizontal scroll
        
        category_column_needs = {}
        total_columns_needed = 0
        
        # First pass: Calculate how many columns each category ideally needs
        for cat_name, cat_data in self.categories.items():
            subcategories = list(cat_data.get('subcategories', {}).items())
            num_subcategories = len(subcategories)
            
            # Calculate minimum columns needed based on height capacity
            min_columns_needed = max(1, (num_subcategories + max_buttons_per_column_height - 1) // max_buttons_per_column_height)
            category_column_needs[cat_name] = min_columns_needed
            total_columns_needed += min_columns_needed
            
            print(f"DEBUG: {cat_name} ({num_subcategories} subcats) needs {min_columns_needed} columns")
        
        print(f"DEBUG: Total columns needed: {total_columns_needed}, available space for: {max_main_categories_no_hscroll}")
        print(f"DEBUG: Number of main categories: {num_main_categories}")
        
        # ============================================================================
        # LAYOUT STRATEGY SELECTION
        # ============================================================================
        # Strategy 1: No scrolls (main categories fit AND total columns fit)
        # Strategy 2: Horizontal scroll only (too many main categories)  
        # Strategy 3: Vertical scroll only (main categories fit, but subcategories need optimization)
        # Strategy 4: Both scrolls (fallback for extreme cases)
        # ============================================================================
        
        category_layout_info = {}
        
        if num_main_categories > max_main_categories_no_hscroll:
            # Strategy 2: Horizontal scroll only (too many main categories)
            print(f"DEBUG: Strategy 2 - Horizontal scroll only")
            print(f"DEBUG: Too many main categories ({num_main_categories} > {max_main_categories_no_hscroll} available)")
            
            # Use equal width distribution with horizontal scroll
            width_per_main_category = available_width // num_main_categories
            print(f"DEBUG: Width per category: {width_per_main_category}px")
            
            for cat_name, cat_data in self.categories.items():
                subcategories = list(cat_data.get('subcategories', {}).items())
                num_subcategories = len(subcategories)
                
                # Calculate optimal button width for this category
                button_width = min(max_button_width, max(min_button_width, width_per_main_category - spacing_h - 30))
                
                # Calculate how many subcategory columns we can fit
                subcat_column_width = button_width + subcat_spacing_h
                max_subcat_columns = max(1, (width_per_main_category - 30) // subcat_column_width)
                
                # Optimize for height usage
                min_columns_needed = max(1, (num_subcategories + max_buttons_per_column_height - 1) // max_buttons_per_column_height)
                columns_needed = min(min_columns_needed, max_subcat_columns)
                buttons_per_column = min(max_buttons_per_column_height, max(1, (num_subcategories + columns_needed - 1) // columns_needed))
                
                category_layout_info[cat_name] = {
                    'subcategories': subcategories,
                    'columns_needed': columns_needed,
                    'buttons_per_column': buttons_per_column,
                    'button_width': button_width
                }
                
                print(f"DEBUG: {cat_name}: {num_subcategories} subcats → {columns_needed} cols × {buttons_per_column} rows")
        
        elif total_columns_needed <= max_total_columns_fit:
            # Strategy 1: No scrolls (everything fits perfectly)
            print(f"DEBUG: Strategy 1 - No scrolls needed")
            print(f"DEBUG: All {total_columns_needed} columns fit in {max_total_columns_fit} available columns")
            
            # Use optimal layout for each category
            for cat_name, cat_data in self.categories.items():
                subcategories = list(cat_data.get('subcategories', {}).items())
                num_subcategories = len(subcategories)
                
                columns_needed = category_column_needs[cat_name]
                
                # Smart width allocation based on column needs
                width_for_this_category = (available_width * columns_needed) // total_columns_needed
                spacing_overhead = (columns_needed - 1) * subcat_spacing_h + 30
                usable_width_per_category = width_for_this_category - spacing_overhead
                button_width = min(max_button_width, max(min_button_width, usable_width_per_category // columns_needed))
                
                buttons_per_column = min(max_buttons_per_column_height, max(1, (num_subcategories + columns_needed - 1) // columns_needed))
                
                category_layout_info[cat_name] = {
                    'subcategories': subcategories,
                    'columns_needed': columns_needed,
                    'buttons_per_column': buttons_per_column,
                    'button_width': button_width
                }
                
                print(f"DEBUG: {cat_name}: {num_subcategories} subcats → {columns_needed} cols × {buttons_per_column} rows")
        
        else:
            # Strategy 3: Vertical scroll only (main categories fit, but need to optimize subcategories)
            print(f"DEBUG: Strategy 3 - Vertical scroll only")
            print(f"DEBUG: Main categories fit ({num_main_categories} <= {max_main_categories_no_hscroll}), but optimizing subcategories")
            print(f"DEBUG: Total columns needed ({total_columns_needed}) > available ({max_total_columns_fit})")
            
            # Strategy 3: Distribute subcategories across as many columns as possible to minimize vertical scroll
            # Use proportional allocation based on subcategory count, but respect max available columns
            
            total_subcategories = sum(len(cat_data.get('subcategories', {})) for cat_data in self.categories.values())
            
            for cat_name, cat_data in self.categories.items():
                subcategories = list(cat_data.get('subcategories', {}).items())
                num_subcategories = len(subcategories)
                
                # Allocate columns proportionally, but ensure we don't exceed available space
                proportional_share = num_subcategories / total_subcategories
                max_columns_for_this_category = int(max_total_columns_fit * proportional_share)
                max_columns_for_this_category = max(1, max_columns_for_this_category)  # At least 1 column
                
                # Calculate minimum columns needed based on height constraint
                min_columns_needed = max(1, (num_subcategories + max_buttons_per_column_height - 1) // max_buttons_per_column_height)
                
                # Use the minimum of what we need and what we can allocate
                columns_needed = min(min_columns_needed, max_columns_for_this_category)
                
                # Calculate buttons per column based on chosen columns
                buttons_per_column = max(1, (num_subcategories + columns_needed - 1) // columns_needed)
                
                # Calculate button width - use available space efficiently
                width_per_column = (available_width // max_total_columns_fit) - subcat_spacing_h
                button_width = min(max_button_width, max(min_button_width, width_per_column))
                
                category_layout_info[cat_name] = {
                    'subcategories': subcategories,
                    'columns_needed': columns_needed,
                    'buttons_per_column': buttons_per_column,
                    'button_width': button_width
                }
                
                print(f"DEBUG: {cat_name}: {num_subcategories} subcats → {columns_needed} cols × {buttons_per_column} rows (proportional: {proportional_share:.2f}, max_allowed: {max_columns_for_this_category})")
        
        print(f"DEBUG: Final layout calculation complete")

        # Create main grid layout
        main_grid = QGridLayout()
        main_grid.setHorizontalSpacing(spacing_h)
        main_grid.setVerticalSpacing(10)
        
        current_column = 0
        
        for cat_name, cat_data in self.categories.items():
            print(f"DEBUG: Processing category: {cat_name}")
            
            layout_info = category_layout_info[cat_name]
            subcategories = layout_info['subcategories']
            columns_needed = layout_info['columns_needed']
            buttons_per_column = layout_info['buttons_per_column']
            category_button_width = layout_info['button_width']  # Get button width for this category
            
            # Create header spanning all columns for this category
            header = QLabel(f"📁 {cat_name}")
            header.setStyleSheet("font-weight: bold; font-size: 12px; padding: 5px;")
            main_grid.addWidget(header, 0, current_column, 1, columns_needed)
            
            # Create frame for subcategories (invisible frame, no border)
            subcat_frame = QFrame()
            subcat_frame.setFrameStyle(QFrame.NoFrame)  # Remove the black outline
            # Make frame expand to fill available height instead of minimum
            subcat_frame.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
            
            # Create grid for subcategories
            subcat_grid = QGridLayout(subcat_frame)
            subcat_grid.setHorizontalSpacing(subcat_spacing_h)
            subcat_grid.setVerticalSpacing(spacing_v)
            subcat_grid.setContentsMargins(5, 5, 5, 5)
            
            print(f"DEBUG: Found {len(subcategories)} subcategories for {cat_name}, using {columns_needed} columns")
            
            # Arrange subcategories in columns
            for i, (sub_name, sub_data) in enumerate(subcategories):
                print(f"DEBUG: Creating button {i} for subcategory: {sub_name}")
                
                # Calculate position: FILL FIRST COLUMN TO MAX CAPACITY FIRST
                # Use the calculated buttons_per_column from strategy, not max_buttons_per_column_height
                if i < buttons_per_column:
                    # First column - fill to strategy-calculated capacity
                    col = 0
                    row = i
                else:
                    # Subsequent columns - distribute remaining items
                    remaining_items = i - buttons_per_column
                    col = 1 + (remaining_items // buttons_per_column)
                    row = remaining_items % buttons_per_column
                
                # Ensure we don't exceed columns_needed
                col = min(col, columns_needed - 1)
                
                print(f"DEBUG: Button {i} → row {row}, col {col} (buttons_per_column: {buttons_per_column}, columns_needed: {columns_needed})")
                
                button = QPushButton(sub_name)
                button.setFixedHeight(button_height)
                button.setFixedWidth(int(category_button_width))  # Use category-specific button width
                button.clicked.connect(lambda checked, n=sub_name: self.assign_category_to_selected(n))
                
                # Get color from sub_data
                if isinstance(sub_data, str):
                    color = sub_data
                else:
                    color = sub_data.get('color', '#FFFFFF')
                
                button.setStyleSheet(f"""
                    QPushButton {{
                        background-color: transparent;
                        border: 2px solid {color};
                        border-radius: 4px;
                        padding: 5px;
                        text-align: left;
                    }}
                """)
                
                subcat_grid.addWidget(button, row, col)
                print(f"DEBUG: Added button '{sub_name}' at row {row}, col {col} (left-aligned)")
            
            # Add subcategory frame to main grid 
            main_grid.addWidget(subcat_frame, 1, current_column, 1, columns_needed)
            current_column += columns_needed

        # Add a vertical spacer at the bottom to push all content to the top
        main_grid.addItem(QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding), 2, 0, 1, current_column)

        # Add the main grid to a container widget
        container_widget = QWidget()
        container_widget.setLayout(main_grid)
        print(f"DEBUG: Created container widget with main_grid")
        
        if self.categorise_layout is not None:
            self.categorise_layout.addWidget(container_widget)
            print(f"DEBUG: Added container widget to categorise_layout")
            print(f"DEBUG: categorise_layout now has {self.categorise_layout.count()} items")
        else:
            print("DEBUG: Cannot add container - categorise_layout is None")

        # Debug info
        print(f"Layout info: {[(name, info['columns_needed']) for name, info in category_layout_info.items()]}")
        print("DEBUG: refresh_categorise_tab completed - using Qt Designer sizing")

    def lighten_color(self, color, percent):
        """Lighten a color by percent"""
        from PyQt5.QtGui import QColor
        color = QColor(color)
        h, s, l, a = color.getHsl()
        if h is not None and s is not None and l is not None and a is not None:
            l = min(100, l + percent)
            color.setHsl(h, s, l, a)
        return color.name()

    def darken_color(self, color, percent):
        """Darken a color by percent"""
        from PyQt5.QtGui import QColor
        color = QColor(color)
        h, s, l, a = color.getHsl()
        if h is not None and s is not None and l is not None and a is not None:
            l = max(0, l - percent)
            color.setHsl(h, s, l, a)
        return color.name()

    def has_unsaved_changes(self):
        """
        Check if there are any unsaved changes in full_df, categories, or accounts.
        Returns True if changes are detected, False otherwise.
        """
        try:
            # Check if we have original data to compare against
            if (self.original_full_df is None and 
                not self.original_categories and 
                not self.original_accounts):
                # No original data means no changes to track
                return False
            
            # Compare DataFrames
            if self.full_df is not None and self.original_full_df is not None:
                # Check if DataFrames have same shape
                if self.full_df.shape != self.original_full_df.shape:
                    return True
                # Check if content is different (using equals for efficiency)
                if not self.full_df.equals(self.original_full_df):
                    return True
            elif (self.full_df is None) != (self.original_full_df is None):
                # One is None, the other isn't
                return True
            
            # Compare categories (deep comparison)
            if self.categories != self.original_categories:
                return True
            
            # Compare accounts (list comparison)
            if self.accounts != self.original_accounts:
                return True
            
            return False
            
        except Exception as e:
            print(f"Error checking for unsaved changes: {e}")
            # On error, assume there might be changes to be safe
            return True
    
    def save_original_data_state(self):
        """
        Save the current state of full_df, categories, and accounts as the 'original' baseline.
        This should be called after opening a file or after saving.
        """
        try:
            # Deep copy DataFrame to avoid reference issues
            self.original_full_df = self.full_df.copy() if self.full_df is not None else None
            
            # Deep copy categories dictionary
            import copy
            self.original_categories = copy.deepcopy(self.categories)
            
            # Copy accounts list (shallow copy is sufficient for list of tuples)
            self.original_accounts = self.accounts.copy()
            
            print("✅ Original data state saved for change tracking")
            
        except Exception as e:
            print(f"Error saving original data state: {e}")

    def save_action(self):
        # Save full_df, categories structure, and accounts to a binary file
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Data",
            "",
            "Binary File (*.bin)"
        )
        if not file_path:
            return

        # Use in-memory categories instead of reading from file
        categories = self.categories

        # Prepare data to pickle
        data_to_save = {
            "full_df": self.full_df,
            "categories": categories,
            "accounts": self.accounts  # Add accounts data
        }

        try:
            with open(file_path, "wb") as f:
                pickle.dump(data_to_save, f)
            print(f"Saved to {file_path} (including {len(self.accounts)} accounts)")
            
            # Update original data state after successful save
            self.save_original_data_state()
            
        except Exception as e:
            print(f"Error saving file: {e}")

    def open_category_manager(self):
        # Pass in-memory categories to the CategoryEditor instead of reading from file
        editor = CategoryEditor(categories_data=self.categories, parent=self)
        
        # Show the dialog and check if user clicked OK/Save
        if editor.exec_() == QDialog.Accepted:
            # Update in-memory categories with changes from the editor
            self.categories = editor.get_categories()
            print(f"Updated in-memory categories with {len(self.categories)} categories")
        
        # Refresh UI components that depend on categories
        self.refresh_categorise_tab()
        
        # Check if we're currently in CSV association context and refresh appropriately
        if (hasattr(self.ui_dialog, 'selectBankCombo_2') and 
            self.ui_dialog.selectBankCombo_2.currentData() is not None and
            hasattr(self, 'selected_csv_path') and self.selected_csv_path):
            # We're in CSV association mode - refresh with associations and proper spacing
            selected_data = self.ui_dialog.selectBankCombo_2.currentData()
            
            # Extract bank_type_id and nickname from the selected data
            if isinstance(selected_data, tuple):
                # Extract bank_type_id from tuple (account_type, bank_type_id, nickname) or (account_type, bank_type_id)
                selected_bank_id = selected_data[1]
                # Extract nickname if available (for 3-tuple), otherwise use empty string
                nickname = selected_data[2] if len(selected_data) > 2 else ""
            else:
                selected_bank_id = selected_data
                nickname = ""
            
            existing_associations = self.get_existing_csv_associations_for_bank_type(selected_bank_id, nickname)
            self.populate_my_categories_list_with_associations(selected_bank_id, existing_associations)
            # Also refresh the native categories list
            self.populate_native_categories_list_with_remaining(selected_bank_id, existing_associations)
        else:
            # Standard context - use association method with empty associations for proper spacing
            existing_associations = {}  # Empty associations for standard context
            self.populate_my_categories_list_with_associations(None, existing_associations)

    def save_drag_drop_associations_to_categories(self):
        """Save drag-and-drop associations from myCategoriesList to the in-memory categories structure"""
        try:
            if not hasattr(self.ui_dialog, 'myCategoriesList'):
                return
            
            # Get all checkbox states from myCategoriesList
            checkbox_states = self.ui_dialog.myCategoriesList_2.get_checkbox_states()
            
            if not checkbox_states:
                print("No drag-and-drop associations to save")
                return
            
            # Get the current CSV bank type (if we're in the middle of CSV import)
            selected_bank_id = None
            if (hasattr(self.ui_dialog, 'selectBankCombo_2') and 
                self.ui_dialog.selectBankCombo_2.currentData() is not None):
                selected_bank_id = self.ui_dialog.selectBankCombo_2.currentData()
            
            if not selected_bank_id:
                print("No bank type selected - cannot save CSV associations")
                return
            
            # Count associations to save
            associations_to_save = {cat: checked for cat, checked in checkbox_states.items() if checked}
            if not associations_to_save:
                print("No categories are checked for association")
                return
            
            print(f"Saving {len(associations_to_save)} drag-and-drop associations for bank type {selected_bank_id}")
            
            # For each checked category, find the corresponding subcategory and add CSV mapping
            for category_name, is_checked in associations_to_save.items():
                subcategory_found = False
                
                # Search through existing categories to find the subcategory
                for cat_name, cat_data in self.categories.items():
                    subcategories = cat_data.get('subcategories', {})
                    
                    if category_name in subcategories:
                        sub_data = subcategories[category_name]
                        
                        # Convert old format to new format if necessary
                        if isinstance(sub_data, str):
                            # Old format: just a color string
                            subcategories[category_name] = {
                                'name': category_name,
                                'color': sub_data,
                                'csvMappings': {}
                            }
                            sub_data = subcategories[category_name]
                        
                        # Ensure csvMappings exists
                        if 'csvMappings' not in sub_data:
                            sub_data['csvMappings'] = {}
                        
                        # Add the CSV mapping for this bank type
                        if str(selected_bank_id) not in sub_data['csvMappings']:
                            sub_data['csvMappings'][str(selected_bank_id)] = []
                        
                        # Add the bank category to the mapping
                        # The category_name here is actually a bank category from the CSV
                        new_mapping = {
                            'category': category_name,
                            'forceAssociation': False
                        }
                        
                        # Check if this mapping already exists
                        existing_mappings = sub_data['csvMappings'][str(selected_bank_id)]
                        if not any(m.get('category') == category_name for m in existing_mappings):
                            existing_mappings.append(new_mapping)
                            print(f"Added CSV mapping: {category_name} -> {cat_name}.{category_name}")
                        
                        subcategory_found = True
                        break
                
                if not subcategory_found:
                    print(f"Warning: Could not find subcategory '{category_name}' to add CSV mapping")
            
            print("Drag-and-drop associations saved to in-memory categories")
            
        except Exception as e:
            print(f"Error saving drag-and-drop associations: {e}")
            import traceback
            traceback.print_exc()

    def open_action(self):
        # Check for unsaved changes before opening a new file
        if self.has_unsaved_changes():
            from PyQt5.QtWidgets import QMessageBox
            
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Warning)
            msg_box.setWindowTitle("Unsaved Changes")
            msg_box.setText("You have unsaved changes that will be lost.")
            msg_box.setInformativeText("Do you want to save your changes before opening a new file?")
            msg_box.setStandardButtons(QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
            msg_box.setDefaultButton(QMessageBox.Save)
            
            result = msg_box.exec_()
            
            if result == QMessageBox.Save:
                # User wants to save first
                self.save_action()
                # Check if save was successful by seeing if changes still exist
                if self.has_unsaved_changes():
                    # Save was cancelled or failed, don't proceed with open
                    return
            elif result == QMessageBox.Cancel:
                # User cancelled the operation
                return
            # If Discard was chosen, proceed with opening
        
        # Open a file dialog to select the save location and filename
        file_path, _ = QFileDialog.getOpenFileName(
            self,                          # Parent window
            "Open File",                   # Dialog title
            "",                            # Default directory (empty for current directory)
            "Binary File (*.bin)"  # File filter
        )

        if file_path:
            try:
                with open(file_path, "rb") as f:
                    data = pickle.load(f)
                self.full_df = data.get("full_df", None)
                self.categories = data.get("categories", {})
                self.accounts = data.get("accounts", [])  # Load accounts data (default to empty list if not found)
                
                # Reset categorization complete flag when new data is loaded
                self._categorization_complete_shown = False
                
                # Print information about loaded data
                if self.categories:
                    num_categories = len(self.categories)
                    num_subcategories = sum(len(cat.get('subcategories', {})) for cat in self.categories.values())
                    print(f"✅ Loaded {num_categories} categories with {num_subcategories} subcategories from file")
                else:
                    print("⚠️ No categories found in the loaded file")
                
                if self.accounts:
                    print(f"✅ Loaded {len(self.accounts)} existing accounts")
                    for bank_type_id, nickname in self.accounts:
                        bank_desc = self.get_bank_type_description(bank_type_id)
                        print(f"  - {nickname} ({bank_desc})")
                else:
                    print("ℹ️ No existing accounts found")
                
                # Update date range filters with the loaded data
                self.update_date_range()
                
                self.refresh_categorise_tab()
                # Refresh the categories list after opening a file - use association method for proper spacing
                existing_associations = {}  # Empty associations after file open
                self.populate_my_categories_list_with_associations(None, existing_associations)
                
                # Refresh CSV import setup to include loaded accounts
                self.setup_csv_import()
                
                # Refresh bank accounts combo to include loaded accounts
                self.setup_bank_accounts_combo()
                
                show_dataframe_in_table(self.full_df, self.ui_dialog.mainTable_2, mode="highlight_negative", enable_sorting=True, categories=self.categories, main_window=self)
                
                # Update filtered_df to match full_df initially
                self.filtered_df = self.full_df.copy() if self.full_df is not None else None
                print(f"DEBUG: open_action - filtered_df set, shape: {self.filtered_df.shape if self.filtered_df is not None else 'None'}")
                
                # Update counterPartyTable with first uncategorized transaction
                if self.filtered_df is not None and not self.filtered_df.empty:
                    print("DEBUG: About to call update_counter_party_table from open_action")
                    self.update_counter_party_table()
                    print("✅ File loaded - MainTable and CounterPartyTable updated")
                else:
                    print("DEBUG: Skipping update_counter_party_table - filtered_df is None or empty")
                
                # Update the timeline progress bar after loading data
                self.update_timeline_progress_bar()
                
                # Save the current state as the 'original' baseline for change tracking
                self.save_original_data_state()
                
                # Switch to filter tab after successful file loading
                self.switch_to_tab('filter_tab')
                print("✅ File loaded successfully - switched to filter tab")
                
            except Exception as e:
                print(f"Error opening file: {e}")

    def export_categories_action(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Categories", "", "Binary File (*.cat)"
        )
        if not file_path:
            return
        try:
            with open(file_path, "wb") as f:
                pickle.dump(self.categories, f)
            print(f"Categories exported to {file_path}")
        except Exception as e:
            print(f"Error exporting categories: {e}")

    def import_categories_action(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Categories", "", "Binary File (*.cat)"
        )
        if not file_path:
            return
        try:
            with open(file_path, "rb") as f:
                self.categories = pickle.load(f)
            print(f"Categories imported from {file_path}")
            
            # Invalidate cache since categories have been modified
            self.invalidate_categories_cache()
            
            # Always refresh the categorise tab (categoriesWidgetArea_2) as it's independent of CSV workflow
            self.refresh_categorise_tab()
            
            # Only refresh myCategoriesList_2 if we're currently in CSV import workflow
            # Check if we have both a bank type selected AND we're in CSV import context
            if (hasattr(self.ui_dialog, 'selectBankCombo_2') and 
                self.ui_dialog.selectBankCombo_2.currentData() is not None and
                hasattr(self, 'selected_csv_path') and self.selected_csv_path):
                # We're actively in CSV association mode - refresh the lists with current bank type
                print("Currently in CSV import workflow - refreshing association lists")
                selected_data = self.ui_dialog.selectBankCombo_2.currentData()
                
                # Extract bank_type_id and nickname from the selected data
                if isinstance(selected_data, tuple):
                    # Extract bank_type_id from tuple (account_type, bank_type_id, nickname) or (account_type, bank_type_id)
                    selected_bank_id = selected_data[1]
                    # Extract nickname if available (for 3-tuple), otherwise use empty string
                    nickname = selected_data[2] if len(selected_data) > 2 else ""
                else:
                    selected_bank_id = selected_data
                    nickname = ""
                
                existing_associations = self.get_existing_csv_associations_for_bank_type(selected_bank_id, nickname)
                self.populate_my_categories_list_with_associations(selected_bank_id, existing_associations)
                # Also refresh the native categories list only if we have a CSV file
                self.populate_native_categories_list_with_remaining(selected_bank_id, existing_associations)
            else:
                # Not in CSV import workflow - don't populate myCategoriesList_2
                # It will be populated when/if user enters CSV import workflow later
                print("Not in CSV import workflow - skipping myCategoriesList_2 population")
                
        except Exception as e:
            print(f"Error importing categories: {e}")

    def show_dataframe(self, df):
        """Show DataFrame and keep a reference for filtering"""
        print(f"DEBUG: show_dataframe called with df shape: {df.shape if df is not None else 'None'}")
        self.full_df = df
        
        # Reset categorization complete flag when new data is loaded
        self._categorization_complete_shown = False
        
        show_dataframe_in_table(df, self.ui_dialog.mainTable_2, mode="highlight_negative", enable_sorting=True, categories=self.categories, main_window=self)
        
        # Ensure mainTable selection signal is connected for changeCategoryButton
        self.ensure_main_table_selection_signal_connected()
        
        # Initialize filtered_df and update counterPartyTable
        self.filtered_df = df.copy() if df is not None else None
        print(f"DEBUG: filtered_df set, shape: {self.filtered_df.shape if self.filtered_df is not None else 'None'}")
        
        if self.filtered_df is not None and not self.filtered_df.empty:
            print("DEBUG: About to call update_counter_party_table from show_dataframe")
            self.update_counter_party_table()
        else:
            print("DEBUG: Skipping update_counter_party_table - filtered_df is None or empty")
        
        # Update the timeline progress bar
        self.update_timeline_progress_bar()

    def on_filter_changed(self):
        """Apply all filters (date and keyword)"""
        print("DEBUG: Filter changed!")  # Debug print
        if self.full_df is None:
            print("DEBUG: full_df is None, returning early")
            return

        print(f"DEBUG: full_df has {len(self.full_df)} rows")
        df = self.full_df.copy()
        # Date filter
        from_date = pd.to_datetime(self.ui_dialog.dateEditFrom_2.date().toPyDate())
        to_date = pd.to_datetime(self.ui_dialog.dateEditTo_2.date().toPyDate())
        if "Date" in df.columns:
            df = df[(df["Date"] >= from_date) & (df["Date"] <= to_date)]

        # Counter Party filter (keywordInput)
        counter_party_keyword = self.get_plain_text_value(self.ui_dialog.keywordInput_2).strip()
        if counter_party_keyword and "Counter Party" in df.columns:
            df = df[df["Counter Party"].str.contains(counter_party_keyword, case=False, na=False)]

        # Description filter (descriptionInput)
        if hasattr(self.ui_dialog, 'descriptionInput_2'):
            description_keyword = self.get_plain_text_value(self.ui_dialog.descriptionInput_2).strip()
            if description_keyword and "Description" in df.columns:
                df = df[df["Description"].str.contains(description_keyword, case=False, na=False)]

        # Account filter (bankAccountsCombo)
        if hasattr(self.ui_dialog, 'bankAccountsCombo_2'):
            selected_account = self.ui_dialog.bankAccountsCombo_2.currentData()
            if selected_account and selected_account != "all" and "statement_nickname" in df.columns:
                print(f"DEBUG: Filtering by account: {selected_account}")
                df = df[df["statement_nickname"] == selected_account]
                print(f"DEBUG: After account filter, df has {len(df)} rows")

        print(f"DEBUG: After filtering, df has {len(df)} rows")
        self.filtered_df = df  # Store the filtered DataFrame
        
        # Reset uncategorized navigation index when filters change
        self.current_uncategorized_index = 0
        
        show_dataframe_in_table(df, self.ui_dialog.mainTable_2, mode="highlight_negative", enable_sorting=True, categories=self.categories, main_window=self)
        
        # Ensure mainTable selection signal is connected for changeCategoryButton
        self.ensure_main_table_selection_signal_connected()
        
        print("DEBUG: About to call update_counter_party_table from on_filter_changed")
        self.update_counter_party_table()  # <-- Add this line
        
        # Update navigation buttons after filter changes
        self.update_row_navigation_buttons()
        
        # Update row navigation button states
        self.update_row_navigation_buttons()
        
        # Update the timeline progress bar when filters change
        self.update_timeline_progress_bar()

    def update_counter_party_table(self):
        """Update counterPartyTable based on the first uncategorized row of filtered_df."""
        print(f"DEBUG: update_counter_party_table called")
        
        # Don't update counterPartyTable when in change category mode
        # In change category mode, counterPartyTable should show all selected rows
        if self.change_category_mode:
            print("DEBUG: In change category mode - skipping counter party table update")
            return
        
        print(f"DEBUG: filtered_df is None: {self.filtered_df is None}")
        if self.filtered_df is not None:
            print(f"DEBUG: filtered_df.empty: {self.filtered_df.empty}")
            print(f"DEBUG: filtered_df shape: {self.filtered_df.shape}")
        
        if self.filtered_df is None or self.filtered_df.empty:
            print("DEBUG: Creating empty DataFrame for counterPartyTable")
            # Create empty DataFrame with standard columns if filtered_df is empty/None
            standard_columns = ['ID', 'Date', 'Counter Party', 'Description', 'Amount', 'My Cat', 'Bank Category']
            if self.filtered_df is not None and not self.filtered_df.empty:
                columns = self.filtered_df.columns
            elif self.full_df is not None and not self.full_df.empty:
                columns = self.full_df.columns
            else:
                columns = standard_columns
                
            self.selected_df = pd.DataFrame(columns=columns)
            show_dataframe_in_table(self.selected_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
            # Ensure selection signal is connected after table gets data
            self.ensure_counter_party_selection_signal_connected()
            return

        # Check if required columns exist
        if 'My Cat' not in self.filtered_df.columns:
            print("ERROR: 'My Cat' column not found in filtered_df")
            return
        if 'Counter Party' not in self.filtered_df.columns:
            print("ERROR: 'Counter Party' column not found in filtered_df")
            return

        # Find the first uncategorized row (empty "My Cat" field)
        uncategorized_mask = (self.filtered_df['My Cat'].isna()) | (self.filtered_df['My Cat'] == '')
        uncategorized_rows = self.filtered_df[uncategorized_mask]
        
        print(f"DEBUG: Found {len(uncategorized_rows)} uncategorized rows out of {len(self.filtered_df)} total")
        
        if uncategorized_rows.empty:
            # Only show completion logic when NOT in change category mode
            if not self.change_category_mode:
                # All transactions are categorized - show message and empty table
                print("✅ All transactions have been assigned to categories!")
                
                # Create empty DataFrame with same columns for display
                empty_df = pd.DataFrame(columns=self.filtered_df.columns)
                self.selected_df = empty_df
                show_dataframe_in_table(empty_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
                
                # Ensure selection signal is connected
                self.ensure_counter_party_selection_signal_connected()
                
                # Show a message to the user (but only once per session)
                if not self._categorization_complete_shown:
                    from PyQt5.QtWidgets import QMessageBox
                    QMessageBox.information(self, "Categorization Complete", 
                                           "🎉 All transactions have been assigned to categories!\n\nGreat job!")
                    self._categorization_complete_shown = True
                return
            else:
                # In change category mode, just show empty table without completion message
                empty_df = pd.DataFrame(columns=self.filtered_df.columns)
                self.selected_df = empty_df
                show_dataframe_in_table(empty_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
                self.ensure_counter_party_selection_signal_connected()
                return
        else:
            # Use the first uncategorized row's counter party
            counter_party_value = uncategorized_rows.iloc[0]["Counter Party"]
            print(f"Found uncategorized transaction with Counter Party: {counter_party_value}")
            
            # Skip rows with NaN/null Counter Party values
            if pd.isna(counter_party_value):
                print("WARNING: First uncategorized row has NaN Counter Party, looking for next valid one...")
                # Find the first uncategorized row that has a valid Counter Party
                valid_counter_party_found = False
                for idx, (_, row) in enumerate(uncategorized_rows.iterrows()):
                    row_counter_party = row["Counter Party"]
                    if pd.notna(row_counter_party) and str(row_counter_party).strip():
                        counter_party_value = row_counter_party
                        print(f"Found valid Counter Party at uncategorized row {idx + 1}: {counter_party_value}")
                        valid_counter_party_found = True
                        break
                
                if not valid_counter_party_found:
                    print("WARNING: No uncategorized rows with valid Counter Party found, using first row of filtered_df")
                    counter_party_value = self.filtered_df.iloc[0]["Counter Party"]
                    # If even the first row has NaN, we'll create an empty DataFrame
                    if pd.isna(counter_party_value):
                        print("ERROR: No valid Counter Party values found in dataset")
                        self.selected_df = pd.DataFrame(columns=self.filtered_df.columns)
                        show_dataframe_in_table(self.selected_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
                        self.ensure_counter_party_selection_signal_connected()
                        return

        # Filter all rows with the same "Counter Party"
        # Handle NaN values properly
        if pd.isna(counter_party_value):
            # If counter_party_value is NaN, filter for rows where Counter Party is also NaN
            self.selected_df = self.filtered_df[self.filtered_df["Counter Party"].isna()].copy()
        else:
            # Normal filtering for non-NaN values
            self.selected_df = self.filtered_df[self.filtered_df["Counter Party"] == counter_party_value].copy()
        
        print(f"DEBUG: selected_df has {len(self.selected_df)} rows for Counter Party: {counter_party_value}")

        # Show in counterPartyTable
        print(f"DEBUG: About to call show_dataframe_in_table for counterPartyTable with {len(self.selected_df)} rows")
        show_dataframe_in_table(self.selected_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
        print(f"DEBUG: Finished calling show_dataframe_in_table for counterPartyTable")
        
        # IMPORTANT: Always reconnect the signal after setModel() is called
        # because setModel() creates a new selection model
        self.ensure_counter_party_selection_signal_connected()
        
        # Handle row selection based on checkBoxAllCounterParty state
        self.handle_counter_party_table_selection()
        
        # Update navigation button states now that data is loaded
        self.update_row_navigation_buttons()

    def assign_category_to_selected(self, category_name):
        """
        Assign the category_name to 'My Cat' field for all selected rows in counterPartyTable.
        Update full_df, filtered_df, and selected_df.
        Auto-navigate to next uncategorized transaction if all current ones are categorized.
        Auto-select next uncategorized row in counterPartyTable.
        """
        # Get selected indexes in counterPartyTable
        selected_indexes = self.ui_dialog.counterPartyTable_2.selectionModel().selectedRows()  # type: ignore
        if not selected_indexes:
            print("No rows selected in counterPartyTable.")
            return

        # Get the IDs from selected rows to handle sorted tables correctly
        model = self.ui_dialog.counterPartyTable_2.model()
        selected_ids = []
        for index in selected_indexes:
            # Get the ID from the table model (assuming ID is in first column)
            id_index = model.index(index.row(), 0)  # type: ignore  # ID should be in column 0
            id_value = model.data(id_index)  # type: ignore
            if id_value is not None:
                selected_ids.append(id_value)
        
        if not selected_ids:
            print("No valid IDs found for selected rows.")
            return

        # Update 'My Cat' in all DataFrames for matching IDs
        for df in [self.full_df, self.filtered_df, self.selected_df]:
            if df is not None and "ID" in df.columns:
                df.loc[df["ID"].isin(selected_ids), "My Cat"] = category_name

        print(f"Assigned category '{category_name}' to {len(selected_ids)} transaction(s)")

        # Update the timeline progress bar after category assignment
        self.update_timeline_progress_bar()

        # Always refresh counterPartyTable (the one user is working with)
        show_dataframe_in_table(self.selected_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
        
        # Ensure selection signal is connected after table refresh
        self.ensure_counter_party_selection_signal_connected()
        
        # If in change category mode, also refresh mainTable for immediate visual feedback
        if hasattr(self, 'change_category_mode') and self.change_category_mode:
            print("Refreshing mainTable with updated categories in change category mode")
            show_dataframe_in_table(self.filtered_df, self.ui_dialog.mainTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
            
            # Restore selection in mainTable after refresh
            QTimer.singleShot(50, self.restore_main_table_selection_in_change_mode)
        
        # Check if all transactions in counterPartyTable are now categorized
        if self.are_all_counter_party_transactions_categorized():
            print("All transactions in counter party table are now categorized - moving to next uncategorized transaction")
            # Automatically navigate to next uncategorized transaction
            self.go_to_next_uncategorized_row()
        else:
            # Select the next uncategorized row in counterPartyTable using checkbox-aware logic
            self.handle_counter_party_table_selection()

    def are_all_counter_party_transactions_categorized(self):
        """Check if all transactions in the current counterPartyTable are categorized"""
        try:
            if self.selected_df is None or self.selected_df.empty:
                return True
            
            # Check if all rows have non-empty 'My Cat' values
            uncategorized_mask = (self.selected_df['My Cat'].isna()) | (self.selected_df['My Cat'] == '')
            uncategorized_count = uncategorized_mask.sum()
            
            print(f"Counter party table: {len(self.selected_df)} total, {uncategorized_count} uncategorized")
            return uncategorized_count == 0
            
        except Exception as e:
            print(f"Error checking counter party categorization status: {e}")
            return False

    def select_next_uncategorized_in_counter_party_table(self):
        """Select the next uncategorized row in counterPartyTable"""
        try:
            if self.selected_df is None or self.selected_df.empty:
                return
            
            # Find uncategorized rows in counterPartyTable
            uncategorized_mask = (self.selected_df['My Cat'].isna()) | (self.selected_df['My Cat'] == '')
            uncategorized_indices = self.selected_df.index[uncategorized_mask].tolist()
            
            if not uncategorized_indices:
                print("No uncategorized rows left in counter party table")
                return
            
            # Get the first uncategorized row (in DataFrame index terms)
            first_uncategorized_df_index = uncategorized_indices[0]
            
            # Convert DataFrame index to table row index
            # Since selected_df may be a subset, we need to find the position in the displayed table
            table_row_index = self.selected_df.index.get_loc(first_uncategorized_df_index)
            
            # Select the row in the counterPartyTable
            selection_model = self.ui_dialog.counterPartyTable_2.selectionModel()
            model = self.ui_dialog.counterPartyTable_2.model()
            
            # Ensure table_row_index is an integer
            if model and isinstance(table_row_index, int):
                # Clear current selection
                if selection_model:
                    selection_model.clearSelection()
                    
                    # Select the entire row directly using the view's selectRow
                    self.ui_dialog.counterPartyTable_2.selectRow(int(table_row_index))
                    
                    # Scroll to make the selection visible
                    row_index = model.index(int(table_row_index), 0)
                    self.ui_dialog.counterPartyTable_2.scrollTo(row_index)
                
                print(f"Auto-selected next uncategorized row {table_row_index} in counter party table")
            
        except Exception as e:
            print(f"Error selecting next uncategorized row in counter party table: {e}")

    def setup_csv_import(self):
        """Setup CSV import functionality - populate the bank selection comboBox with existing accounts and new options"""
        try:
            # Clear any existing items
            self.ui_dialog.selectBankCombo_2.clear()
            
            # First, add existing accounts if any
            if self.accounts:
                print(f"Adding {len(self.accounts)} existing accounts to combo box")
                for bank_type_id, nickname in self.accounts:
                    bank_desc = self.get_bank_type_description(bank_type_id)
                    display_text = f"{nickname.upper()} ({bank_desc})"
                    # Use tuple (bank_type_id, nickname) as data to distinguish from new accounts
                    self.ui_dialog.selectBankCombo_2.addItem(display_text, ('existing', bank_type_id, nickname))
                
                # Add separator line
                self.ui_dialog.selectBankCombo_2.insertSeparator(self.ui_dialog.selectBankCombo_2.count())
            
            # Add new account options from CSV_TYPE_MAPPING
            for bank_id, bank_info in CSV_TYPE_MAPPING.items():
                description = bank_info.get('description', 'Unknown Bank')
                display_text = f"NEW {description}"
                # Use tuple ('new', bank_id) as data for new accounts
                self.ui_dialog.selectBankCombo_2.addItem(display_text, ('new', bank_id))
            
            # Connect bank selection change to handle account selection
            self.ui_dialog.selectBankCombo_2.currentIndexChanged.connect(self.on_account_selected)
            
            # Setup nickname input field change handler
            if hasattr(self.ui_dialog, 'statementNicknameInput_2'):
                self.ui_dialog.statementNicknameInput_2.textChanged.connect(self.on_nickname_changed)
        except Exception as e:
            print(f"Error setting up CSV import: {e}")

    def setup_bank_accounts_combo(self):
        """Setup bank accounts combo box for filtering the main table by account"""
        try:
            if not hasattr(self.ui_dialog, 'bankAccountsCombo_2'):
                print("bankAccountsCombo_2 not found in UI")
                return
            
            # Clear any existing items
            self.ui_dialog.bankAccountsCombo_2.clear()
            
            # Add "All" as default option
            self.ui_dialog.bankAccountsCombo_2.addItem("All", "all")
            
            # Add existing accounts if any
            if self.accounts:
                print(f"Adding {len(self.accounts)} accounts to bankAccountsCombo_2")
                for bank_type_id, nickname in self.accounts:
                    bank_desc = self.get_bank_type_description(bank_type_id)
                    display_text = f"{nickname} ({bank_desc})"
                    # Store the nickname as the data for filtering
                    self.ui_dialog.bankAccountsCombo_2.addItem(display_text, nickname)
            
            # Set "All" as default selection
            self.ui_dialog.bankAccountsCombo_2.setCurrentIndex(0)
            
            # Connect change event to filter function
            self.ui_dialog.bankAccountsCombo_2.currentTextChanged.connect(self.on_filter_changed)
            
            print(f"Bank accounts combo populated with {self.ui_dialog.bankAccountsCombo_2.count()} items")
            
        except Exception as e:
            print(f"Error setting up bank accounts combo: {e}")

    def on_account_selected(self):
        """Handle account selection change - manage nickname input and category lists"""
        try:
            selected_data = self.ui_dialog.selectBankCombo_2.currentData()
            
            if selected_data is None:
                # Clear everything if no selection
                self.ui_dialog.nativeCategoriesList_2.clear()
                self.ui_dialog.myCategoriesList_2.clear()
                if hasattr(self.ui_dialog, 'statementNicknameInput_2'):
                    self.ui_dialog.statementNicknameInput_2.setEnabled(True)
                    self.ui_dialog.statementNicknameInput_2.clear()
                self.update_import_button_state()
                return
            
            account_type = selected_data[0]  # 'existing' or 'new'
            
            if account_type == 'existing':
                # Existing account selected
                _, bank_type_id, nickname = selected_data
                print(f"Existing account selected: {nickname} (Bank type: {bank_type_id})")
                
                # Disable nickname input and fill with existing nickname
                if hasattr(self.ui_dialog, 'statementNicknameInput_2'):
                    self.ui_dialog.statementNicknameInput_2.setEnabled(False)
                    self.ui_dialog.statementNicknameInput_2.setPlainText(nickname)
                
                # Use the existing bank_type_id for category lists
                self.populate_category_lists_for_bank_type(bank_type_id, nickname)
                
            elif account_type == 'new':
                # New account selected
                _, bank_type_id = selected_data
                print(f"New account selected for bank type: {bank_type_id}")
                
                # Enable nickname input and clear it
                if hasattr(self.ui_dialog, 'statementNicknameInput_2'):
                    self.ui_dialog.statementNicknameInput_2.setEnabled(True)
                    self.ui_dialog.statementNicknameInput_2.clear()
                
                # Use the selected bank_type_id for category lists
                self.populate_category_lists_for_bank_type(bank_type_id, None)
            
            # Update import button state
            self.update_import_button_state()
                
        except Exception as e:
            print(f"Error handling account selection: {e}")
            traceback.print_exc()

    def populate_category_lists_for_bank_type(self, bank_type_id, nickname=None):
        """Populate category lists based on existing associations for the given bank type"""
        try:
            print(f"Populating category lists for bank type: {bank_type_id}")
            
            # Debug: Print some category structure info
            print(f"DEBUG: Total categories in memory: {len(self.categories)}")
            
            # Get existing associations for this bank type from in-memory categories
            existing_associations = self.get_existing_csv_associations_for_bank_type(bank_type_id, nickname)
            
            # Populate myCategoriesList with subcategories that have associations for this bank type
            self.populate_my_categories_list_with_associations(bank_type_id, existing_associations)
            
            # If we have a CSV file selected, populate nativeCategoriesList with unassociated bank categories
            if hasattr(self, 'selected_csv_path') and self.selected_csv_path:
                self.populate_native_categories_list_with_remaining(bank_type_id, existing_associations)
                
                # NOTE: Page_3 unlock moved to prepare_csv_for_category_association() 
                # after CSV validation succeeds - no premature unlock here
            else:
                # Clear native list if no CSV selected yet
                self.ui_dialog.nativeCategoriesList_2.clear()

        except Exception as e:
            print(f"Error populating category lists: {e}")
            traceback.print_exc()

    def on_nickname_changed(self):
        """Handle nickname input changes to update import button state"""
        self.update_import_button_state()

    def update_import_button_state(self):
        """Enable/disable import button based on current selection and nickname input"""
        try:
            if not hasattr(self.ui_dialog, 'import_csv_button'):
                return  # Button doesn't exist
            
            selected_data = self.ui_dialog.selectBankCombo_2.currentData()
            
            if selected_data is None:
                # No account selected
                self.ui_dialog.import_csv_button_2.setEnabled(False)
                return
            
            account_type = selected_data[0]
            
            if account_type == 'existing':
                # Existing account - always enable button
                self.ui_dialog.import_csv_button_2.setEnabled(True)
                print("Import button enabled (existing account)")
                
            elif account_type == 'new':
                # New account - check if nickname is filled
                if hasattr(self.ui_dialog, 'statementNicknameInput_2'):
                    nickname_text = self.ui_dialog.statementNicknameInput_2.toPlainText().strip()
                    if nickname_text:
                        self.ui_dialog.import_csv_button_2.setEnabled(True)
                        print("Import button enabled (new account with nickname)")
                    else:
                        self.ui_dialog.import_csv_button_2.setEnabled(False)
                        print("Import button disabled (new account without nickname)")
                else:
                    # No nickname input field - enable anyway
                    self.ui_dialog.import_csv_button_2.setEnabled(True)
            else:
                self.ui_dialog.import_csv_button_2.setEnabled(False)

        except Exception as e:
            print(f"Error updating import button state: {e}")

    def on_bank_type_selected(self):
        """Compatibility method - redirect to on_account_selected"""
        # This method is kept for compatibility with existing code that calls it
        self.on_account_selected()

    def get_existing_csv_associations_for_bank_type(self, bank_type_id, nickname=None):
        """Get all existing CSV associations for the specified bank type and nickname combination from in-memory categories
        
        Args:
            bank_type_id: The bank type ID 
            nickname: The account nickname (optional for backward compatibility)
        """
        associations = {}
        
        try:
            # Create the key for CSV mappings - use bank_type + nickname combination
            if nickname:
                csv_key = f"{bank_type_id}_{nickname}"
                print(f"DEBUG: Looking for associations for bank_type_id: {bank_type_id}, nickname: '{nickname}' (key: {csv_key})")
            else:
                # Backward compatibility - use just bank_type_id
                csv_key = str(bank_type_id)
                print(f"DEBUG: Looking for associations for bank_type_id: {bank_type_id} (legacy key format)")
            
            for cat_name, cat_data in self.categories.items():
                subcategories = cat_data.get('subcategories', {})
                
                for sub_name, sub_data in subcategories.items():
                    # Skip old format subcategories (just color strings)
                    if isinstance(sub_data, str):
                        continue
                    
                    # Check if this subcategory has CSV mappings for our bank type + nickname
                    csv_mappings = sub_data.get('csvMappings', {})
                    
                    # Try to find mappings for the specific key
                    bank_mappings = csv_mappings.get(csv_key)
                    
                    if bank_mappings:
                        # Store the association info
                        associations[sub_name] = {
                            'category_name': cat_name,
                            'subcategory_data': sub_data,
                            'bank_categories': bank_mappings,
                            'csv_key': csv_key  # Store the key used for reference
                        }
                        print(f"DEBUG: Added association for {sub_name}: {len(bank_mappings)} mappings (key: {csv_key})")
            
            print(f"Found {len(associations)} existing associations for bank type {bank_type_id}" + (f", nickname '{nickname}'" if nickname else ""))
            return associations
            
        except Exception as e:
            print(f"Error getting existing CSV associations: {e}")
            traceback.print_exc()
            return {}

    def populate_my_categories_list_with_associations(self, bank_type_id, existing_associations):
        """Populate myCategoriesList with your actual subcategories, showing which ones have associations"""
        try:
            # Clear the list first
            self.ui_dialog.myCategoriesList_2.clear()
            
            if not self.categories or all(not cat.get('subcategories', {}) for cat in self.categories.values()):
                self.safe_add_list_item(self.ui_dialog.myCategoriesList_2, "No categories loaded - open a .bin file to load categories")
                return
            
            # Get set of subcategories that have existing associations for this bank type
            associated_subcategories = set(existing_associations.keys()) if existing_associations else set()
            
            # Add categories and their subcategories from in-memory data
            for cat_index, (cat_name, cat_data) in enumerate(self.categories.items()):
                # Add empty line before each category (except the first one)
                if cat_index > 0:
                    self.safe_add_list_item(self.ui_dialog.myCategoriesList_2, "")  # Spacer
                
                # Add category as a header (display-only)
                self.safe_add_list_item(self.ui_dialog.myCategoriesList_2, f"📁 {cat_name}", is_header=True)
                
                # Add all subcategories under this category
                subcategories = cat_data.get('subcategories', {})
                
                for sub_index, (sub_name, sub_data) in enumerate(subcategories.items()):
                    # Add empty line before each subcategory (except the first one in each category)
                    if sub_index > 0:
                        self.safe_add_list_item(self.ui_dialog.myCategoriesList_2, "")  # Spacer
                    
                    # Check if this subcategory has associations for the current bank type
                    has_associations = sub_name in associated_subcategories
                    
                    if has_associations:
                        # This subcategory has associations - show subcategory name (no checkbox, NOT draggable)
                        self.safe_add_list_item(self.ui_dialog.myCategoriesList_2, sub_name)

                        # Show each associated bank category with checkbox
                        bank_categories = existing_associations[sub_name]['bank_categories']
                        for mapping in bank_categories:
                            bank_category = mapping.get('category', '')
                            force_association = mapping.get('forceAssociation', False)
                            
                            # Add the bank category with checkbox showing forceAssociation state
                            self.safe_add_list_item(
                                self.ui_dialog.myCategoriesList_2,
                                bank_category,
                                has_checkbox=True,
                                is_checked=force_association
                            )
                    else:
                        # This subcategory has no associations - show as drop target (no checkbox, NOT draggable)
                        self.safe_add_list_item(self.ui_dialog.myCategoriesList_2, sub_name)

            print(f"Populated myCategoriesList with category structure - {len(associated_subcategories)} subcategories have associations")
            
        except Exception as e:
            print(f"Error populating myCategoriesList with associations: {e}")
            traceback.print_exc()

    def populate_native_categories_list_with_remaining(self, bank_type_id, existing_associations):
        """Populate nativeCategoriesList with bank categories that are NOT yet associated"""
        try:
            # Clear the list first
            self.ui_dialog.nativeCategoriesList_2.clear()

            # Get all bank categories from the CSV file
            all_bank_categories = self.extract_categories_from_csv(self.selected_csv_path, bank_type_id)
            
            if not all_bank_categories:
                self.safe_add_list_item(self.ui_dialog.nativeCategoriesList_2, "No categories found in CSV", is_draggable=True)
                return
            
            # Get set of already associated bank categories
            associated_bank_categories = set()
            for association_data in existing_associations.values():
                for mapping in association_data['bank_categories']:
                    associated_bank_categories.add(mapping.get('category', ''))
            
            # Add only the unassociated bank categories to nativeCategoriesList
            remaining_categories = all_bank_categories - associated_bank_categories
            
            if not remaining_categories:
                self.safe_add_list_item(self.ui_dialog.nativeCategoriesList_2, "All categories already associated")
            else:
                for category in sorted(remaining_categories):
                    self.safe_add_list_item(self.ui_dialog.nativeCategoriesList_2, category, is_draggable=True)

            print(f"Populated nativeCategoriesList with {len(remaining_categories)} unassociated categories")
            
        except Exception as e:
            print(f"Error populating nativeCategoriesList: {e}")
    
    def select_csv_file(self):
        """Open file dialog to select CSV file and show page_2"""
        try:
            # Open file dialog for CSV files
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Select CSV File",
                "",  # Default directory
                "CSV files (*.csv);;All files (*.*)"
            )
            
            if file_path:
                # Store the selected file path
                self.selected_csv_path = file_path
                print(f"Selected CSV file: {file_path}")
                
                # Update the displayFilePath label with filename and parent folder
                self.update_file_path_display(file_path)
                
                # Unlock page_2 since user has selected a CSV file
                self.unlock_next_page()
                
                # Switch to page_2 of the stackedWidget
                self.ui_dialog.stackedWidget_2.setCurrentIndex(1)  # page_2 is index 1
                
                # If a bank type is already selected, update the lists
                if self.ui_dialog.selectBankCombo_2.currentData() is not None:
                    self.on_bank_type_selected()
                
        except Exception as e:
            print(f"Error selecting CSV file: {e}")

    def update_file_path_display(self, file_path):
        """Update the displayFilePath label with filename and parent folder"""
        try:
            if hasattr(self.ui_dialog, 'displayFilePath_2'):
                import os
                
                # Get the filename
                filename = os.path.basename(file_path)
                
                # Get the parent folder name
                parent_folder = os.path.basename(os.path.dirname(file_path))
                
                # Create display text: "parent_folder/filename"
                display_text = f"{parent_folder}/{filename}"
                
                # Update the label
                self.ui_dialog.displayFilePath_2.setText(display_text)
                print(f"Updated file path display: {display_text}")
            else:
                print("displayFilePath label not found in UI")
                
        except Exception as e:
            print(f"Error updating file path display: {e}")

    def clear_file_path_display(self):
        """Clear the displayFilePath label"""
        try:
            if hasattr(self.ui_dialog, 'displayFilePath_2'):
                self.ui_dialog.displayFilePath_2.setText("")
                print("Cleared file path display")
            else:
                print("displayFilePath_2 label not found in UI")

        except Exception as e:
            print(f"Error clearing file path display: {e}")

    def get_bank_type_description(self, bank_type_id):
        """Get the bank type description from bank_type_id"""
        try:
            return CSV_TYPE_MAPPING.get(bank_type_id, {}).get('description', f'Unknown Bank ({bank_type_id})')
        except Exception as e:
            print(f"Error getting bank type description: {e}")
            return f'Unknown Bank ({bank_type_id})'

    def prepare_dataframe_for_display(self, df):
        """Prepare DataFrame for display by converting bank_type_id to description"""
        try:
            if df is None or df.empty:
                return df
            
            # Create a copy to avoid modifying the original
            display_df = df.copy()
            
            # Convert bank_type_id to bank_type_description for display
            if 'bank_type_id' in display_df.columns:
                display_df['Bank Type'] = display_df['bank_type_id'].apply(self.get_bank_type_description)
                # Remove the original bank_type_id column from display
                display_df = display_df.drop('bank_type_id', axis=1)
            
            # Rename statement_nickname to Account Nickname for display
            if 'statement_nickname' in display_df.columns:
                display_df = display_df.rename(columns={'statement_nickname': 'Account Nickname'})
            
            return display_df
            
        except Exception as e:
            print(f"Error preparing DataFrame for display: {e}")
            return df  # Return original on error

    # Helper methods for navigation (useful for testing/debugging)
    def go_to_page_1(self):
        """Navigate to first page (select CSV)"""
        self.ui_dialog.stackedWidget_2.setCurrentIndex(0)
        print("Navigated to page 1 (CSV selection)")
    
    def go_to_page_2(self):
        """Navigate to second page (bank selection)"""
        self.ui_dialog.stackedWidget_2.setCurrentIndex(1)
        print("Navigated to page 2 (bank selection)")
    
    def go_to_page_3(self):
        """Navigate to third page (drag-drop lists)"""
        self.ui_dialog.stackedWidget_2.setCurrentIndex(2)
        print("Navigated to page 3 (drag-drop)")
    
    def get_current_page_info(self):
        """Print current page information"""
        current_index = self.ui_dialog.stackedWidget_2.currentIndex()
        total_pages = self.ui_dialog.stackedWidget_2.count()
        print(f"Current page: {current_index + 1} of {total_pages} (max unlocked: {self.max_unlocked_page + 1})")
        print(f"Selected CSV: {getattr(self, 'selected_csv_path', 'None')}")
        if hasattr(self.ui_dialog, 'selectBankCombo_2'):
            current_bank = self.ui_dialog.selectBankCombo_2.currentText()
            print(f"Selected bank: {current_bank}")
        
        # Show navigation button states
        prev_enabled = getattr(self.ui_dialog, 'previousImportPageButton_2', None)
        next_enabled = getattr(self.ui_dialog, 'nextImportPageButton_2', None)
        if prev_enabled:
            print(f"Previous button enabled: {prev_enabled.isEnabled()}")
        if next_enabled:
            print(f"Next button enabled: {next_enabled.isEnabled()}")

    def import_csv_and_extract_categories(self):
        """Import CSV file and extract categories to populate drag-drop lists based on existing associations"""
        try:
            # Check if CSV file is selected
            if not hasattr(self, 'selected_csv_path') or not self.selected_csv_path:
                print("Error: No CSV file selected")
                return
            
            # Check if bank type is selected
            selected_bank_id = self.ui_dialog.selectBankCombo_2.currentData()
            if selected_bank_id is None:
                print("Error: No bank type selected")
                return
            
            print(f"Importing CSV: {self.selected_csv_path}")
            print(f"Bank type: {CSV_TYPE_MAPPING[selected_bank_id]['description']}")
            
            # Populate both lists based on existing associations and CSV content
            self.on_bank_type_selected()
            
            # NOTE: This method appears to be legacy - unlock moved to prepare_csv_for_category_association()
            # self.unlock_next_page()  # Removed premature unlock
            
            # Switch to page_3 to show the populated lists
            self.ui_dialog.stackedWidget_2.setCurrentIndex(2)  # page_3 is index 2
            
            print("Drag-and-drop lists populated based on existing associations")
                
        except Exception as e:
            print(f"Error importing CSV and extracting categories: {e}")

    def extract_categories_from_csv(self, csv_file_path, bank_type_id):
        """Extract unique categories from CSV file based on bank type"""
        try:
            import pandas as pd
            
            # Read CSV file
            df = pd.read_csv(csv_file_path)
            
            # Get the column name that contains categories for this bank type
            category_column = self.get_category_column_name(bank_type_id)
            
            # Handle banks that don't have categories (like Lloyds)
            if category_column is None:
                print(f"Bank type {bank_type_id} doesn't provide categories")
                return set()
            
            if category_column not in df.columns:
                print(f"Error: Column '{category_column}' not found in CSV file")
                print(f"Available columns: {list(df.columns)}")
                return set()
            
            # Extract unique categories (remove NaN and empty values)
            categories = df[category_column].dropna().unique()
            categories = {str(cat).strip() for cat in categories if str(cat).strip()}
            
            print(f"Found {len(categories)} unique categories: {categories}")
            return categories
            
        except Exception as e:
            print(f"Error extracting categories from CSV: {e}")
            return set()

    def get_category_column_name(self, bank_type_id):
        """Get the column name that contains categories for different bank types"""
        # Based on the CSV format mappings
        category_column_mapping = {
            1: "Category",                  # MonzoGBP2025
            2: "Spending Category",         # StarlingGBP2025
            3: None,                        # LloydsGBP2025 - no categories available
        }
        
        return category_column_mapping.get(bank_type_id, "Category")

    def import_csv_data(self, csv_file_path, bank_type_id, statement_nickname=None):
        """Import CSV data and append to self.full_df based on bank type format"""
        try:
            import pandas as pd
            
            print(f"Importing CSV data from: {csv_file_path}")
            print(f"Bank type ID: {bank_type_id}")
            print(f"Statement nickname: {statement_nickname}")
            
            # Read CSV file
            raw_df = pd.read_csv(csv_file_path)
            print(f"Loaded {len(raw_df)} rows from CSV")
            
            # Parse based on bank type
            if bank_type_id == 1:  # MonzoGBP2025
                parsed_df = self.parse_monzo_csv(raw_df, bank_type_id, statement_nickname)
            elif bank_type_id == 2:  # StarlingGBP2025
                parsed_df = self.parse_starling_csv(raw_df, bank_type_id, statement_nickname)
            elif bank_type_id == 3:  # LloydsGBP2025
                parsed_df = self.parse_lloyds_csv(raw_df, bank_type_id, statement_nickname)
            else:
                print(f"Unsupported bank type ID: {bank_type_id}")
                return False
            
            if parsed_df is None or parsed_df.empty:
                print("No data parsed from CSV")
                return False
            
            print(f"Parsed {len(parsed_df)} transactions")
            
            # Apply automatic categorization based on force association mappings
            self.apply_automatic_categorization(parsed_df, bank_type_id, statement_nickname)
            
            # Check for duplicates and append to full_df
            new_df = self.check_duplicates_and_append(parsed_df)
            
            if new_df is not None and not new_df.empty:
                print(f"Successfully imported {len(new_df)} new transactions")
                return True
            else:
                # Show user-friendly message that all transactions were already imported
                from PyQt5.QtWidgets import QMessageBox
                msg = QMessageBox()
                msg.setIcon(QMessageBox.Information)
                msg.setWindowTitle("Import Complete")
                msg.setText("All transactions from this CSV file have already been imported.")
                msg.setInformativeText("No new transactions were found to import. All transactions in the CSV file are duplicates of existing data.")
                msg.setStandardButtons(QMessageBox.Ok)
                msg.exec_()
                return False
                
        except Exception as e:
            print(f"Error importing CSV data: {e}")
            return False

    def prepare_csv_for_category_association(self):
        """Prepare CSV for category association (no actual data import yet)"""
        try:
            # Check if CSV file is selected
            if not hasattr(self, 'selected_csv_path') or not self.selected_csv_path:
                print("Error: No CSV file selected")
                return False
            
            # Get selected account data
            selected_data = self.ui_dialog.selectBankCombo_2.currentData()
            if selected_data is None:
                print("Error: No account selected")
                return False
            
            account_type = selected_data[0]  # 'existing' or 'new'
            
            if account_type == 'existing':
                # Existing account
                _, bank_type_id, nickname = selected_data
                print(f"Preparing CSV for existing account: {nickname}")
                
            elif account_type == 'new':
                # New account - get nickname from input
                _, bank_type_id = selected_data

                if hasattr(self.ui_dialog, 'statementNicknameInput_2'):
                    nickname = self.ui_dialog.statementNicknameInput_2.toPlainText().strip()
                    if not nickname:
                        print("Error: Nickname is required for new accounts")
                        return False
                else:
                    print("Error: Nickname input field not found")
                    return False
                
                print(f"Preparing CSV for new account: {nickname}")
                
            else:
                print(f"Error: Unknown account type: {account_type}")
                return False
            
            # STEP 1: VALIDATE CSV PARSING - Test if we can parse the CSV with the selected bank type
            print(f"Validating CSV format for bank type: {bank_type_id}")
            try:
                import pandas as pd
                raw_df = pd.read_csv(self.selected_csv_path)
                print(f"CSV loaded successfully: {len(raw_df)} rows")
                
                # Test parsing with the selected bank type
                if bank_type_id == 1:  # MonzoGBP2025
                    test_parsed_df = self.parse_monzo_csv(raw_df, bank_type_id, nickname)
                elif bank_type_id == 2:  # StarlingGBP2025
                    test_parsed_df = self.parse_starling_csv(raw_df, bank_type_id, nickname)
                elif bank_type_id == 3:  # LloydsGBP2025
                    test_parsed_df = self.parse_lloyds_csv(raw_df, bank_type_id, nickname)
                else:
                    print(f"Unsupported bank type ID: {bank_type_id}")
                    return False
                
                if test_parsed_df is None or test_parsed_df.empty:
                    # CSV parsing failed - show error message to user
                    from PyQt5.QtWidgets import QMessageBox
                    from utils.panda_importer import CSV_TYPE_MAPPING
                    bank_name = CSV_TYPE_MAPPING.get(bank_type_id, {}).get('description', f'Bank Type {bank_type_id}')
                    
                    msg = QMessageBox()
                    msg.setIcon(QMessageBox.Warning)
                    msg.setWindowTitle("CSV Format Error")
                    msg.setText(f"Can't read the CSV file.")
                    msg.setInformativeText(f"Are you sure this is a {bank_name} CSV file? The file format doesn't match the expected structure.")
                    msg.setStandardButtons(QMessageBox.Ok)
                    msg.exec_()
                    return False  # Don't navigate, stay on current page
                
                print(f"✅ CSV parsing validation successful: {len(test_parsed_df)} transactions parsed")
                
            except Exception as parse_error:
                # CSV parsing failed - show error message to user
                from PyQt5.QtWidgets import QMessageBox
                from utils.panda_importer import CSV_TYPE_MAPPING
                bank_name = CSV_TYPE_MAPPING.get(bank_type_id, {}).get('description', f'Bank Type {bank_type_id}')
                
                msg = QMessageBox()
                msg.setIcon(QMessageBox.Warning)
                msg.setWindowTitle("CSV Format Error")
                msg.setText(f"Can't read the CSV file.")
                msg.setInformativeText(f"Are you sure this is a {bank_name} CSV file? Error: {str(parse_error)}")
                msg.setStandardButtons(QMessageBox.Ok)
                msg.exec_()
                return False  # Don't navigate, stay on current page
            
            # STEP 2: CHECK IF CATEGORIES ARE AVAILABLE AND POPULATED
            # Check if this bank type provides categories at all
            category_column = self.get_category_column_name(bank_type_id)
            
            if category_column is None:
                # Bank doesn't provide categories (like Lloyds) - skip category association
                print(f"Bank type {bank_type_id} doesn't provide categories - skipping association step")
                skip_category_association = True
            else:
                # Bank provides categories - check if any exist in the parsed data
                # NOTE: We check for "Bank Category" in the PARSED data, not the original CSV column name
                if "Bank Category" in test_parsed_df.columns:
                    # Check if there are any non-empty categories in the data
                    categories_in_data = test_parsed_df["Bank Category"].dropna()
                    # Convert to string and strip whitespace, then filter out empty strings
                    categories_in_data = categories_in_data.astype(str).str.strip()
                    categories_in_data = categories_in_data[categories_in_data != '']
                    
                    print(f"DEBUG: Found {len(categories_in_data)} category entries in 'Bank Category' column")
                    unique_categories = categories_in_data.unique() if not categories_in_data.empty else []
                    print(f"DEBUG: Unique categories: {list(unique_categories)}")
                    
                    if categories_in_data.empty:
                        print(f"No categories found in the CSV data - skipping association step")
                        skip_category_association = True
                    else:
                        print(f"Found {len(unique_categories)} unique categories in CSV - will show association page")
                        skip_category_association = False
                else:
                    print(f"'Bank Category' column not found in parsed CSV - skipping association step")
                    skip_category_association = True
            
            # Store the account information for later use during actual import
            self.pending_account_info = {
                'account_type': account_type,
                'bank_type_id': bank_type_id,
                'nickname': nickname
            }
            
            print("✅ CSV preparation completed successfully")
            
            # Clear the file path display
            self.clear_file_path_display()
            
            if skip_category_association:
                # Skip category association page and import directly
                print("✅ Skipping category association - importing CSV directly")
                import_success = self.import_csv_with_account_management()
                
                if import_success:
                    # Populate tables with the newly imported data
                    self.on_filter_changed()  # This refreshes both mainTable and counterPartyTable
                    
                    # Show success message and navigate to a completion page or main view
                    from PyQt5.QtWidgets import QMessageBox
                    msg = QMessageBox()
                    msg.setIcon(QMessageBox.Information)
                    msg.setWindowTitle("Import Complete")
                    msg.setText("CSV data imported successfully!")
                    msg.setInformativeText(f"Successfully imported transactions for account '{nickname}'.")
                    msg.setStandardButtons(QMessageBox.Ok)
                    msg.exec_()
                    
                    # Switch to filter_tab to show the imported data
                    self.switch_to_tab('filter_tab')
                    
                    # Reset navigation for next import (but don't navigate there)
                    self.max_unlocked_page = 0
                    self.update_navigation_buttons()
                else:
                    print("❌ CSV import failed")
                
                return import_success
            else:
                # Navigate to page_3 to set up category associations before actual import
                self.ui_dialog.stackedWidget_2.setCurrentIndex(2)  # page_3 is index 2
                self.unlock_next_page()  # Unlock page_3 ONLY when categories are available and validation succeeded
                
                # Populate the category lists for this bank type
                self.populate_category_lists_for_bank_type(bank_type_id, nickname)
                
                print("✅ Ready for category associations - complete the associations and click 'Associate Categories' to import the data")
                
                return True
                
        except Exception as e:
            print(f"Error preparing CSV for category association: {e}")
            traceback.print_exc()
            return False

    def import_csv_with_account_management(self):
        """Import CSV file with proper account management and nickname handling (called from associate_categories)"""
        try:
            # Use the stored account information from preparation step
            if not hasattr(self, 'pending_account_info') or not self.pending_account_info:
                print("Error: No pending account information found")
                return False
            
            account_type = self.pending_account_info['account_type']
            bank_type_id = self.pending_account_info['bank_type_id']
            nickname = self.pending_account_info['nickname']
            
            print(f"Importing CSV data for {account_type} account: {nickname}")
            
            # Import the CSV data with the nickname
            success = self.import_csv_data(self.selected_csv_path, bank_type_id, nickname)
            
            if success:
                print("✅ CSV import completed successfully")
                
                # Only add new account to accounts list AFTER successful import
                if account_type == 'new':
                    account_tuple = (bank_type_id, nickname)
                    if account_tuple not in self.accounts:
                        self.accounts.append(account_tuple)
                        print(f"✅ Added new account to accounts list: {account_tuple}")
                        
                        # Refresh the combo box to show the new account
                        self.setup_csv_import()
                        
                        # Refresh bank accounts combo to show the new account
                        self.setup_bank_accounts_combo()
                
                # Clear the pending account info
                self.pending_account_info = None
                
                # Update navigation button states after CSV import
                self.update_row_navigation_buttons()
                
                return True
            else:
                print("❌ CSV import failed")
                return False
                
        except Exception as e:
            print(f"Error in CSV import with account management: {e}")
            traceback.print_exc()
            return False

    def apply_automatic_categorization(self, parsed_df, bank_type_id, nickname=None):
        """Apply automatic categorization based on force association mappings
        
        Args:
            parsed_df: The DataFrame to categorize
            bank_type_id: The bank type ID
            nickname: The account nickname (required for new association system)
        """
        try:
            if 'Bank Category' not in parsed_df.columns:
                print("No 'Bank Category' column found - skipping automatic categorization")
                return
            
            # Get the current CSV associations for this bank type + nickname combination
            existing_associations = self.get_existing_csv_associations_for_bank_type(bank_type_id, nickname)
            
            if not existing_associations:
                print(f"No existing associations found for bank_type {bank_type_id}, nickname '{nickname}' - skipping automatic categorization")
                return
            
            # Build a mapping from bank category to subcategory for force associations
            force_mapping = {}
            for subcategory_name, association_data in existing_associations.items():
                bank_categories = association_data.get('bank_categories', [])
                for mapping in bank_categories:
                    bank_category = mapping.get('category', '')
                    force_association = mapping.get('forceAssociation', False)
                    
                    if force_association and bank_category:
                        force_mapping[bank_category] = subcategory_name
            
            if not force_mapping:
                print("No force associations found - skipping automatic categorization")
                return
            
            print(f"Found {len(force_mapping)} force association mappings:")
            for bank_cat, sub_cat in force_mapping.items():
                print(f"  '{bank_cat}' -> '{sub_cat}'")
            
            # Apply the mappings to the DataFrame
            categorized_count = 0
            for index, row in parsed_df.iterrows():
                bank_category = row['Bank Category']
                
                if pd.notna(bank_category) and str(bank_category).strip() in force_mapping:
                    subcategory_name = force_mapping[str(bank_category).strip()]
                    parsed_df.at[index, 'My Cat'] = subcategory_name
                    categorized_count += 1
            
            print(f"✅ Automatically categorized {categorized_count} transactions based on force associations")
            
        except Exception as e:
            print(f"Error applying automatic categorization: {e}")
            import traceback
            traceback.print_exc()

    def parse_monzo_csv(self, raw_df, bank_type_id, statement_nickname=None):
        """Parse Monzo CSV format into standard DataFrame structure"""
        try:
            # Monzo CSV columns: Transaction ID,Date,Time,Type,Name,Emoji,Category,Amount,Currency,Local amount,Local currency,Notes and #tags,Address,Receipt,Description,Category split,Money Out,Money In
            
            # Validate required columns exist
            required_columns = ['Transaction ID', 'Date', 'Name', 'Amount', 'Type']
            missing_columns = [col for col in required_columns if col not in raw_df.columns]
            if missing_columns:
                print(f"Missing required Monzo columns: {missing_columns}")
                print(f"Available columns: {list(raw_df.columns)}")
                return None
            
            parsed_data = []
            for _, row in raw_df.iterrows():
                # Create standard transaction record
                transaction = {
                    'ID': row['Transaction ID'],  # Use Transaction ID as unique identifier
                    'Date': pd.to_datetime(row['Date'], format='%d/%m/%Y'),  # Keep as pd.Timestamp for proper filtering
                    'Counter Party': row['Name'],  # Merchant/counterparty name
                    'Description': row['Description'] if 'Description' in raw_df.columns and pd.notna(row['Description']) else row['Name'],
                    'Amount': float(row['Amount']),  # Main amount (negative for out, positive for in)
                    'My Cat': '',  # Empty initially - will be filled by categorization
                    'Bank Category': row['Category'] if 'Category' in raw_df.columns else '',  # Original bank category
                    'Type': row['Type'],  # Transaction type (Card payment, Faster payment, etc.)
                    'Currency': row['Currency'] if 'Currency' in raw_df.columns else 'GBP',
                    'Notes': row['Notes and #tags'] if 'Notes and #tags' in raw_df.columns and pd.notna(row['Notes and #tags']) else '',
                    'bank_type_id': bank_type_id,  # Store bank type ID
                    'statement_nickname': statement_nickname or '',  # Store the account nickname
                    # Removed Money Out and Money In columns as they're redundant with Amount
                }
                parsed_data.append(transaction)
            
            parsed_df = pd.DataFrame(parsed_data)
            print(f"Parsed Monzo CSV: {len(parsed_df)} transactions with nickname '{statement_nickname}'")
            return parsed_df
            
        except Exception as e:
            print(f"Error parsing Monzo CSV: {e}")
            print(f"This might not be a Monzo CSV file. Expected columns: Transaction ID, Date, Name, Amount, Type")
            return None
            return None

    def parse_starling_csv(self, raw_df, bank_type_id, statement_nickname=None):
        """Parse Starling CSV format into standard DataFrame structure"""
        try:
            # Starling CSV columns: Date,Counter Party,Reference,Type,Amount (GBP),Balance (GBP),Spending Category,Notes
            
            # Validate required columns exist
            required_columns = ['Date', 'Counter Party', 'Amount (GBP)', 'Type']
            missing_columns = [col for col in required_columns if col not in raw_df.columns]
            if missing_columns:
                print(f"Missing required Starling columns: {missing_columns}")
                print(f"Available columns: {list(raw_df.columns)}")
                return None
            
            parsed_data = []
            for index, row in raw_df.iterrows():
                # Create a unique ID since Starling doesn't provide Transaction ID
                # Use combination of date, amount, and counter party
                date_str = row['Date'].replace('/', '')  # Remove slashes for ID
                amount_str = str(row['Amount (GBP)']).replace('.', '').replace('-', 'neg')
                counter_party_clean = str(row['Counter Party']).replace(' ', '')[:10]  # First 10 chars, no spaces
                unique_id = f"STAR_{date_str}_{amount_str}_{counter_party_clean}_{index}"
                
                # Create standard transaction record
                transaction = {
                    'ID': unique_id,  # Generate unique ID
                    'Date': pd.to_datetime(row['Date'], format='%d/%m/%Y'),  # Convert to timestamp
                    'Counter Party': row['Counter Party'],  # Merchant/counterparty name
                    'Description': row['Reference'] if pd.notna(row['Reference']) else row['Counter Party'],  # Use Reference as description
                    'Amount': float(row['Amount (GBP)']),  # Main amount 
                    'My Cat': '',  # Empty initially - will be filled by categorization
                    'Bank Category': row['Spending Category'] if 'Spending Category' in raw_df.columns else '',  # Original bank category
                    'Type': row['Type'],  # Transaction type
                    'Currency': 'GBP',  # Starling is GBP based on column name
                    'Notes': row['Notes'] if 'Notes' in raw_df.columns and pd.notna(row['Notes']) else '',  # Additional notes
                    'bank_type_id': bank_type_id,  # Store bank type ID
                    'statement_nickname': statement_nickname or '',  # Store the account nickname
                }
                parsed_data.append(transaction)
            
            parsed_df = pd.DataFrame(parsed_data)
            print(f"Parsed Starling CSV: {len(parsed_df)} transactions with nickname '{statement_nickname}'")
            return parsed_df
            
        except Exception as e:
            print(f"Error parsing Starling CSV: {e}")
            print(f"This might not be a Starling CSV file. Expected columns: Date, Counter Party, Amount (GBP), Type")
            return None
            return None

    def parse_lloyds_csv(self, raw_df, bank_type_id, statement_nickname=None):
        """Parse Lloyds CSV format into standard DataFrame structure"""
        try:
            # Lloyds CSV columns: Transaction Date,Transaction Type,Sort Code,Account Number,Transaction Description,Debit Amount,Credit Amount,Balance
            
            # Validate required columns exist
            required_columns = ['Transaction Date', 'Transaction Type', 'Transaction Description', 'Debit Amount', 'Credit Amount']
            missing_columns = [col for col in required_columns if col not in raw_df.columns]
            if missing_columns:
                print(f"Missing required Lloyds columns: {missing_columns}")
                print(f"Available columns: {list(raw_df.columns)}")
                return None
            
            parsed_data = []
            for index, row in raw_df.iterrows():
                # Create a unique ID since Lloyds doesn't provide Transaction ID
                # Use combination of date, amount, and description
                date_str = row['Transaction Date'].replace('/', '')  # Remove slashes for ID
                
                # Calculate actual amount (negative for debit, positive for credit)
                debit_amount = row['Debit Amount'] if pd.notna(row['Debit Amount']) and str(row['Debit Amount']).strip() else 0
                credit_amount = row['Credit Amount'] if pd.notna(row['Credit Amount']) and str(row['Credit Amount']).strip() else 0
                
                # Convert to float, handling empty strings
                try:
                    debit_val = float(debit_amount) if debit_amount else 0.0
                except (ValueError, TypeError):
                    debit_val = 0.0
                
                try:
                    credit_val = float(credit_amount) if credit_amount else 0.0
                except (ValueError, TypeError):
                    credit_val = 0.0
                
                # Calculate net amount (credit is positive, debit is negative)
                net_amount = credit_val - debit_val
                
                # Create amount string for ID
                amount_str = str(abs(net_amount)).replace('.', '').replace('-', 'neg')
                
                # Clean description for ID
                description_clean = str(row['Transaction Description']).replace(' ', '')[:10]  # First 10 chars, no spaces
                unique_id = f"LLOY_{date_str}_{amount_str}_{description_clean}_{index}"
                
                # Create standard transaction record
                transaction = {
                    'ID': unique_id,  # Generate unique ID
                    'Date': pd.to_datetime(row['Transaction Date'], format='%d/%m/%Y'),  # Convert to timestamp
                    'Counter Party': row['Transaction Description'],  # Use description as counter party
                    'Description': row['Transaction Description'],  # Same as counter party for Lloyds
                    'Amount': net_amount,  # Combined amount (positive for credit, negative for debit)
                    'My Cat': '',  # Empty initially - will be filled by categorization
                    'Bank Category': '',  # Lloyds doesn't provide categories - leave empty
                    'Type': row['Transaction Type'],  # Transaction type
                    'Currency': 'GBP',  # Lloyds is UK-based, assume GBP
                    'Notes': '',  # No notes field in Lloyds CSV
                    'bank_type_id': bank_type_id,  # Store bank type ID
                    'statement_nickname': statement_nickname or '',  # Store the account nickname
                }
                parsed_data.append(transaction)
            
            parsed_df = pd.DataFrame(parsed_data)
            print(f"Parsed Lloyds CSV: {len(parsed_df)} transactions with nickname '{statement_nickname}'")
            return parsed_df
            
        except Exception as e:
            print(f"Error parsing Lloyds CSV: {e}")
            print(f"This might not be a Lloyds CSV file. Expected columns: Transaction Date, Transaction Type, Transaction Description, Debit Amount, Credit Amount")
            return None

    def check_duplicates_and_append(self, new_df):
        """Check for duplicates and append new data to self.full_df
        
        Duplicates are determined by ID + statement_nickname combination to allow
        different accounts of the same bank type to have separate data.
        """
        try:
            if self.full_df is None or self.full_df.empty:
                # No existing data, just use the new data
                self.full_df = new_df.copy()
                
                # Update date range for UI filters
                self.update_date_range()
                
                print("No existing data - imported all transactions")
                return new_df
            
            # Check for duplicates based on ID + statement_nickname combination
            if 'ID' in self.full_df.columns and 'ID' in new_df.columns:
                # Create composite key combining ID and statement_nickname for unique identification
                if 'statement_nickname' in self.full_df.columns and 'statement_nickname' in new_df.columns:
                    # Use ID + nickname as the unique key
                    existing_keys = set(
                        self.full_df['ID'].astype(str) + '|' + self.full_df['statement_nickname'].astype(str)
                    )
                    new_keys = new_df['ID'].astype(str) + '|' + new_df['statement_nickname'].astype(str)
                    new_transactions = new_df[~new_keys.isin(existing_keys)]
                    
                    print(f"Duplicate detection using ID + nickname combination")
                    print(f"Existing unique keys: {len(existing_keys)}")
                    print(f"New transactions after duplicate check: {len(new_transactions)}")
                else:
                    # Fallback to ID-only if nickname column is missing
                    existing_ids = set(self.full_df['ID'].values)
                    new_transactions = new_df[~new_df['ID'].isin(existing_ids)]
                    print(f"Duplicate detection using ID only (nickname column missing)")
                
                if not new_transactions.empty:
                    # Append new transactions to full_df
                    self.full_df = pd.concat([self.full_df, new_transactions], ignore_index=True)
                    
                    # Sort by date (most recent first)
                    if 'Date' in self.full_df.columns:
                        self.full_df = self.full_df.sort_values('Date', ascending=False).reset_index(drop=True)
                    
                    # Update date range for UI filters
                    self.update_date_range()
                    
                    print(f"Successfully imported {len(new_transactions)} new transactions")
                    return new_transactions
                else:
                    print("All transactions already exist in database")
                    return pd.DataFrame()
            else:
                # Fallback: append all if no ID column available
                print("Warning: No ID column for duplicate checking - appending all data")
                self.full_df = pd.concat([self.full_df, new_df], ignore_index=True)
                return new_df
                
        except Exception as e:
            print(f"Error checking duplicates: {e}")
            traceback.print_exc()
            return None

    def update_date_range(self):
        """Update dateEditFrom and dateEditTo with the oldest and youngest dates from full_df"""
        try:
            if self.full_df is None or self.full_df.empty or 'Date' not in self.full_df.columns:
                print("No data available to set date range")
                return
            
            # Find oldest and youngest dates
            oldest_date = self.full_df['Date'].min()
            youngest_date = self.full_df['Date'].max()
            
            # Store for future reference
            self.oldest_date = oldest_date
            self.youngest_date = youngest_date
            
            print(f"Setting date range: {oldest_date.strftime('%d/%m/%Y')} to {youngest_date.strftime('%d/%m/%Y')}")
            
            # Convert to QDate and set the date edits
            from PyQt5.QtCore import QDate
            
            oldest_qdate = QDate(oldest_date.year, oldest_date.month, oldest_date.day)
            youngest_qdate = QDate(youngest_date.year, youngest_date.month, youngest_date.day)
            
            # Temporarily disconnect signals to avoid triggering filter changes
            self.ui_dialog.dateEditFrom_2.dateChanged.disconnect(self.on_filter_changed)
            self.ui_dialog.dateEditTo_2.dateChanged.disconnect(self.on_filter_changed)

            # Set the dates
            self.ui_dialog.dateEditFrom_2.setDate(oldest_qdate)
            self.ui_dialog.dateEditTo_2.setDate(youngest_qdate)

            # Reconnect signals
            self.ui_dialog.dateEditFrom_2.dateChanged.connect(self.on_filter_changed)
            self.ui_dialog.dateEditTo_2.dateChanged.connect(self.on_filter_changed)

            print("Date range updated successfully")
            
        except Exception as e:
            print(f"Error updating date range: {e}")

    def update_timeline_progress_bar(self):
        """Update the timeline progress bar based on current data"""
        try:
            # Get the current dataframe to work with (filtered if filters are applied, otherwise full)
            current_df = self.filtered_df if self.filtered_df is not None else self.full_df
            
            if current_df is None or current_df.empty:
                print("No data available for progress bar")
                self.show_empty_progress_bar()
                return
            
            # Get the progressBar widget size
            if not hasattr(self.ui_dialog, 'progressBar_2'):
                print("progressBar widget not found in UI")
                return
                
            widget_size = self.ui_dialog.progressBar_2.size()
            width = max(widget_size.width(), 400)  # Minimum width of 400
            height = max(widget_size.height(), 60)  # Minimum height of 60
            
            # Double-check current_df is not None before using len()
            if current_df is None or current_df.empty:
                print("No data available for progress bar (current_df is None or empty)")
                self.show_empty_progress_bar()
                return
            
            print(f"Generating progress bar for {len(current_df)} transactions (size: {width}x{height})")
            
            # Generate the timeline progress bar image (now returns QPixmap directly)
            pixmap = generate_timeline_progress_bar(current_df, width, height)
            
            # Set the image to the progressBar QLabel
            self.ui_dialog.progressBar_2.setPixmap(pixmap)
            self.ui_dialog.progressBar_2.setScaledContents(True)

            # Calculate and display progress statistics
            total_transactions = len(current_df)
            categorized_mask = ~((current_df['My Cat'].isna()) | (current_df['My Cat'] == ''))
            categorized_count = categorized_mask.sum()
            progress_percentage = (categorized_count / total_transactions) * 100 if total_transactions > 0 else 0
            
            print(f"Progress bar updated: {categorized_count}/{total_transactions} transactions categorized ({progress_percentage:.1f}%)")
            
        except Exception as e:
            print(f"Error updating timeline progress bar: {e}")
            traceback.print_exc()
            self.show_empty_progress_bar()
    
    def show_empty_progress_bar(self):
        """Show an empty progress bar when no data is available"""
        try:
            if not hasattr(self.ui_dialog, 'progressBar'):
                return

            widget_size = self.ui_dialog.progressBar_2.size()
            width = max(widget_size.width(), 400)
            height = max(widget_size.height(), 60)
            
            # Generate empty progress bar (now returns QPixmap directly)
            pixmap = create_empty_progress_bar(width, height)
            
            # Set the image to the progressBar QLabel
            self.ui_dialog.progressBar_2.setPixmap(pixmap)
            self.ui_dialog.progressBar_2.setScaledContents(True)

        except Exception as e:
            print(f"Error showing empty progress bar: {e}")
            # Fallback: just clear the label
            if hasattr(self.ui_dialog, 'progressBar_2'):
                self.ui_dialog.progressBar_2.clear()
                self.ui_dialog.progressBar_2.setText("Progress bar unavailable")

    def setup_tab_change_listener(self):
        """Setup listener for tab changes to refresh mainTable when tab_4 is accessed"""
        try:
            # Look for common tab widget names
            tab_widget = None
            
            # Try common tab widget attribute names
            if hasattr(self.ui_dialog, 'tabWidget'):
                tab_widget = self.ui_dialog.tabWidget
            else:
                # Search through all attributes for QTabWidget
                for attr_name in dir(self.ui_dialog):
                    if not attr_name.startswith('_'):
                        attr = getattr(self.ui_dialog, attr_name)
                        if hasattr(attr, 'currentChanged'):  # QTabWidget has currentChanged signal
                            tab_widget = attr
                            print(f"Found tab widget: {attr_name}")
                            break
            
            if tab_widget:
                # Connect to tab change signal
                tab_widget.currentChanged.connect(self.on_tab_changed)
                print("Tab change listener connected successfully")
            else:
                print("Warning: No tab widget found - tab refresh functionality not available")
                
        except Exception as e:
            print(f"Error setting up tab change listener: {e}")

    def on_tab_changed(self, index):
        """Handle tab change events and refresh mainTable when report_tab is accessed"""
        try:
            tab_name = self.get_tab_name_by_index(index)
            print(f"Tab changed to {tab_name} (index: {index})")
            
            # Check if switching to import tab - reset navigation state
            if tab_name == 'import_tab':
                print("Switched to import tab - resetting navigation state")
                self.reset_navigation_state()
            
            # Special handling for change category mode
            if self.change_category_mode:
                # If switching to categorise tab (where mainTable is), restore selection
                if tab_name == 'categorise_tab':
                    print("Switching to categorise tab in change category mode - refreshing with updated data")
                    # Show the current filtered_df (which contains the updated categories)
                    # instead of the static selected_rows_for_change
                    if self.filtered_df is not None and not self.filtered_df.empty:
                        show_dataframe_in_table(self.filtered_df, self.ui_dialog.mainTable_2, mode="highlight_negative", enable_sorting=True, categories=self.categories, main_window=self)
                        # Ensure mainTable selection signal is connected
                        self.ensure_main_table_selection_signal_connected()
                        # Use QTimer to delay selection restoration until table is fully rendered
                        from PyQt5.QtCore import QTimer
                        QTimer.singleShot(50, self.restore_main_table_selection_in_change_mode)
                elif tab_name == 'filter_tab':
                    print("Switching to filter tab in change category mode - ensuring all selected rows shown")
                    # Make sure counterPartyTable still shows all selected rows
                    if self.filtered_df is not None and not self.filtered_df.empty:
                        show_dataframe_in_table(self.filtered_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
                        self.ensure_counter_party_selection_signal_connected()
                return
            
            # Normal mode handling
            # Check if this is the categorise tab (where mainTable is)
            if tab_name == 'categorise_tab':
                print("Categorise tab accessed - refreshing mainTable")
                self.refresh_main_table()
            
            # Check if this is the report tab - auto-refresh report
            elif tab_name == 'report_tab':
                print("Report tab accessed - auto-refreshing report")
                self.auto_refresh_report_on_tab_switch()
            
        except Exception as e:
            print(f"Error handling tab change: {e}")

    def refresh_main_table(self):
        """Refresh the mainTable with current filtered data"""
        try:
            if self.filtered_df is not None and not self.filtered_df.empty:
                print("Refreshing mainTable with filtered data")
                show_dataframe_in_table(self.filtered_df, self.ui_dialog.mainTable_2, mode="highlight_negative", enable_sorting=True, categories=self.categories, main_window=self)
                # Ensure mainTable selection signal is connected for changeCategoryButton
                self.ensure_main_table_selection_signal_connected()
                # Also update the counter party table when mainTable is refreshed
                print("DEBUG: Calling update_counter_party_table from refresh_main_table")
                self.update_counter_party_table()
            elif self.full_df is not None and not self.full_df.empty:
                print("Refreshing mainTable with full data (no filters applied)")
                show_dataframe_in_table(self.full_df, self.ui_dialog.mainTable_2, mode="highlight_negative", enable_sorting=True, categories=self.categories, main_window=self)
                # Ensure mainTable selection signal is connected for changeCategoryButton
                self.ensure_main_table_selection_signal_connected()
                # Set filtered_df to full_df when no filters are applied
                print("DEBUG: Setting filtered_df = full_df since no filters applied")
                self.filtered_df = self.full_df.copy()
                # Also update the counter party table when mainTable is refreshed
                print("DEBUG: Calling update_counter_party_table from refresh_main_table (full data)")
                self.update_counter_party_table()
            else:
                print("No data available to refresh mainTable")
                
        except Exception as e:
            print(f"Error refreshing mainTable: {e}")

    def setup_row_navigation_buttons(self):
        """Setup the previousRowButton_2 and nextRowButton_2 for counter party navigation"""
        try:
            # Connect previousRowButton if it exists
            if hasattr(self.ui_dialog, 'previousRowButton_2'):
                self.ui_dialog.previousRowButton_2.clicked.connect(self.go_to_previous_uncategorized_row)
                print("previousRowButton_2 connected for counter party navigation")
            else:
                print("previousRowButton_2 not found in UI")
            
            # Connect nextRowButton if it exists
            if hasattr(self.ui_dialog, 'nextRowButton_2'):
                self.ui_dialog.nextRowButton_2.clicked.connect(self.go_to_next_uncategorized_row)
                print("nextRowButton_2 connected for counter party navigation")
            else:
                print("nextRowButton_2 not found in UI")
            
            # Add keyboard shortcuts for row navigation
            from PyQt5.QtWidgets import QShortcut
            from PyQt5.QtGui import QKeySequence
            
            # Ctrl+Up Arrow for previous uncategorized row
            prev_row_shortcut = QShortcut(QKeySequence("Ctrl+Up"), self)
            prev_row_shortcut.activated.connect(self.go_to_previous_uncategorized_row)
            
            # Ctrl+Down Arrow for next uncategorized row
            next_row_shortcut = QShortcut(QKeySequence("Ctrl+Down"), self)
            next_row_shortcut.activated.connect(self.go_to_next_uncategorized_row)
            
            # Update button states initially
            self.update_row_navigation_buttons()
            
        except Exception as e:
            print(f"Error setting up row navigation buttons: {e}")

    def go_to_previous_uncategorized_row(self):
        """Navigate to the previous row in mainTable that has empty 'My Cat' field"""
        try:
            if self.filtered_df is None or self.filtered_df.empty:
                print("No data available for navigation")
                return
            
            # Find all uncategorized rows (empty 'My Cat' field)
            uncategorized_mask = (self.filtered_df['My Cat'].isna()) | (self.filtered_df['My Cat'] == '')
            uncategorized_rows = self.filtered_df[uncategorized_mask]
            
            if uncategorized_rows.empty:
                # Only show completion logic when NOT in change category mode
                if not self.change_category_mode:
                    # All transactions are categorized - show message and empty table
                    print("✅ All transactions have been assigned to categories!")
                    
                    # Create empty DataFrame for counterPartyTable
                    empty_df = pd.DataFrame(columns=self.filtered_df.columns)
                    self.selected_df = empty_df
                    show_dataframe_in_table(empty_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
                    
                    # Ensure selection signal is connected
                    self.ensure_counter_party_selection_signal_connected()
                    
                    # Show a message to the user (but only once per session)
                    if not self._categorization_complete_shown:
                        from PyQt5.QtWidgets import QMessageBox
                        QMessageBox.information(self, "Categorization Complete", 
                                               "🎉 All transactions have been assigned to categories!\n\nGreat job!")
                        self._categorization_complete_shown = True
                return
            
            # Get the current index, move to previous
            if self.current_uncategorized_index > 0:
                self.current_uncategorized_index -= 1
            else:
                # Wrap around to the last uncategorized row
                self.current_uncategorized_index = len(uncategorized_rows) - 1
            
            # Update the counter party table with the selected row
            self.update_counter_party_table_by_index(uncategorized_rows, self.current_uncategorized_index)
            
            # Update navigation button states
            self.update_row_navigation_buttons()
            
            print(f"Navigated to previous uncategorized row {self.current_uncategorized_index + 1} of {len(uncategorized_rows)}")
            
        except Exception as e:
            print(f"Error navigating to previous uncategorized row: {e}")

    def go_to_next_uncategorized_row(self):
        """Navigate to the next row in mainTable that has empty 'My Cat' field"""
        try:
            if self.filtered_df is None or self.filtered_df.empty:
                print("No data available for navigation")
                return
            
            # Find all uncategorized rows (empty 'My Cat' field)
            uncategorized_mask = (self.filtered_df['My Cat'].isna()) | (self.filtered_df['My Cat'] == '')
            uncategorized_rows = self.filtered_df[uncategorized_mask]
            
            if uncategorized_rows.empty:
                # Only show completion logic when NOT in change category mode
                if not self.change_category_mode:
                    # All transactions are categorized - show message and empty table
                    print("✅ All transactions have been assigned to categories!")
                    
                    # Create empty DataFrame for counterPartyTable
                    empty_df = pd.DataFrame(columns=self.filtered_df.columns)
                    self.selected_df = empty_df
                    show_dataframe_in_table(empty_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
                    
                    # Ensure selection signal is connected
                    self.ensure_counter_party_selection_signal_connected()
                    
                    # Show a message to the user (but only once per session)
                    if not self._categorization_complete_shown:
                        from PyQt5.QtWidgets import QMessageBox
                        QMessageBox.information(self, "Categorization Complete", 
                                               "🎉 All transactions have been assigned to categories!\n\nGreat job!")
                        self._categorization_complete_shown = True
                return
            
            # Get the current index, move to next
            if self.current_uncategorized_index < len(uncategorized_rows) - 1:
                self.current_uncategorized_index += 1
            else:
                # Wrap around to the first uncategorized row
                self.current_uncategorized_index = 0
            
            # Update the counter party table with the selected row
            self.update_counter_party_table_by_index(uncategorized_rows, self.current_uncategorized_index)
            
            # Update navigation button states
            self.update_row_navigation_buttons()
            
            print(f"Navigated to next uncategorized row {self.current_uncategorized_index + 1} of {len(uncategorized_rows)}")
            
        except Exception as e:
            print(f"Error navigating to next uncategorized row: {e}")

    def update_counter_party_table_by_index(self, uncategorized_rows, index):
        """Update counter party table based on a specific uncategorized row"""
        try:
            if index >= len(uncategorized_rows):
                print(f"Index {index} out of range for uncategorized rows")
                return
            
            # Get the row at the specified index
            selected_row = uncategorized_rows.iloc[index]
            counter_party_value = selected_row["Counter Party"]
            
            # Filter all rows with the same "Counter Party" from filtered_df
            # Handle NaN values properly
            if self.filtered_df is not None:
                if pd.isna(counter_party_value):
                    # If counter_party_value is NaN, filter for rows where Counter Party is also NaN
                    self.selected_df = self.filtered_df[self.filtered_df["Counter Party"].isna()].copy()
                    print(f"Filtering for NaN Counter Party values")
                else:
                    # Normal filtering for non-NaN values
                    self.selected_df = self.filtered_df[self.filtered_df["Counter Party"] == counter_party_value].copy()
            else:
                self.selected_df = pd.DataFrame()  # Empty DataFrame if filtered_df is None
            
            # Show in counterPartyTable
            show_dataframe_in_table(self.selected_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
            
            # IMPORTANT: Reconnect signal after setModel() call
            self.ensure_counter_party_selection_signal_connected()
            
            # Handle row selection based on checkBoxAllCounterParty state
            self.handle_counter_party_table_selection()
            
            print(f"Counter party table updated with {len(self.selected_df)} transactions for '{counter_party_value}'")
            
        except Exception as e:
            print(f"Error updating counter party table by index: {e}")

    def select_first_uncategorized_in_counter_party_table(self):
        """Select the first uncategorized row in counterPartyTable when it's loaded"""
        try:
            if self.selected_df is None or self.selected_df.empty:
                print("No data in selected_df to select from")
                return
            
            # Find uncategorized rows in counterPartyTable
            uncategorized_mask = (self.selected_df['My Cat'].isna()) | (self.selected_df['My Cat'] == '')
            uncategorized_rows = self.selected_df[uncategorized_mask]
            
            if uncategorized_rows.empty:
                print("No uncategorized rows in counter party table to select")
                return
            
            # Get the first uncategorized row - use position in the filtered DataFrame
            # Since the table displays selected_df in order, the first uncategorized row
            # in the DataFrame corresponds to the first uncategorized row in the table
            first_uncategorized_position = uncategorized_rows.index[0]
            
            # Find the visual row index in the table for this DataFrame row
            # The table row index is simply the position in selected_df
            table_row_index = self.selected_df.index.get_loc(first_uncategorized_position)
            
            print(f"Attempting to select table row {table_row_index} (DataFrame index {first_uncategorized_position})")
            
            # Select the row directly without delay
            self.select_row_in_counter_party_table(table_row_index)
            
        except Exception as e:
            print(f"Error selecting first uncategorized row in counter party table: {e}")
            import traceback
            traceback.print_exc()

    def select_row_in_counter_party_table(self, table_row_index):
        """Helper method to select a specific row in counterPartyTable"""
        try:
            selection_model = self.ui_dialog.counterPartyTable_2.selectionModel()
            model = self.ui_dialog.counterPartyTable_2.model()
            
            if not model or not selection_model:
                print("No model or selection model available for counterPartyTable")
                return
                
            if table_row_index >= model.rowCount() or table_row_index < 0:
                print(f"Table row index {table_row_index} out of range (model has {model.rowCount()} rows)")
                return
            
            # Clear current selection first
            selection_model.clearSelection()
            
            # Get the model index for the first column of the target row
            index = model.index(table_row_index, 0)
            
            # Use runtime try/except to handle Qt enum issues gracefully
            selection_successful = False
            
            # Try different selection methods in order of preference
            selection_methods = [
                # Method 1: Try to use Qt enums (may fail in some environments)
                lambda: self._try_qt_row_selection(selection_model, index),
                # Method 2: Try current index with clear and select
                lambda: self._try_current_index_selection(selection_model, index),
                # Method 3: Basic current index only (always works)
                lambda: self._try_basic_selection(selection_model, index)
            ]
            
            for i, method in enumerate(selection_methods, 1):
                try:
                    method()
                    selection_successful = True
                    print(f"✅ Selection method {i} worked for row {table_row_index}")
                    break
                except Exception as method_error:
                    print(f"Selection method {i} failed: {method_error}")
                    continue
            
            if not selection_successful:
                print(f"❌ All selection methods failed for row {table_row_index}")
                return
            
            # Scroll to the selected row to make it visible
            try:
                self.ui_dialog.counterPartyTable_2.scrollTo(index)
            except Exception as scroll_error:
                print(f"Could not scroll to row: {scroll_error}")
            
        except Exception as e:
            print(f"Error selecting row {table_row_index} in counter party table: {e}")
            import traceback
            traceback.print_exc()
    
    def _try_qt_row_selection(self, selection_model, index):
        """Try to select using Qt row selection flags"""
        from PyQt5.QtCore import QItemSelectionModel
        # Use getattr to avoid static analysis issues
        select_flag = getattr(QItemSelectionModel, 'Select', 0x0002)
        rows_flag = getattr(QItemSelectionModel, 'Rows', 0x0020)
        selection_model.select(index, select_flag | rows_flag)
    
    def _try_current_index_selection(self, selection_model, index):
        """Try to select using setCurrentIndex with ClearAndSelect"""
        from PyQt5.QtCore import QItemSelectionModel
        # Use getattr to avoid static analysis issues
        clear_and_select = getattr(QItemSelectionModel, 'ClearAndSelect', 0x0003)
        selection_model.setCurrentIndex(index, clear_and_select)
    
    def _try_basic_selection(self, selection_model, index):
        """Basic selection method that should always work"""
        # This version doesn't use any Qt flags, just sets the current index
        selection_model.setCurrentIndex(index)
    
    def handle_counter_party_table_selection(self):
        """Handle row selection in counterPartyTable based on checkBoxAllCounterParty state"""
        try:
            # Check if the checkbox exists
            if not hasattr(self.ui_dialog, 'checkBoxAllCounterParty'):
                print("checkBoxAllCounterParty not found - using default selection behavior")
                self.select_first_uncategorized_in_counter_party_table()
                return
            
            # Get checkbox state
            is_all_selected = self.ui_dialog.checkBoxAllCounterParty.isChecked()
            print(f"DEBUG: checkBoxAllCounterParty is checked: {is_all_selected}")
            
            if is_all_selected:
                # Select all rows in the counter party table
                self.select_all_rows_in_counter_party_table()
            else:
                # Use existing logic: select first uncategorized row
                self.select_first_uncategorized_in_counter_party_table()
                
        except Exception as e:
            print(f"Error in handle_counter_party_table_selection: {e}")
            # Fallback to existing behavior
            self.select_first_uncategorized_in_counter_party_table()
    
    def select_all_rows_in_counter_party_table(self):
        """Select all rows in the counterPartyTable"""
        try:
            if self.selected_df is None or self.selected_df.empty:
                print("No data in selected_df to select")
                return
            
            # Use the table's selectAll method which is the simplest and most reliable
            try:
                self.ui_dialog.counterPartyTable_2.selectAll()
                row_count = len(self.selected_df)
                print(f"✅ Selected all {row_count} rows using table.selectAll()")
                return
            except Exception as select_all_error:
                print(f"selectAll() method not available or failed: {select_all_error}")
            
            # Fallback: Try manual selection
            selection_model = self.ui_dialog.counterPartyTable_2.selectionModel()
            model = self.ui_dialog.counterPartyTable_2.model()
            
            if not model or not selection_model:
                print("No model or selection model available for counterPartyTable")
                return
            
            row_count = model.rowCount()
            if row_count == 0:
                print("No rows to select")
                return
            
            try:
                # Clear current selection
                selection_model.clearSelection()
                
                # Simple approach: Select each row using setCurrentIndex
                # This will at least show some visual indication of selection
                for row in range(row_count):
                    index = model.index(row, 0)
                    if index.isValid():
                        # Set current index without command parameter (some Qt versions don't require it)
                        try:
                            from PyQt5.QtCore import QItemSelectionModel
                            selection_model.setCurrentIndex(index, QItemSelectionModel.Select)
                        except:
                            # If that fails, just use basic setCurrentIndex
                            selection_model.setCurrentIndex(index)
                
                print(f"✅ Selected {row_count} rows using manual row selection")
                
            except Exception as manual_error:
                print(f"Manual selection failed: {manual_error}")
                # At minimum, select the first row
                try:
                    first_index = model.index(0, 0)
                    selection_model.setCurrentIndex(first_index)
                    print("✅ Selected first row as fallback")
                except Exception as fallback_error:
                    print(f"Even fallback selection failed: {fallback_error}")
            
        except Exception as e:
            print(f"Error selecting all rows in counter party table: {e}")
            import traceback
            traceback.print_exc()
    
    def connect_counter_party_checkbox(self):
        """Connect the checkBoxAllCounterParty to handle selection changes"""
        try:
            if hasattr(self.ui_dialog, 'checkBoxAllCounterParty'):
                # Connect checkbox state changes to selection handler
                self.ui_dialog.checkBoxAllCounterParty.stateChanged.connect(
                    self.on_counter_party_checkbox_changed
                )
                print("✅ Connected checkBoxAllCounterParty to selection handler")
            else:
                print("❌ checkBoxAllCounterParty not found in UI")
        except Exception as e:
            print(f"Error connecting counter party checkbox: {e}")
    
    def on_counter_party_checkbox_changed(self, state):
        """Handle changes to the checkBoxAllCounterParty state"""
        try:
            # Only update selection if we have data in the table
            if self.selected_df is not None and not self.selected_df.empty:
                print(f"DEBUG: Checkbox state changed, updating selection (state: {state})")
                self.handle_counter_party_table_selection()
            else:
                print("DEBUG: No data to update selection")
        except Exception as e:
            print(f"Error handling counter party checkbox change: {e}")
    
    def debug_counter_party_table_selection(self):
        """Debug method to test counter party table auto-selection functionality"""
        print("=== Counter Party Table Selection Debug ===")
        
        try:
            # Check if selected_df exists and has data
            if self.selected_df is None:
                print("❌ selected_df is None")
                return
            
            if self.selected_df.empty:
                print("❌ selected_df is empty")
                return
                
            print(f"✅ selected_df has {len(self.selected_df)} rows")
            
            # Check for uncategorized rows
            uncategorized_mask = (self.selected_df['My Cat'].isna()) | (self.selected_df['My Cat'] == '')
            uncategorized_rows = self.selected_df[uncategorized_mask]
            print(f"✅ Found {len(uncategorized_rows)} uncategorized rows")
            
            if uncategorized_rows.empty:
                print("❌ No uncategorized rows to select")
                return
            
            # Check table model
            model = self.ui_dialog.counterPartyTable_2.model()
            selection_model = self.ui_dialog.counterPartyTable_2.selectionModel()
            
            if not model:
                print("❌ No model in counterPartyTable")
                return
                
            if not selection_model:
                print("❌ No selection model in counterPartyTable")
                return
                
            print(f"✅ Table model has {model.rowCount()} rows")
            
            # Test the selection
            first_uncategorized_position = uncategorized_rows.index[0]
            table_row_index = self.selected_df.index.get_loc(first_uncategorized_position)
            print(f"✅ Will try to select table row {table_row_index} (DataFrame index {first_uncategorized_position})")
            
            # Call the selection method
            self.select_first_uncategorized_in_counter_party_table()
            
            # Check if selection worked
            current_index = selection_model.currentIndex()
            if current_index.isValid():
                print(f"✅ Current selection is row {current_index.row()}")
            else:
                print("❌ No current selection after auto-select attempt")
                
            print("=== Debug Complete ===")
            
        except Exception as e:
            print(f"❌ Debug error: {e}")
            import traceback
            traceback.print_exc()

    def update_row_navigation_buttons(self):
        """Update the enabled state of row navigation buttons"""
        try:
            # If we're in change category mode, navigation buttons should be disabled
            if self.change_category_mode:
                if hasattr(self.ui_dialog, 'previousRowButton_2'):
                    self.ui_dialog.previousRowButton_2.setEnabled(False)
                if hasattr(self.ui_dialog, 'nextRowButton_2'):
                    self.ui_dialog.nextRowButton_2.setEnabled(False)
                return
            
            if self.filtered_df is None or self.filtered_df.empty:
                # No data - disable both buttons
                if hasattr(self.ui_dialog, 'previousRowButton_2'):
                    self.ui_dialog.previousRowButton_2.setEnabled(False)
                if hasattr(self.ui_dialog, 'nextRowButton_2'):
                    self.ui_dialog.nextRowButton_2.setEnabled(False)
                return
            
            # Find uncategorized rows
            uncategorized_mask = (self.filtered_df['My Cat'].isna()) | (self.filtered_df['My Cat'] == '')
            uncategorized_rows = self.filtered_df[uncategorized_mask]
            
            # Enable/disable buttons based on whether we have uncategorized rows
            has_uncategorized = not uncategorized_rows.empty
            
            if hasattr(self.ui_dialog, 'previousRowButton_2'):
                self.ui_dialog.previousRowButton_2.setEnabled(has_uncategorized)
            if hasattr(self.ui_dialog, 'nextRowButton_2'):
                self.ui_dialog.nextRowButton_2.setEnabled(has_uncategorized)
            
            # Ensure current index is valid
            if has_uncategorized and self.current_uncategorized_index >= len(uncategorized_rows):
                self.current_uncategorized_index = 0
            
        except Exception as e:
            print(f"Error updating row navigation buttons: {e}")

    def connect_associate_button(self):
        """
        Connect the Associate Categories button created in Qt Designer.
        
        To use this:
        1. In Qt Designer, add a QPushButton to page_3 
        2. Set its objectName to "associateCategoriesButton"
        3. Uncomment the line below in __init__:
        """
        try:
            if hasattr(self.ui_dialog, 'associateCategoriesButton_2'):
                self.ui_dialog.associateCategoriesButton_2.clicked.connect(self.associate_categories)
                print("Associate Categories button connected successfully")
            else:
                print("Associate Categories button not found. Make sure to:")
                print("1. Add a QPushButton to page_3 in Qt Designer")
                print("2. Set its objectName to 'associateCategoriesButton'")
                print("3. Call self.connect_associate_button() in __init__")
        except Exception as e:
            print(f"Error connecting associate button: {e}")

    def setup_associate_button(self):
        """DEPRECATED: Use Qt Designer instead. See connect_associate_button() method."""
        pass

    def connect_change_category_button(self):
        """Connect the changeCategoryButton and setup selection monitoring for mainTable"""
        try:
            if hasattr(self.ui_dialog, 'changeCategoryButton_2'):
                self.ui_dialog.changeCategoryButton_2.clicked.connect(self.toggle_change_category_mode)
                print("changeCategoryButton connected successfully")
                
                # Connect mainTable selection change to update button state
                if hasattr(self.ui_dialog, 'mainTable'):
                    # Try to connect selection change signal, but handle if selection model doesn't exist yet
                    selection_model = self.ui_dialog.mainTable_2.selectionModel()
                    if selection_model is not None:
                        selection_model.selectionChanged.connect(self.update_change_category_button_state)
                        print("mainTable selection signal connected")
                    else:
                        print("mainTable selection model not available yet - will connect when data is loaded")
                    
                    # Initialize button state (will be disabled since no selection initially)
                    self.update_change_category_button_state()
                    
            else:
                print("changeCategoryButton not found in UI")
        except Exception as e:
            print(f"Error connecting change category button: {e}")

    def ensure_main_table_selection_signal_connected(self):
        """Ensure the mainTable selection signal is connected for changeCategoryButton"""
        try:
            if not hasattr(self.ui_dialog, 'mainTable_2') or not hasattr(self.ui_dialog, 'changeCategoryButton_2'):
                return
                
            table = self.ui_dialog.mainTable_2
            selection_model = table.selectionModel()
            
            if selection_model is not None:
                # Disconnect any existing connections to avoid duplicates
                try:
                    selection_model.selectionChanged.disconnect(self.update_change_category_button_state)
                except:
                    pass  # Connection didn't exist, that's fine
                
                # Connect the signal
                selection_model.selectionChanged.connect(self.update_change_category_button_state)
                print("mainTable selection signal connected for changeCategoryButton")
                
                # Always update button state after connecting signal to ensure correct initial state
                self.update_change_category_button_state()
            
        except Exception as e:
            print(f"Error ensuring mainTable selection signal: {e}")

    def update_change_category_button_state(self):
        """Enable/disable changeCategoryButton based on mainTable selection"""
        try:
            if hasattr(self.ui_dialog, 'changeCategoryButton_2'):
                # Check if any rows are selected in mainTable
                has_selection = False
                selection_count = 0
                if hasattr(self.ui_dialog, 'mainTable_2'):
                    selection_model = self.ui_dialog.mainTable_2.selectionModel()
                    if selection_model is not None:
                        selected_indexes = selection_model.selectedRows()
                        selection_count = len(selected_indexes)
                        has_selection = selection_count > 0
                
                # Enable button if there's a selection OR if we're already in change category mode
                should_enable = has_selection or self.change_category_mode
                self.ui_dialog.changeCategoryButton_2.setEnabled(should_enable)
                
                # Update button text based on mode
                if self.change_category_mode:
                    button_text = "Exit Change Mode"
                else:
                    button_text = "Change Categories"
                
                self.ui_dialog.changeCategoryButton_2.setText(button_text)

        except Exception as e:
            print(f"Error updating change category button state: {e}")

    def toggle_change_category_mode(self):
        """Toggle between normal mode and change category mode"""
        try:
            if self.change_category_mode:
                # Exit change category mode - return to normal functioning
                self.exit_change_category_mode()
            else:
                # Enter change category mode
                self.enter_change_category_mode()
                
        except Exception as e:
            print(f"Error toggling change category mode: {e}")

    def set_filter_tab_widgets_enabled(self, enabled):
        """Dynamically discover and enable/disable all widgets in the filter tab, excluding changeCategoryButton_2"""
        try:
            # Get the tabWidget and find the filter tab (index 1)
            if not hasattr(self.ui_dialog, 'tabWidget'):
                print("No tabWidget found")
                return
            
            # Get the filter tab widget (index 1 based on tab mapping)
            filter_tab_widget = self.ui_dialog.tabWidget.widget(1)  # filter_tab is at index 1
            if filter_tab_widget is None:
                print("Filter tab widget not found")
                return
            
            # Import PyQt5 widget types for checking
            from PyQt5.QtWidgets import (QWidget, QPushButton, QLineEdit, QTextEdit, 
                                       QPlainTextEdit, QComboBox, QCheckBox, QRadioButton, 
                                       QSpinBox, QDoubleSpinBox, QDateEdit, QTimeEdit, 
                                       QDateTimeEdit, QSlider, QProgressBar, QDial,
                                       QTableWidget, QTableView, QTreeWidget, QTreeView,
                                       QListWidget, QListView, QTabWidget, QScrollBar)
            
            # Widget types that should be enabled/disabled (interactive widgets)
            interactive_widget_types = (QPushButton, QLineEdit, QTextEdit, QPlainTextEdit, 
                                       QComboBox, QCheckBox, QRadioButton, QSpinBox, 
                                       QDoubleSpinBox, QDateEdit, QTimeEdit, QDateTimeEdit, 
                                       QSlider, QDial, QTableWidget, QTableView, 
                                       QTreeWidget, QTreeView, QListWidget, QListView)
            
            # Widgets to explicitly exclude from enable/disable (always keep active)
            excluded_widgets = ['changeCategoryButton_2']
            
            # Find all interactive widgets in the filter tab
            discovered_widgets = []
            for widget in filter_tab_widget.findChildren(QWidget):
                # Check if it's an interactive widget type
                if isinstance(widget, interactive_widget_types):
                    widget_name = getattr(widget, 'objectName', lambda: '')()
                    if widget_name and widget_name not in excluded_widgets:
                        discovered_widgets.append((widget_name, widget))
                        widget.setEnabled(enabled)
            
            # Log what we found and did
            action = "Enabled" if enabled else "Disabled"
            print(f"{action} {len(discovered_widgets)} filter tab widgets:")
            for widget_name, widget in discovered_widgets:
                widget_type = type(widget).__name__
                print(f"  - {widget_name} ({widget_type})")
            
            if excluded_widgets:
                print(f"Excluded widgets (always enabled): {excluded_widgets}")
                
        except Exception as e:
            print(f"Error setting filter tab widgets enabled state: {e}")

    def enter_change_category_mode(self):
        """Enter change category mode with selected rows from mainTable"""
        try:
            # Get selected rows from mainTable
            model = self.ui_dialog.mainTable_2.selectionModel() if self.ui_dialog and self.ui_dialog.mainTable_2 else None
            selected_indexes = model.selectedRows() if model else []
            if not selected_indexes:
                print("No rows selected in mainTable")
                return
            
            # Get the DataFrame that's currently displayed in mainTable (filtered_df or full_df)
            current_df = self.filtered_df if self.filtered_df is not None else self.full_df
            if current_df is None or current_df.empty:
                print("No data available")
                return
            
            # IMPORTANT: Handle sorted tables correctly
            # When table is sorted, index.row() gives visual row, not DataFrame row
            # We need to map back to actual DataFrame indices
            
            # Get the model from the table
            model = self.ui_dialog.mainTable_2.model()
            
            # Method 1: Use QModelIndex data to get the actual DataFrame row
            # Since we're using ID as unique identifier, extract IDs from selected rows
            selected_ids = []
            for index in selected_indexes:
                if model is not None and index is not None:
                    # Get the ID from the table model (assuming ID is in first column)
                    id_index = model.index(index.row(), 0)  # ID should be in column 0
                    id_value = model.data(id_index)
                    if id_value is not None:
                        selected_ids.append(id_value)
            
            print(f"Selected IDs from table: {selected_ids}")
            
            # Now filter the DataFrame using the IDs instead of row indices
            if 'ID' not in current_df.columns:
                print("ERROR: No ID column found for proper row identification")
                return
                
            # Get the actual rows from DataFrame using ID matching
            selected_rows_mask = current_df['ID'].isin(selected_ids)
            self.selected_rows_for_change = current_df[selected_rows_mask].copy()
            
            # Store the selected IDs for later use instead of row indices
            self.selected_row_ids_for_change = selected_ids.copy()
            
            print(f"Entering change category mode with {len(self.selected_rows_for_change)} selected rows")
            
            # Set mode flag
            self.change_category_mode = True
            
            # Store original filtered_df to restore later
            self.original_filtered_df = self.filtered_df.copy() if self.filtered_df is not None else self.full_df.copy() if self.full_df is not None else None
            
            # IMPORTANT: Update filtered_df to contain only selected rows so tab switching works correctly
            self.filtered_df = self.selected_rows_for_change.copy()
            
            # Update mainTable to show only selected rows (use filtered_df which will be updated when categories change)
            show_dataframe_in_table(self.filtered_df, self.ui_dialog.mainTable_2, mode="highlight_negative", enable_sorting=True, categories=self.categories, main_window=self)
            
            # Restore the selection in mainTable (select all rows since they're all the ones we selected)
            self.restore_main_table_selection_in_change_mode()
            
            # Ensure mainTable selection signal is connected for changeCategoryButton
            self.ensure_main_table_selection_signal_connected()
            
            # Populate counterPartyTable with the same selected rows (use filtered_df for consistency)
            show_dataframe_in_table(self.filtered_df, self.ui_dialog.counterPartyTable_2, mode="highlight_negative", categories=self.categories, main_window=self)
            
            # Update selected_df to point to our filtered_df for category assignment
            self.selected_df = self.filtered_df
            
            # Reconnect counter party selection signal
            self.ensure_counter_party_selection_signal_connected()
            
            # Handle row selection based on checkBoxAllCounterParty state in change category mode
            self.handle_counter_party_table_selection()
            
            # Switch to categorise tab (containing counterPartyTable)
            self.switch_to_tab('categorise_tab')

            # Disable navigation buttons as they don't make sense in this mode
            self.set_navigation_buttons_enabled(False)
            
            # Disable all filter tab widgets during change category mode
            self.set_filter_tab_widgets_enabled(False)
            
            # Update button state and text
            self.update_change_category_button_state()
            
            print("✅ Change category mode activated")
            
        except Exception as e:
            print(f"Error entering change category mode: {e}")

    def exit_change_category_mode(self):
        """Exit change category mode and return to normal functioning"""
        try:
            print("Exiting change category mode")
            
            # Set mode flag
            self.change_category_mode = False
            
            # Instead of restoring old filtered_df, re-apply filters to updated full_df
            # This ensures we see the new categories that were assigned
            if self.full_df is not None:
                # Re-apply current filters to get updated filtered_df
                self.on_filter_changed()
            else:
                # Fallback: show empty table
                self.filtered_df = None
                show_dataframe_in_table(pd.DataFrame(), self.ui_dialog.mainTable_2, mode="highlight_negative", enable_sorting=True, categories=self.categories, main_window=self)
            
            # Ensure mainTable selection signal is connected for changeCategoryButton
            self.ensure_main_table_selection_signal_connected()
            
            # Return to normal counter party table functioning
            self.update_counter_party_table()
            
            # Re-enable navigation buttons
            self.set_navigation_buttons_enabled(True)
            self.update_row_navigation_buttons()  # Update their state properly
            
            # Re-enable all filter tab widgets when exiting change category mode
            self.set_filter_tab_widgets_enabled(True)
            
            # Clear selected rows storage
            self.selected_rows_for_change = None
            self.selected_row_ids_for_change = None
            self.original_filtered_df = None
            
            # Update button state and text now that mode flag is cleared and signals are connected
            self.update_change_category_button_state()
            
            print("✅ Returned to normal mode")
            
        except Exception as e:
            print(f"Error exiting change category mode: {e}")

    def restore_main_table_selection_in_change_mode(self):
        """Restore selection in mainTable when in change category mode"""
        try:
            if not self.change_category_mode or not hasattr(self.ui_dialog, 'mainTable'):
                return
            
            # In change category mode, mainTable shows only the selected rows
            # So we want to select ALL rows (since they're all the ones user originally selected)
            selection_model = self.ui_dialog.mainTable_2.selectionModel()
            model = self.ui_dialog.mainTable_2.model()
            
            if model and selection_model:
                # Clear selection to avoid type checking issues with PyQt5 enums
                selection_model.clearSelection()
                print(f"Cleared selection for mainTable in change category mode")
                
                print(f"Restored selection for {model.rowCount()} rows in change category mode")
                
        except Exception as e:
            print(f"Error restoring mainTable selection: {e}")

    def set_navigation_buttons_enabled(self, enabled):
        """Enable or disable navigation buttons (nextRowButton, previousRowButton)"""
        try:
            if hasattr(self.ui_dialog, 'nextRowButton'):
                self.ui_dialog.nextRowButton_2.setEnabled(enabled)
            if hasattr(self.ui_dialog, 'previousRowButton'):
                self.ui_dialog.previousRowButton_2.setEnabled(enabled)

            if enabled:
                print("Navigation buttons enabled")
            else:
                print("Navigation buttons disabled for change category mode")
                
        except Exception as e:
            print(f"Error setting navigation buttons state: {e}")

    def associate_categories(self):
        """Analyze myCategoriesList and create CSV mappings for categories, then import CSV data"""
        try:
            print("=== Starting Category Association ===")
            
            # Get current CSV type to check if bank provides categories
            current_csv_type = self.get_current_csv_type()
            if current_csv_type is None:
                print("No CSV type selected, cannot proceed with import")
                return
            
            # Get the nickname from pending account info
            nickname = None
            if hasattr(self, 'pending_account_info') and self.pending_account_info:
                nickname = self.pending_account_info.get('nickname', None)
            
            # Check if this bank provides categories
            bank_provides_categories = self.get_category_column_name(current_csv_type) is not None
            
            # Get all items from myCategoriesList (target categories)
            target_categories = self.get_target_categories_from_list()
            
            # Get all dragged bank categories (from nativeCategoriesList that were moved)
            bank_categories = self.get_bank_categories_from_list()
            
            if bank_provides_categories and target_categories and bank_categories:
                # Only create associations if:
                # 1. Bank provides categories AND
                # 2. User has target categories AND  
                # 3. User has dragged bank categories to the list
                print(f"Found {len(target_categories)} target categories")
                print(f"Found {len(bank_categories)} bank categories with checkbox states:")
                for bank_cat in bank_categories:
                    print(f"  - {bank_cat['text']}: forceAssociation = {bank_cat['forceAssociation']}")
                
                # Build the associations
                associations = self.build_category_associations(target_categories, bank_categories, current_csv_type)
                
                # Update the category manager with new structure
                self.update_category_manager_with_mappings(associations, current_csv_type, nickname)
                
                print("✅ Category associations completed successfully!")
            else:
                # Skip association step in any of these cases:
                # - Bank doesn't provide categories (like Lloyds)
                # - User has no existing categories 
                # - User hasn't dragged any bank categories
                if not bank_provides_categories:
                    print(f"Bank type {current_csv_type} doesn't provide categories - skipping association step")
                elif not target_categories:
                    print("No target categories found - skipping association step (you can create categories after import)")
                elif not bank_categories:
                    print("No bank categories dragged - skipping association step (you can create associations later)")
                print("✅ No category associations needed - proceeding with import")
            
            # Now perform the actual CSV import with the new associations
            import_success = self.import_csv_with_account_management()
            
            if import_success:
                print("✅ CSV data imported successfully!")
                
                # Apply automatic categorization to the newly imported data
                if self.full_df is not None and not self.full_df.empty:
                    print("✅ Applying automatic categorization to imported data...")
                    self.apply_automatic_categorization(self.full_df, current_csv_type, nickname)
                    
                    # Update the main table display with categorized data
                    show_dataframe_in_table(self.full_df, self.ui_dialog.mainTable_2, mode="highlight_negative", enable_sorting=True, categories=self.categories, main_window=self)
                    
                    # Ensure mainTable selection signal is connected for changeCategoryButton
                    self.ensure_main_table_selection_signal_connected()
                    
                    # Re-apply current filters to include new data and maintain user's filter state
                    # This ensures filtered_df reflects both new data and current filter settings
                    self.on_filter_changed()
                    
                    # Update counterPartyTable with first uncategorized transaction
                    self.update_counter_party_table()
                    
                    # Update the timeline progress bar to show current categorization status
                    self.update_timeline_progress_bar()
                    
                    print("✅ Data imported, categorized and tables updated")
                    
                    # Update the Category Manager to show new CSV mappings
                    # Use the association-aware function if we're in CSV import context
                    if (hasattr(self.ui_dialog, 'selectBankCombo_2') and 
                        self.ui_dialog.selectBankCombo_2.currentData() is not None):
                        selected_bank_id = self.ui_dialog.selectBankCombo_2.currentData()
                        if isinstance(selected_bank_id, tuple):
                            # Extract bank_type_id from tuple (account_type, bank_type_id, nickname) or (account_type, bank_type_id)
                            bank_type_id = selected_bank_id[1]
                            # Extract nickname if available (for 3-tuple), otherwise use None
                            nickname = selected_bank_id[2] if len(selected_bank_id) > 2 else None
                        else:
                            bank_type_id = selected_bank_id
                            nickname = None
                        
                        # Refresh category lists with proper association context
                        self.populate_category_lists_for_bank_type(bank_type_id, nickname)
                        print(f"✅ Category Manager updated with new CSV mappings for bank type {bank_type_id}")
                    else:
                        # Fallback to basic refresh if no bank context - use association method for proper spacing
                        existing_associations = {}  # Empty associations for fallback
                        self.populate_my_categories_list_with_associations(None, existing_associations)
                        print("✅ Category Manager updated")
                    
                    # Reset navigation state after successful import
                    self.reset_navigation_state()
                    
                    # Clear the file path display since import is complete
                    self.clear_file_path_display()
                    
                    # Switch to filter tab to show imported data
                    self.switch_to_tab('filter_tab')
                else:
                    print("❌ No data available after import")
            else:
                print("❌ CSV import failed during association step")
            
        except Exception as e:
            print(f"Error associating categories: {e}")

    def get_target_categories_from_list(self):
        """Get target categories (fixed items) from myCategoriesList, excluding category headers"""
        target_categories = []
        
        try:
            for i in range(self.ui_dialog.myCategoriesList_2.count()):
                item = self.ui_dialog.myCategoriesList_2.item(i)
                if item and item.text():
                    item_text = item.text().strip()
                    is_draggable = self.ui_dialog.myCategoriesList_2.is_item_draggable(item)
                    is_header = item_text.startswith("📁")
                    
                    if not is_draggable and not is_header:
                        # This is a subcategory (not draggable, not a header)
                        target_categories.append(item_text)
            
            return target_categories
        except Exception as e:
            print(f"Error getting target categories: {e}")
            import traceback
            traceback.print_exc()
            return []

    def get_bank_categories_from_list(self):
        """Get bank categories (draggable items) from myCategoriesList with their checkbox states"""
        bank_categories = []
        
        try:
            for i in range(self.ui_dialog.myCategoriesList_2.count()):
                item = self.ui_dialog.myCategoriesList_2.item(i)
                widget = self.ui_dialog.myCategoriesList_2.itemWidget(item)

                if isinstance(widget, CategoryItemWidget):
                    # This is a custom widget with checkbox
                    text = widget.get_text().strip()
                    if text and self.ui_dialog.myCategoriesList_2.is_item_draggable(item):
                        force_association = widget.is_checked()
                        bank_categories.append({
                            'text': text,
                            'forceAssociation': force_association
                        })
                elif item and item.text() and self.ui_dialog.myCategoriesList_2.is_item_draggable(item):
                    # This is a regular draggable item (fallback)
                    bank_categories.append({
                        'text': item.text().strip(),
                        'forceAssociation': False  # Default to False for regular items
                    })
            
            return bank_categories
        except Exception as e:
            print(f"Error getting bank categories: {e}")
            return []

    def get_current_csv_type(self):
        """Get the currently selected CSV type ID"""
        try:
            selected_data = self.ui_dialog.selectBankCombo_2.currentData()
            if selected_data is None:
                return None
            
            # Extract bank_type_id from the selected data
            if isinstance(selected_data, tuple):
                # Extract bank_type_id from tuple (account_type, bank_type_id, nickname) or (account_type, bank_type_id)
                return selected_data[1]
            else:
                return selected_data
        except:
            return None

    def build_category_associations(self, target_categories, bank_categories, csv_type_id):
        """Build associations between target categories and bank categories based on positioning"""
        
        def extract_subcategory_name(target_text):
            """Extract subcategory name from display text"""
            if ' → ' in target_text:
                # This is an existing association display like "my Eating out → Bank Name"
                return target_text.split(' → ')[0]
            else:
                # This is a plain subcategory name
                return target_text
        
        associations = {}
        
        try:
            print(f"Building associations for CSV type {csv_type_id}")
            print(f"Target categories: {target_categories}")
            print(f"Bank categories: {bank_categories}")
            
            # Analyze the actual positioning in myCategoriesList
            # We need to find which bank categories are positioned near which target categories
            
            # Get the complete list structure with positions
            list_structure = []
            for i in range(self.ui_dialog.myCategoriesList_2.count()):
                item = self.ui_dialog.myCategoriesList_2.item(i)
                widget = self.ui_dialog.myCategoriesList_2.itemWidget(item)

                if isinstance(widget, CategoryItemWidget):
                    # This is a custom widget with checkbox
                    item_text = widget.get_text().strip()
                    if item_text:  # Skip empty
                        is_draggable = self.ui_dialog.myCategoriesList_2.is_item_draggable(item)
                        list_structure.append({
                            'position': i,
                            'text': item_text,
                            'is_bank_category': is_draggable,
                            'is_target_category': not is_draggable,
                            'forceAssociation': widget.is_checked() if is_draggable else None
                        })
                elif item and item.text():
                    # Regular item
                    item_text = item.text().strip()
                    if item_text:  # Skip empty spacers
                        is_draggable = self.ui_dialog.myCategoriesList_2.is_item_draggable(item)
                        list_structure.append({
                            'position': i,
                            'text': item_text,
                            'is_bank_category': is_draggable,
                            'is_target_category': not is_draggable,
                            'forceAssociation': False if is_draggable else None
                        })
            
            print(f"List structure: {list_structure}")
            
            # Build associations using backwards lookup only
            # For each bank category, look backwards to find the preceding subcategory
            associations = {}
            
            for i, item in enumerate(list_structure):
                if item['is_bank_category']:
                    # This is a bank category - look backwards to find the preceding target category
                    target_found = None
                    
                    # Look backwards to find the last target category before this bank category
                    for j in range(i - 1, -1, -1):
                        prev_item = list_structure[j]
                        if prev_item['is_target_category']:
                            # Found the target this bank category should be associated with
                            target_found = extract_subcategory_name(prev_item['text'])
                            break
                    
                    if target_found:
                        print(f"  Bank category '{item['text']}' (pos {i}) → Target '{target_found}' (backward lookup)")
                        
                        # Create association structure if it doesn't exist
                        if target_found not in associations:
                            associations[target_found] = {
                                'csv_type_id': csv_type_id,
                                'bank_categories': []
                            }
                        
                        # Only add if it's not already in the associations (to prevent duplicates)
                        existing_categories = [cat['category'] for cat in associations[target_found]['bank_categories']]
                        if item['text'] not in existing_categories:
                            associations[target_found]['bank_categories'].append({
                                'category': item['text'], 
                                'forceAssociation': item['forceAssociation']
                            })
                    else:
                        print(f"  Warning: Bank category '{item['text']}' (pos {i}) has no preceding target - will be ignored")
            
            # Also ensure all target categories have entries (even if empty)
            for item in list_structure:
                if item['is_target_category']:
                    target_name = extract_subcategory_name(item['text'])
                    if target_name not in associations:
                        associations[target_name] = {
                            'csv_type_id': csv_type_id,
                            'bank_categories': []
                        }
            
            # Remove empty associations
            associations = {k: v for k, v in associations.items() if v['bank_categories']}
            
            print(f"Final associations: {associations}")
            return associations
            
        except Exception as e:
            print(f"Error building associations: {e}")
            return {}

    def update_category_manager_with_mappings(self, associations, csv_type_id, nickname=None):
        """Update the in-memory categories with new CSV mappings at subcategory level"""
        try:
            # Use in-memory categories instead of loading from file
            categories_data = self.categories
            
            if not categories_data:
                print("No existing categories found in memory")
                return
            
            # Update each subcategory with CSV mappings
            for target_subcategory, association_data in associations.items():
                # Find the target subcategory in the loaded data
                subcategory_found = False
                for cat_name, cat_data in categories_data.items():
                    # Check if this target is a subcategory of this category
                    if target_subcategory in cat_data.get('subcategories', {}):
                        # Get the subcategory data (it's currently just a color string)
                        subcategory_color = cat_data['subcategories'][target_subcategory]
                        
                        # Convert subcategory from simple color string to full object
                        if isinstance(subcategory_color, str):
                            # Convert to new enhanced structure
                            cat_data['subcategories'][target_subcategory] = {
                                'name': target_subcategory,
                                'color': subcategory_color,
                                'csvMappings': {}
                            }
                        
                        # Get reference to the subcategory object
                        subcategory_obj = cat_data['subcategories'][target_subcategory]
                        
                        # Initialize csvMappings if it doesn't exist
                        if 'csvMappings' not in subcategory_obj:
                            subcategory_obj['csvMappings'] = {}
                        
                        # Add/update the CSV mappings for this CSV type + nickname combination
                        # Each bank category now has a forceAssociation boolean
                        # Convert csv_type_id to string and combine with nickname for unique key
                        if nickname:
                            csv_type_key = f"{csv_type_id}_{nickname}"
                        else:
                            csv_type_key = str(csv_type_id)  # Fallback for backward compatibility
                        
                        # Get existing mappings for this CSV type (if any)
                        existing_mappings = subcategory_obj['csvMappings'].get(csv_type_key, [])
                        new_mappings = association_data['bank_categories']
                        
                        # Merge new mappings with existing ones, avoiding duplicates
                        existing_categories = {mapping['category'] for mapping in existing_mappings}
                        
                        merged_mappings = existing_mappings.copy()  # Start with existing mappings
                        
                        for new_mapping in new_mappings:
                            if new_mapping['category'] not in existing_categories:
                                # This is a truly new mapping, add it
                                merged_mappings.append(new_mapping)
                                print(f"Added new mapping: {new_mapping['category']} → {target_subcategory}")
                            else:
                                # This mapping already exists, update forceAssociation if needed
                                for i, existing_mapping in enumerate(merged_mappings):
                                    if existing_mapping['category'] == new_mapping['category']:
                                        merged_mappings[i]['forceAssociation'] = new_mapping['forceAssociation']
                                        print(f"Updated existing mapping: {new_mapping['category']} → {target_subcategory}")
                                        break
                        
                        # Store the merged mappings
                        subcategory_obj['csvMappings'][csv_type_key] = merged_mappings
                        
                        print(f"Updated subcategory '{target_subcategory}' in category '{cat_name}' with {len(merged_mappings)} CSV mappings for type {csv_type_id}, nickname '{nickname}'")
                        subcategory_found = True
                        break
                
                if not subcategory_found:
                    print(f"Warning: Target subcategory '{target_subcategory}' not found in category manager")
            
            # Save to in-memory categories (no file writing needed)
            # self.categories is updated in place, so it's already saved
            print(f"Updated in-memory categories with CSV mappings for type {csv_type_id}")
            
            # Refresh the UI
            self.refresh_categorise_tab()
            
            # Only refresh the categories list if we're NOT in the middle of CSV association workflow
            # This preserves the drag-and-drop items with checkboxes in myCategoriesList
            if (not hasattr(self.ui_dialog, 'selectBankCombo') or 
                self.ui_dialog.selectBankCombo_2.currentData() is None):
                # We're not in CSV association mode, safe to refresh the list - use association method for proper spacing
                existing_associations = {}  # Empty associations for non-CSV mode
                self.populate_my_categories_list_with_associations(None, existing_associations)
            
        except Exception as e:
            print(f"Error updating category manager: {e}")

    # ========================================
    # REPORTING FUNCTIONALITY
    # ========================================
    
    def setup_reports_tab(self):
        """Setup the reporting functionality in tab_3"""
        try:
            print("✅ Reports module imported successfully")
            
            self.report_generator = ReportGenerator(main_window=self)
            self.report_exporter = ReportGenerator()
            
            # Initialize report variables
            self.current_report_data = None
            self.pie_chart_canvas = None
            self.bar_chart_canvas = None
            
            # Setup report UI elements (assuming they exist in your UI)
            self.setup_report_ui_connections()
            
            print("Reports tab setup completed")
            
        except Exception as e:
            print(f"Error setting up reports tab: {e}")
            import traceback
            traceback.print_exc()
    
    def setup_report_ui_connections(self):
        """Connect report UI elements to their functions"""
        try:
            # Connect Generate Report button (assumes you have this in your UI)
            if hasattr(self.ui_dialog, 'generateReportButton_2'):
                self.ui_dialog.generateReportButton_2.clicked.connect(self.generate_report)
                print("Generate Report button connected")
            else:
                print("generateReportButton not found - you may need to add it to your UI")
            
            # Connect Export button
            if hasattr(self.ui_dialog, 'exportReportButton_2'):
                self.ui_dialog.exportReportButton_2.clicked.connect(self.export_report)
                print("Export Report button connected")
            else:
                print("exportReportButton not found - you may need to add it to your UI")
            
            
            # Connect Refresh Report button
            if hasattr(self.ui_dialog, 'refreshReportButton'):
                self.ui_dialog.refreshReportButton.clicked.connect(self.refresh_report)  # type: ignore
                print("Refresh Report button connected")
            else:
                print("refreshReportButton not found - you may need to add it to your UI")
                
        except Exception as e:
            print(f"Error connecting report UI elements: {e}")
    
    def generate_report(self):
        """Generate financial report from current filtered data"""
        try:
            if not hasattr(self, 'report_generator'):
                print("Report generator not initialized. Please setup reports tab first.")
                return
            
            # Use filtered_df if available, otherwise use full_df
            data_source = self.filtered_df if self.filtered_df is not None else self.full_df
            
            if data_source is None or data_source.empty:
                print("No data available for report generation")
                self.show_no_data_message()
                return
            
            print(f"Generating report from {len(data_source)} transactions...")
            
            # Generate report data (for charts and summary)
            self.current_report_data = self.report_generator.generate_category_summary(data_source)
            
            # Update summary statistics display
            self.update_report_summary_display()
            
            # Generate charts
            self.generate_report_charts()
            
            print("✅ Report generated successfully")
            
        except Exception as e:
            print(f"Error generating report: {e}")
            import traceback
            traceback.print_exc()
    
    def update_report_summary_display(self):
        """Update the summary statistics display in the UI"""
        try:
            if not self.current_report_data:
                return
            
            # Update summary labels (assumes you have these in your UI)
            summary_text = f"""
Report Period: {self.current_report_data['date_range']}
Total Transactions: {self.current_report_data['total_transactions']:,}
Categorized: {self.current_report_data['categorized_transactions']:,}
Uncategorized: {self.current_report_data['uncategorized_count']:,}
Total Amount: £{self.current_report_data['total_amount']:,.2f}
Categories: {self.current_report_data['categories_count']}
            """.strip()
            
            # Update summary label if it exists
            if hasattr(self.ui_dialog, 'reportSummaryLabel_2'):
                self.ui_dialog.reportSummaryLabel_2.setText(summary_text)
            else:
                print("Summary statistics:")
                print(summary_text)
                
        except Exception as e:
            print(f"Error updating summary display: {e}")
    
    def generate_monthly_pivot_table(self, df):
        """Generate a monthly pivot table with Amount, Count, and Average for each subcategory"""
        try:
            import pandas as pd
            from datetime import datetime
            
            # Make sure we have the required columns
            if 'Date' not in df.columns or 'My Cat' not in df.columns or 'Amount' not in df.columns:
                print("Required columns (Date, My Cat, Amount) not found in DataFrame")
                return pd.DataFrame()
            
            # Create a copy and filter out uncategorized transactions
            pivot_df = df.copy()
            pivot_df = pivot_df[pivot_df['My Cat'].notna()]  # Remove rows with NaN categories
            
            # Convert date to month-year format
            pivot_df['Month'] = pivot_df['Date'].dt.strftime('%Y-%m')
            
            # Initialize the result DataFrame with months as index
            months = sorted(pivot_df['Month'].unique())
            result_df = pd.DataFrame(index=months)
            
            # Get unique categories
            categories = sorted(pivot_df['My Cat'].unique())
            
            # For each category, calculate monthly stats
            for category in categories:
                category_df = pivot_df[pivot_df['My Cat'] == category]
                
                # Group by month and calculate stats
                monthly_stats = category_df.groupby('Month').agg({
                    'Amount': ['sum', 'count', 'mean']
                })
                
                # Flatten column names
                monthly_stats.columns = [f"{category}_{stat}" for col, stat in monthly_stats.columns]
                
                # Join with result DataFrame
                result_df = result_df.join(monthly_stats)
            
            # Fill NaN values with 0
            result_df = result_df.fillna(0)
            
            # Sort index by date
            result_df = result_df.sort_index()
            
            return result_df
            
        except Exception as e:
            print(f"Error generating monthly pivot table: {e}")
            import traceback
            import pandas as pd
            traceback.print_exc()
            return pd.DataFrame()

    def generate_report_charts(self):
        """Generate and display charts in the UI"""
        try:
            if not self.current_report_data:
                return
            
            # Clear existing charts
            self.clear_report_charts()
            
            # Find pie chart container in UI
            pie_chart_widget = getattr(self.ui_dialog, 'pieChartWidget_2', None)
            
            # Generate pie chart
            if pie_chart_widget:
                self.pie_chart_canvas = self.report_generator.create_category_pie_chart(
                    self.current_report_data, pie_chart_widget
                )
                
                # Add canvas to widget layout
                if pie_chart_widget.layout() is None:
                    from PyQt5.QtWidgets import QVBoxLayout
                    layout = QVBoxLayout(pie_chart_widget)
                    pie_chart_widget.setLayout(layout)
                else:
                    # Clear existing layout
                    layout = pie_chart_widget.layout()
                    while layout.count():
                        child = layout.takeAt(0)
                        if child.widget():
                            child.widget().deleteLater()
                
                pie_chart_widget.layout().addWidget(self.pie_chart_canvas)
                print("✅ Pie chart generated")
            else:
                print("pieChartWidget not found in UI")
                
        except Exception as e:
            print(f"Error generating charts: {e}")
            import traceback
            traceback.print_exc()
    
    def _populate_monthly_pivot_qtablewidget(self, table_widget, df):
        """Populate a QTableWidget with monthly pivot DataFrame data"""
        try:
            from PyQt5.QtWidgets import QTableWidgetItem
            from PyQt5.QtCore import Qt
            from PyQt5.QtGui import QColor
            
            if df.empty:
                table_widget.setRowCount(0)
                table_widget.setColumnCount(0)
                return
            
            # Set dimensions
            table_widget.setRowCount(len(df))
            table_widget.setColumnCount(len(df.columns))
            
            # Create custom headers for the pivot table
            headers = []
            for col in df.columns:
                if col == 'Month':
                    headers.append('Month')
                elif col.endswith('_Amount'):
                    category = col.replace('_Amount', '')
                    headers.append(f'{category}\nAmount (£)')
                elif col.endswith('_Count'):
                    category = col.replace('_Count', '')
                    headers.append(f'{category}\nCount')
                elif col.endswith('_Average'):
                    category = col.replace('_Average', '')
                    headers.append(f'{category}\nAverage (£)')
                else:
                    headers.append(col)
            
            table_widget.setHorizontalHeaderLabels(headers)
            
            # Populate data with proper formatting
            for row in range(len(df)):
                for col in range(len(df.columns)):
                    value = df.iloc[row, col]
                    col_name = df.columns[col]
                    
                    # Handle different data types and formatting
                    import pandas as pd
                    if pd.isna(value):
                        display_value = ""
                    elif col_name == 'Month':
                        # Month column - display as text
                        display_value = str(value)
                    elif col_name.endswith('_Amount') or col_name.endswith('_Average'):
                        # Amount and Average columns - format as currency
                        try:
                            if float(value) == 0:
                                display_value = "£0.00"
                            else:
                                display_value = f"£{float(value):,.2f}"
                        except (ValueError, TypeError):
                            display_value = str(value)
                    elif col_name.endswith('_Count'):
                        # Count columns - display as integer
                        try:
                            if int(float(value)) == 0:
                                display_value = "0"
                            else:
                                display_value = f"{int(float(value)):,}"
                        except (ValueError, TypeError):
                            display_value = str(value)
                    else:
                        # Default - display as string
                        display_value = str(value)
                    
                    # Create item and set it
                    item = QTableWidgetItem(display_value)
                    
                    # Set alignment
                    if col_name == 'Month':
                        item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                    else:
                        item.setTextAlignment(ALIGN_RIGHT | ALIGN_VCENTER)
                    
                    # Add background coloring for better readability
                    if col_name.endswith('_Amount'):
                        # Light green for amounts
                        try:
                            if float(value) > 0:
                                item.setBackground(QColor(240, 255, 240))  # Very light green
                            elif float(value) < 0:
                                item.setBackground(QColor(255, 240, 240))  # Very light red
                        except:
                            pass
                    elif col_name.endswith('_Count'):
                        # Light blue for counts
                        try:
                            if int(float(value)) > 0:
                                item.setBackground(QColor(240, 248, 255))  # Very light blue
                        except:
                            pass
                    elif col_name.endswith('_Average'):
                        # Light yellow for averages
                        try:
                            if float(value) != 0:
                                item.setBackground(QColor(255, 255, 240))  # Very light yellow
                        except:
                            pass
                    
                    table_widget.setItem(row, col, item)
            
            # Auto-resize columns to content
            table_widget.resizeColumnsToContents()
            
            # Set minimum column widths for readability
            for col in range(table_widget.columnCount()):
                if table_widget.columnWidth(col) < 80:
                    table_widget.setColumnWidth(col, 80)
            
            # Make table read-only
            table_widget.setEditTriggers(table_widget.NoEditTriggers)
            
            # Enable sorting
            table_widget.setSortingEnabled(True)
            
            # Set alternating row colors for better readability
            table_widget.setAlternatingRowColors(True)
            
            print(f"✅ Monthly pivot QTableWidget populated with {len(df)} months")
            
        except Exception as e:
            print(f"Error populating monthly pivot QTableWidget: {e}")
            import traceback
            traceback.print_exc()

    def _populate_qtablewidget(self, table_widget, df):
        """Populate a QTableWidget with DataFrame data"""
        try:
            from PyQt5.QtWidgets import QTableWidgetItem
            from PyQt5.QtCore import Qt
            
            # Set dimensions
            table_widget.setRowCount(len(df))
            table_widget.setColumnCount(len(df.columns))
            
            # Set headers
            table_widget.setHorizontalHeaderLabels(df.columns.tolist())
            
            # Populate data
            for row in range(len(df)):
                for col in range(len(df.columns)):
                    value = df.iloc[row, col]
                    
                    # Handle different data types and formatting
                    import pandas as pd
                    if pd.isna(value):
                        display_value = ""
                    elif col == 0:  # Category column
                        display_value = str(value)
                    elif 'Amount' in df.columns[col] or 'Total' in df.columns[col]:
                        # Amount columns - handle numeric values
                        if isinstance(value, str):
                            # If it's already a formatted string, use it as is
                            display_value = value
                        else:
                            # Format numeric value as currency
                            try:
                                display_value = f"£{float(value):,.2f}"
                            except (ValueError, TypeError):
                                display_value = str(value)
                    elif 'Count' in df.columns[col]:
                        # Count columns - display as integer
                        try:
                            display_value = f"{int(float(value)):,}"
                        except (ValueError, TypeError):
                            display_value = str(value)
                    elif 'Percentage' in df.columns[col] or '%' in str(value):
                        # Percentage columns - handle percentage values
                        if isinstance(value, str) and '%' in value:
                            display_value = value
                        else:
                            try:
                                display_value = f"{float(value):.1f}%"
                            except (ValueError, TypeError):
                                display_value = str(value)
                    else:
                        # Default - display as string
                        display_value = str(value)
                    
                    # Create item and set it
                    item = QTableWidgetItem(display_value)
                    
                    # Make numeric columns right-aligned
                    if col > 0:  # Not the category column
                        item.setTextAlignment(ALIGN_RIGHT | ALIGN_VCENTER)
                    
                    table_widget.setItem(row, col, item)
            
            # Auto-resize columns to content
            table_widget.resizeColumnsToContents()
            
            # Make table read-only
            table_widget.setEditTriggers(table_widget.NoEditTriggers)
            
            # Enable sorting
            table_widget.setSortingEnabled(True)
            
            print(f"✅ QTableWidget populated with {len(df)} rows and {len(df.columns)} columns")
            
        except Exception as e:
            print(f"Error populating QTableWidget: {e}")
            import traceback
            traceback.print_exc()
    
    def clear_report_charts(self):
        """Clear existing charts from the UI"""
        try:
            if self.pie_chart_canvas:
                self.pie_chart_canvas.deleteLater()
                self.pie_chart_canvas = None
                
            if self.bar_chart_canvas:
                self.bar_chart_canvas.deleteLater()
                self.bar_chart_canvas = None
                
        except Exception as e:
            print(f"Error clearing charts: {e}")
    
    def refresh_report(self):
        """Refresh the current report with updated data"""
        try:
            print("Refreshing report...")
            self.generate_report()
            
        except Exception as e:
            print(f"Error refreshing report: {e}")
    
    def export_report(self):
        """Export current report to file"""
        try:
            if not hasattr(self, 'report_generator') or not self.current_report_data:
                print("No report data to export. Please generate a report first.")
                return

            # Generate monthly pivot data for export
            data_source = self.filtered_df if self.filtered_df is not None else self.full_df
            monthly_pivot_data = None
            if data_source is not None and not data_source.empty:
                monthly_pivot_data = self.generate_monthly_pivot_table(data_source)

            # Get export filepath
            from PyQt5.QtWidgets import QFileDialog, QMessageBox
            filepath, _ = QFileDialog.getSaveFileName(self, "Export Excel Spreadsheet", "financial_report.xlsx", "Excel Files (*.xlsx)")
            if not filepath:
                print("Export cancelled")
                return
            if not filepath.lower().endswith('.xlsx'):
                filepath += '.xlsx'
            print(f"Exporting report to: {filepath}")

            # Extract UI filter dates
            ui_filter_start_date = pd.to_datetime(self.ui_dialog.dateEditFrom_2.date().toPyDate())
            ui_filter_end_date = pd.to_datetime(self.ui_dialog.dateEditTo_2.date().toPyDate())
            success = self.report_generator.export_to_excel(
                self.current_report_data,
                filepath,
                monthly_pivot_data=monthly_pivot_data,
                source_data=data_source,
                ui_filter_start_date=ui_filter_start_date,
                ui_filter_end_date=ui_filter_end_date
            )
            if success:
                print(f"✅ Report exported successfully to {filepath}")
                message = f"Report exported successfully to:\n{filepath}"
                QMessageBox.information(self, "Export Successful", message)
            else:
                print(f"❌ Failed to export report")
                QMessageBox.warning(
                    self,
                    "Export Failed",
                    f"Failed to export report to:\n{filepath}\n\nPlease check the file path and try again."
                )
        except Exception as e:
            print(f"Error exporting report: {e}")
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(
                self,
                "Export Error",
                f"An error occurred while exporting:\n{str(e)}"
            )
            # Generate monthly pivot data
            data_source = self.filtered_df if self.filtered_df is not None else self.full_df
            
            if data_source is None or data_source.empty:
                print("No data available for monthly pivot export")
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.warning(
                    self,
                    "No Data",
                    "No data available for export.\nPlease import transactions and apply filters first."
                )
                return
            
            monthly_pivot_data = self.generate_monthly_pivot_table(data_source)
            
            if monthly_pivot_data is None or monthly_pivot_data.empty:
                print("No categorized data available for monthly pivot export")
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.warning(
                    self,
                    "No Categorized Data",
                    "No categorized transactions found.\nPlease categorize some transactions first."
                )
                return
            
            # Get export filepath
            from PyQt5.QtWidgets import QFileDialog
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"monthly_breakdown_{timestamp}.xlsx"
            
            filepath, _ = QFileDialog.getSaveFileName(
                self,
                "Export Monthly Breakdown",
                default_filename,
                "Excel Files (*.xlsx);;All Files (*)"
            )
            
            if not filepath:
                print("Export cancelled")
                return
            
            if not filepath.endswith('.xlsx'):
                filepath += '.xlsx'
            
            print(f"Exporting monthly pivot table to: {filepath}")
            
            # Use ReportGenerator for consistent Excel export with category analysis
            try:
                # Create a minimal summary data structure for the ReportGenerator
                basic_summary = {
                    'date_range': f"{data_source['Date'].min().strftime('%Y-%m-%d')} to {data_source['Date'].max().strftime('%Y-%m-%d')}",
                    'total_transactions': len(data_source),
                    'categorized_transactions': len(data_source[data_source['My Cat'].notna() & (data_source['My Cat'].str.strip() != '')]),
                    'uncategorized_count': len(data_source[(data_source['My Cat'].isna()) | (data_source['My Cat'].str.strip() == '')]),
                    'total_amount': data_source['Amount'].sum(),
                    'categories_count': data_source['My Cat'].nunique()
                }
                
                # Use ReportGenerator export method which includes category analysis
                # Extract UI filter dates
                ui_filter_start_date = pd.to_datetime(self.ui_dialog.dateEditFrom_2.date().toPyDate())
                ui_filter_end_date = pd.to_datetime(self.ui_dialog.dateEditTo_2.date().toPyDate())

                success = self.report_generator.export_to_excel(
                    basic_summary,
                    filepath,
                    monthly_pivot_data=monthly_pivot_data,
                    source_data=data_source,
                    ui_filter_start_date=ui_filter_start_date,
                    ui_filter_end_date=ui_filter_end_date
                )
                
                if success:
                    print(f"✅ Monthly pivot table exported successfully to {filepath}")
                    
                    # Show success message
                    from PyQt5.QtWidgets import QMessageBox
                    QMessageBox.information(
                        self,
                        "Export Successful",
                        f"""Monthly breakdown exported successfully to:
{filepath}

Total months: {len(monthly_pivot_data)}
Categories: {len([col for col in monthly_pivot_data.columns if col.endswith('_Amount')])}
Plus category analysis sheets with transaction details and charts!"""
                    )
                else:
                    print(f"❌ Failed to export monthly pivot table")
                    from PyQt5.QtWidgets import QMessageBox
                    QMessageBox.warning(
                        self,
                        "Export Failed",
                        f"Failed to export monthly breakdown to:\n{filepath}\n\nPlease check the file path and try again."
                    )
                
            except Exception as e:
                print(f"Error exporting monthly pivot table: {e}")
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.critical(
                    self,
                    "Export Error",
                    f"Failed to export monthly breakdown:\n{str(e)}"
                )
    
    def _format_monthly_pivot_for_excel_export(self, pivot_df):
        """Format monthly pivot table specifically for Excel export"""
        try:
            export_df = pivot_df.copy()
            
            # Format currency and count columns
            for col in export_df.columns:
                if col == 'Month':
                    continue
                elif col.endswith('_Amount') or col.endswith('_Average'):
                    # Format as currency
                    export_df[col] = export_df[col].apply(lambda x: f"£{x:,.2f}" if pd.notna(x) and x != 0 else "£0.00")
                elif col.endswith('_Count'):
                    # Format as integer
                    export_df[col] = export_df[col].apply(lambda x: f"{int(x):,}" if pd.notna(x) and x != 0 else "0")
            
            # Rename headers for better Excel display with sanitization
            new_columns = []
            for col in export_df.columns:
                if col == 'Month':
                    new_columns.append('Month')
                elif col.endswith('_Amount'):
                    category = col.replace('_Amount', '')
                    # Sanitize category name for Excel
                    sanitized_category = self._sanitize_excel_column_name(category)
                    new_columns.append(f'{sanitized_category} - Amount')
                elif col.endswith('_Count'):
                    category = col.replace('_Count', '')
                    # Sanitize category name for Excel
                    sanitized_category = self._sanitize_excel_column_name(category)
                    new_columns.append(f'{sanitized_category} - Count')
                elif col.endswith('_Average'):
                    category = col.replace('_Average', '')
                    # Sanitize category name for Excel
                    sanitized_category = self._sanitize_excel_column_name(category)
                    new_columns.append(f'{sanitized_category} - Average')
                else:
                    # Sanitize any other column names too
                    sanitized_col = self._sanitize_excel_column_name(col)
                    new_columns.append(sanitized_col)
            
            export_df.columns = new_columns
            
            return export_df
            
        except Exception as e:
            print(f"Error formatting pivot table for Excel export: {e}")
            import traceback
            traceback.print_exc()
            return pivot_df
    
    def _sanitize_excel_column_name(self, name):
        """Sanitize column names for Excel compatibility"""
        try:
            if not name or pd.isna(name):
                return "Unknown"
            
            # Convert to string and handle problematic characters
            sanitized = str(name)
            
            # Replace or remove characters that cause issues in Excel
            # Excel doesn't like certain characters in column names
            invalid_chars = ['[', ']', '*', '?', ':', '\\', '/', '\'']
            for char in invalid_chars:
                sanitized = sanitized.replace(char, '_')
            
            # Remove leading/trailing whitespace
            sanitized = sanitized.strip()
            
            # Ensure the name isn't empty after sanitization
            if not sanitized:
                sanitized = "Unknown"
            
            # Limit length to reasonable size (Excel has a 255 character limit)
            if len(sanitized) > 100:
                sanitized = sanitized[:97] + "..."
            
            return sanitized
            
        except Exception as e:
            print(f"Error sanitizing column name '{name}': {e}")
            return "Unknown"
    
    def show_no_data_message(self):
        """Show message when no data is available for reporting"""
        try:
            if hasattr(self.ui_dialog, 'reportSummaryLabel_2'):
                self.ui_dialog.reportSummaryLabel_2.setText(
                    "No data available for reporting.\n"
                    "Please import transactions and apply filters to generate reports."
                )
            
            # Clear any existing charts
            self.clear_report_charts()
            
            print("No data available for reporting")
            
        except Exception as e:
            print(f"Error showing no data message: {e}")
    
    def auto_refresh_report_on_tab_switch(self):
        """Auto-refresh report when switching to reports tab"""
        try:
            # Check if we have data and report functionality
            if (hasattr(self, 'report_generator') and 
                (self.filtered_df is not None or self.full_df is not None)):
                
                # Auto-generate report if we have data but no current report
                if not self.current_report_data:
                    print("Auto-generating report for reports tab...")
                    self.generate_report()
                
        except Exception as e:
            print(f"Error auto-refreshing report: {e}")

    def closeEvent(self, event):
        """
        Handle application close event - check for unsaved changes.
        """
        if self.has_unsaved_changes():
            from PyQt5.QtWidgets import QMessageBox
            
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Warning)
            msg_box.setWindowTitle("Unsaved Changes")
            msg_box.setText("You have unsaved changes that will be lost.")
            msg_box.setInformativeText("Do you want to save your changes before closing?")
            msg_box.setStandardButtons(QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
            msg_box.setDefaultButton(QMessageBox.Save)
            
            result = msg_box.exec_()
            
            if result == QMessageBox.Save:
                # User wants to save first
                self.save_action()
                # Check if save was successful by seeing if changes still exist
                if self.has_unsaved_changes():
                    # Save was cancelled or failed, don't close
                    event.ignore()
                    return
            elif result == QMessageBox.Cancel:
                # User cancelled the close operation
                event.ignore()
                return
            # If Discard was chosen, proceed with closing
        
        # Accept the close event
        event.accept()

    def show_from_date_calendar(self):
        """Show calendar widget for From date selection"""
        self._show_date_calendar(self.ui_dialog.dateEditFrom_2, "Select From Date")

    def show_to_date_calendar(self):
        """Show calendar widget for To date selection"""
        self._show_date_calendar(self.ui_dialog.dateEditTo_2, "Select To Date")

    def _show_date_calendar(self, date_edit_widget, title):
        """Show a calendar widget and update the corresponding QDateEdit widget when date is selected"""
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QCalendarWidget, QPushButton, QHBoxLayout
        from PyQt5.QtCore import QDate, Qt
        
        try:
            # Create a modal dialog
            calendar_dialog = QDialog(self)
            calendar_dialog.setWindowTitle(title)
            calendar_dialog.setModal(True)
            calendar_dialog.resize(420, 380)  # Slightly larger to accommodate better navigation
            
            # Set window flags to make it look more like a popup
            calendar_dialog.setWindowFlags(Qt.Dialog | Qt.WindowCloseButtonHint)
            
            # Create layout
            layout = QVBoxLayout(calendar_dialog)
            layout.setContentsMargins(10, 10, 10, 10)
            layout.setSpacing(10)
            
            # Create calendar widget
            calendar = QCalendarWidget()
            
            # Set current date to the date currently in the QDateEdit widget
            current_date = date_edit_widget.date()
            calendar.setSelectedDate(current_date)
            
            # Enable grid and week numbers for better usability
            calendar.setGridVisible(True)
            calendar.setVerticalHeaderFormat(QCalendarWidget.ISOWeekNumbers)
            
            # Style the calendar
            calendar.setStyleSheet("""
                QCalendarWidget {
                    font-size: 12px;
                    background-color: white;
                    border: 1px solid #c0c0c0;
                }
                /* Navigation bar styling */
                QCalendarWidget QWidget#qt_calendar_navigationbar {
                    background-color: #4a90e2;
                    border-bottom: 2px solid #357abd;
                    padding: 4px;
                    min-height: 40px;
                }
                /* Month and year buttons styling */
                QCalendarWidget QToolButton {
                    color: white;
                    background-color: #4a90e2;
                    border: 1px solid #357abd;
                    border-radius: 4px;
                    font-size: 13px;
                    font-weight: bold;
                    padding: 6px 12px;
                    margin: 2px;
                    min-width: 80px;
                    min-height: 28px;
                }
                QCalendarWidget QToolButton:hover {
                    background-color: #357abd;
                    border-color: #2968a3;
                }
                QCalendarWidget QToolButton:pressed {
                    background-color: #2968a3;
                    border-color: #1f5582;
                }
                /* Navigation arrow buttons */
                QCalendarWidget QToolButton#qt_calendar_prevmonth,
                QCalendarWidget QToolButton#qt_calendar_nextmonth {
                    min-width: 32px;
                    min-height: 32px;
                    border-radius: 16px;
                    padding: 4px;
                    font-size: 14px;
                    font-weight: bold;
                }
                /* Month/Year selection buttons */
                QCalendarWidget QToolButton#qt_calendar_monthbutton,
                QCalendarWidget QToolButton#qt_calendar_yearbutton {
                    min-width: 100px;
                    min-height: 32px;
                    font-size: 14px;
                    font-weight: bold;
                    text-align: center;
                }
                /* Calendar table styling */
                QCalendarWidget QTableView {
                    selection-background-color: #3daee9;
                    selection-color: white;
                    background-color: white;
                    alternate-background-color: #f5f5f5;
                    gridline-color: #e0e0e0;
                    font-size: 11px;
                }
                /* Day cells */
                QCalendarWidget QAbstractItemView:enabled {
                    font-size: 11px;
                    color: black;
                }
                QCalendarWidget QAbstractItemView:disabled {
                    color: #c0c0c0;
                }
                /* Weekend styling */
                QCalendarWidget QTableView QTableCornerButton::section {
                    background-color: #f0f0f0;
                    border: 1px solid #c0c0c0;
                }
            """)
            
            layout.addWidget(calendar)
            
            # Create button layout
            button_layout = QHBoxLayout()
            button_layout.setSpacing(10)
            
            # Create buttons
            ok_button = QPushButton("✓ OK")
            cancel_button = QPushButton("✗ Cancel")
            today_button = QPushButton("📅 Today")
            
            # Style buttons
            button_style = """
                QPushButton {
                    min-width: 80px;
                    min-height: 32px;
                    font-size: 11px;
                    padding: 6px 12px;
                    border: 1px solid #c0c0c0;
                    border-radius: 4px;
                    background-color: #f8f8f8;
                }
                QPushButton:hover {
                    background-color: #e8e8e8;
                    border-color: #a0a0a0;
                }
                QPushButton:pressed {
                    background-color: #d8d8d8;
                    border-color: #808080;
                }
            """
            
            ok_button_style = button_style + """
                QPushButton {
                    background-color: #4a90e2;
                    color: white;
                    border-color: #357abd;
                }
                QPushButton:hover {
                    background-color: #357abd;
                    border-color: #2968a3;
                }
                QPushButton:pressed {
                    background-color: #2968a3;
                }
            """
            
            ok_button.setStyleSheet(ok_button_style)
            cancel_button.setStyleSheet(button_style)
            today_button.setStyleSheet(button_style)
            
            # Add buttons to layout
            button_layout.addWidget(today_button)
            button_layout.addStretch()  # Add space between today and ok/cancel
            button_layout.addWidget(ok_button)
            button_layout.addWidget(cancel_button)
            
            layout.addLayout(button_layout)
            
            # Connect button signals
            def on_ok_clicked():
                """Apply selected date to the QDateEdit widget"""
                selected_date = calendar.selectedDate()
                date_edit_widget.setDate(selected_date)
                calendar_dialog.accept()
                
            def on_cancel_clicked():
                """Close dialog without applying changes"""
                calendar_dialog.reject()
                
            def on_today_clicked():
                """Set calendar to today's date"""
                today = QDate.currentDate()
                calendar.setSelectedDate(today)
            
            # Connect double-click on calendar to OK action
            def on_date_activated(date):
                """Handle double-click on calendar date"""
                date_edit_widget.setDate(date)
                calendar_dialog.accept()
            
            calendar.activated.connect(on_date_activated)
            ok_button.clicked.connect(on_ok_clicked)
            cancel_button.clicked.connect(on_cancel_clicked)
            today_button.clicked.connect(on_today_clicked)
            
            # Set default button
            ok_button.setDefault(True)
            
            # Center the dialog on the parent window
            if self:
                parent_rect = self.geometry()
                dialog_rect = calendar_dialog.geometry()
                center_x = parent_rect.x() + (parent_rect.width() - dialog_rect.width()) // 2
                center_y = parent_rect.y() + (parent_rect.height() - dialog_rect.height()) // 2
                calendar_dialog.move(center_x, center_y)
            
            # Show the dialog
            result = calendar_dialog.exec_()
            
            # Optional: Trigger filter change if date was actually changed
            if result == QDialog.Accepted:
                print(f"Date selected: {date_edit_widget.date().toString('dd/MM/yyyy')}")
                
        except Exception as e:
            print(f"Error showing calendar dialog: {e}")
            import traceback
            traceback.print_exc()


class saveInterface(QDialog, Ui_SaveDialog):
    def __init__(self):
        super().__init__()
        self.setupUi(self)  # Set up the UI

        sayHello()

        # Connect the button to the save function
        self.saveButton.clicked.connect(self.save_as_ods)
        self.readSheetButton.clicked.connect(self.pickSpreadSheet)

    def pickSpreadSheet(self):
        # Open a file dialog to select the save location and filename
        file_path, _ = QFileDialog.getOpenFileName(
            self,                          # Parent window
            "Open File",                   # Dialog title
            "",                            # Default directory (empty for current directory)
            "OpenDocument Spreadsheet (*.ods)"  # File filter
        )

        if file_path:
            # Ensure the file has the correct extension
            if not file_path.endswith(".ods"):
                file_path += ".ods"

            print(f"File opened successfully: {file_path}")

            try:

                df_sheet = open_ods_sheet(file_path, SHEET_NAME)
                if df_sheet is not None and not df_sheet.empty:
                    print(f"DataFrame loaded with {len(df_sheet)} rows and {len(df_sheet.columns)} columns.")
                    print(df_sheet.dtypes)  # Show each column's data type
                firstDate = "03/06/2023"
                lastDate = "03/07/2024"
                start_date = datetime.strptime(firstDate, "%d/%m/%Y").date()
                end_date = datetime.strptime(lastDate, "%d/%m/%Y").date()


                read_sheet_data(df_sheet)
                print("Data read successfully.")

                class MyDialog(QDialog, Ui_Dialog):
                    def __init__(self):
                        super().__init__()
                        self.setupUi(self)

                        self.mainDF = df_sheet
                        # (self.mainDF, self.mainTable)
                        show_dataframe_in_table(self.mainDF, self.mainTable, mode="highlight_negative", main_window=self)

                    




                mainWindow = MyDialog()
                mainWindow.show()
                # Keep a reference to prevent garbage collection
                self.child_dialog = mainWindow

            except Exception as e:
                print(f"pickSpreadSheet: {e}")



                

    def save_as_ods(self):
        # Open a file dialog to select the save location and filename
        file_path, _ = QFileDialog.getSaveFileName(
            self,                          # Parent window
            "Save File",                   # Dialog title
            "",                            # Default directory (empty for current directory)
            "OpenDocument Spreadsheet (*.ods)"  # File filter
        )

        if file_path:
            # Ensure the file has the correct extension
            if not file_path.endswith(".ods"):
                file_path += ".ods"


            open_ods_sheet(file_path, SHEET_NAME)
            """

            # Example data to save (replace with your data)
            data = {
                "Name": ["Alice", "Bob", "Charlie"],
                "Age": [25, 30, 35],
                "City": ["New York", "London", "Paris"]
            }

            # Convert the data to a pandas DataFrame
            df = pd.DataFrame(data)

            # Save the DataFrame to an .ods file
            try:
                df.to_excel(file_path, engine="odf", index=False)

                open_ods_sheet(file_path, "Sheetsss1")

                print(f"File saved successfully: {file_path}")
            except Exception as e:
                print(f"Error saving file: {e}")

            """
def load_dataframe(self, df):
    """Load a pandas DataFrame into the view with sorting/filtering support"""
    self.df = df
    
    # Clear existing data
    self.source_model.clear()
    
    # Set headers
    self.source_model.setHorizontalHeaderLabels(df.columns.tolist())
    
    # Populate model
    for _, row in df.iterrows():
        items = [QStandardItem(str(val)) for val in row]
        for item in items:
            item.setEditable(False)  # Make items non-editable
        self.source_model.appendRow(items)
    
    # Enable sorting
    self.mainTable.setSortingEnabled(True)
    
    # Set filter properties
    self.proxy_model.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    self.proxy_model.setFilterKeyColumn(-1)  # Filter all columns

def set_filter_column(self, column_index):
    """Set filtering to a specific column"""
    self.proxy_model.setFilterKeyColumn(column_index)

def set_case_sensitive_filtering(self, sensitive):
    """Toggle case sensitivity"""
    sensitivity = Qt.CaseSensitivity.CaseSensitive if sensitive else Qt.CaseSensitivity.CaseInsensitive
    self.proxy_model.setFilterCaseSensitivity(sensitivity)

def get_selected_rows(self):
    """Get the currently selected rows in the DataFrame"""
    selected = self.mainTable.selectionModel().selectedRows()
    source_rows = [self.proxy_model.mapToSource(index).row() for index in selected]
    return self.df.iloc[source_rows]

def apply_filter(self, text):
    """Apply filter based on user input"""
    self.proxy_model.setFilterFixedString(text)
    
    # Optional: Expand all visible rows if using tree-like structure
    if hasattr(self.mainTable, 'expandAll'):
        self.mainTable.expandAll()

def load_data_to_table(df, table_view):
    model = QStandardItemModel()
    model.setHorizontalHeaderLabels(df.columns.tolist())
    
    for _, row in df.iterrows():
        items = [QStandardItem(str(val)) for val in row]
        for item in items:
            item.setEditable(False)  # Disable editing
        model.appendRow(items)
    
    table_view.setModel(model)
    
def open_ods_sheet(file_path, sheet_name):
    """
    Opens an .ods file and returns the specified sheet.
    :param file_path: Path to the .ods file.
    :param sheet_name: Name of the sheet to access.
    :return: The specified sheet as an ezodf.Sheet object.
    """
    try:
        print("Opening .ods file...")
        # df = pd.read_excel(file_path, sheet_name=sheet_name, engine="odf")
        df = pd.read_excel(
            file_path,
            sheet_name=sheet_name,
            engine="odf",
            converters={
                "Date": lambda x: pd.to_datetime(str(x), errors="coerce").date() if x is not None and str(x).strip() != '' else None
            }
        )
         # Create new column with datetime.date values
        df["DateTime_Date"] = df["Date"].apply(
            lambda x: x if isinstance(x, date) else (pd.to_datetime(x, errors="coerce").date() if pd.notnull(x) else None)
        )
        return df

        # If the sheet is not found, raise an error
        raise ValueError(f"Sheet '{sheet_name}' not found in the document.")

    except Exception as e:
        print(f"Error opening .ods file: {e}")
        return None


def delete_pycache(directory):
    for root, dirs, files in os.walk(directory):
        if "__pycache__" in dirs:
            shutil.rmtree(os.path.join(root, "__pycache__"))
            print(f"Deleted: {os.path.join(root, '__pycache__')}")






if __name__ == "__main__":
    project_root = os.path.dirname(os.path.abspath(__file__))
    delete_pycache(project_root)
    app = QApplication([])
    # window = saveInterface()
    window = MainWindow()  # Use the new MainWindow class
    window.show()
    app.exec_()





"""
class MyApp(QDialog, Ui_Dialog):
    def __init__(self):
        super().__init__()
        self.setupUi(self)  # Set up the UI

        # Connect the button click to the color picker function
        self.colorPickerButton.clicked.connect(self.pick_color)

    def pick_color(self):
        # Open a color picker dialog
        color = QColorDialog.getColor()

        # If a color is selected, display its hex code in the QLineEdit
        if color.isValid():
            self.colorDisplay.setText(color.name())  # Display hex code (e.g., "#ff0000")

if __name__ == "__main__":
    app = QApplication([])
    window = MyApp()
    window.show()
    app.exec_()"
"""