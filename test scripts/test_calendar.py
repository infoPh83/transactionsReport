#!/usr/bin/env python3
"""
Test script for calendar widget functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication, QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QDateEdit, QLabel
from PyQt5.QtCore import QDate

def test_calendar_widget():
    """Test the calendar widget implementation"""
    
    app = QApplication(sys.argv)
    
    # Create a test dialog
    dialog = QDialog()
    dialog.setWindowTitle("Calendar Widget Test")
    dialog.resize(400, 200)
    
    layout = QVBoxLayout(dialog)
    
    # Add some labels and date edit widgets
    layout.addWidget(QLabel("From Date:"))
    dateEditFrom = QDateEdit()
    dateEditFrom.setDisplayFormat("dd/MM/yyyy")
    dateEditFrom.setDate(QDate.currentDate())
    layout.addWidget(dateEditFrom)
    
    layout.addWidget(QLabel("To Date:"))
    dateEditTo = QDateEdit()
    dateEditTo.setDisplayFormat("dd/MM/yyyy")
    dateEditTo.setDate(QDate.currentDate())
    layout.addWidget(dateEditTo)
    
    # Add buttons to trigger calendar
    button_layout = QHBoxLayout()
    
    dateFromButton = QPushButton("📅 Select From Date")
    dateToButton = QPushButton("📅 Select To Date")
    
    button_layout.addWidget(dateFromButton)
    button_layout.addWidget(dateToButton)
    layout.addLayout(button_layout)
    
    # Calendar functionality (simplified version of the main implementation)
    def show_calendar_for_widget(date_edit_widget, title):
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QCalendarWidget, QPushButton, QHBoxLayout
        
        calendar_dialog = QDialog(dialog)
        calendar_dialog.setWindowTitle(title)
        calendar_dialog.setModal(True)
        calendar_dialog.resize(420, 380)  # Updated size
        
        cal_layout = QVBoxLayout(calendar_dialog)
        
        calendar = QCalendarWidget()
        calendar.setSelectedDate(date_edit_widget.date())
        calendar.setGridVisible(True)
        calendar.setVerticalHeaderFormat(QCalendarWidget.ISOWeekNumbers)
        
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
        """)
        
        cal_layout.addWidget(calendar)
        
        cal_button_layout = QHBoxLayout()
        ok_button = QPushButton("OK")
        cancel_button = QPushButton("Cancel")
        today_button = QPushButton("Today")
        
        cal_button_layout.addWidget(today_button)
        cal_button_layout.addStretch()
        cal_button_layout.addWidget(ok_button)
        cal_button_layout.addWidget(cancel_button)
        cal_layout.addLayout(cal_button_layout)
        
        def on_ok():
            date_edit_widget.setDate(calendar.selectedDate())
            calendar_dialog.accept()
            
        def on_today():
            calendar.setSelectedDate(QDate.currentDate())
            
        def on_date_activated(date):
            date_edit_widget.setDate(date)
            calendar_dialog.accept()
        
        calendar.activated.connect(on_date_activated)
        ok_button.clicked.connect(on_ok)
        cancel_button.clicked.connect(lambda: calendar_dialog.reject())
        today_button.clicked.connect(on_today)
        
        calendar_dialog.exec_()
    
    # Connect buttons
    dateFromButton.clicked.connect(lambda: show_calendar_for_widget(dateEditFrom, "Select From Date"))
    dateToButton.clicked.connect(lambda: show_calendar_for_widget(dateEditTo, "Select To Date"))
    
    # Add close button
    close_button = QPushButton("Close")
    close_button.clicked.connect(dialog.accept)
    layout.addWidget(close_button)
    
    dialog.show()
    
    print("✅ Calendar test dialog created")
    print("📅 Click the calendar buttons to test the functionality")
    print(f"📆 Current dates display format: {dateEditFrom.displayFormat()}")
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    test_calendar_widget()
