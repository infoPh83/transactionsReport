import csv
from datetime import datetime, date, timedelta
import uno  # This import is necessary for LibreOffice connection
import uuid
import os
import sys
import json
import matplotlib
matplotlib.use('Agg')  # Force matplotlib to use the Agg backend
import matplotlib.pyplot as plt
from collections import defaultdict
from typing import Set, Dict, List
import re
import time

# COMPATIBLE VERSIONS WITH LIBREOFFICE PYTHON 3.10.16
# python -m pip install numpy==1.23.5
# python -m pip install matplotlib==3.5.3


# Set the correct script directory
script_dir = r"C:/Users/simon/AppData/Roaming/LibreOffice/4/user/Scripts/python"

# Add the script directory to sys.path if it's not already there
if (script_dir not in sys.path):
    sys.path.append(script_dir)

# String in dd/mm/aaaa format
firstDateEver = "01/01/0001"
lastDateEver = "31/12/9999"
# Convert the string to a datetime.date object
BEGINNING_OF_TIME = datetime.strptime(firstDateEver, "%d/%m/%Y").date()
END_OF_TIME = datetime.strptime(lastDateEver, "%d/%m/%Y").date()


# Debug mode disabled by default
debugMode = False

# Mapping between account_type and CSV type/description
CSV_TYPE_MAPPING = {
    1: {
        "csvType": "MonzoGBP2025",
        "description": "Monzo GBP Statement (2025 format)",
    },
    2: {
        "csvType": "StarlingGBP2025",
        "description": "Starling GBP Statement (2025 format)",
    },
    3: {
        "csvType": "LloydsGBP2025",
        "description": "Lloyds GBP Statement (2025 format)",
    },
    # Add more mappings as needed
}

# Initialize user_accounts as a list
user_accounts = []

# Global variables
SHEET_ROWS = {}
ROW_KEYS = []
existing_data = []
categoriesList = []
current_range_data = []
numberOfComparisons = 0
autoFilterEnabled = False
globalRowIndex = 0
typesOfData = []

def sayHello():
    print("Hello from csv_importer.py")

def printInitialMessage(functionName):
    """Print a function entry message if debug mode is enabled"""
    if debugMode:
        print(f"Entering {functionName}")


def convert_date(date_str):
    global typesOfData
    """Convert a date string to a date object."""
    # from datetime import datetime
    current_type = type(date_str)
    if current_type not in typesOfData:
        typesOfData.append(current_type)
        typesOfData.append(" - ")
        debug_print(f"convert_date. NEW typesOfData: {typesOfData}")

    if isinstance(date_str, str):
        datetimeDate = datetime.strptime(date_str, "%d/%m/%Y").date()
    elif isinstance(date_str, date):
        datetimeDate = date_str
    else:
        datetimeDate = date(1899, 12, 30)
        debug_print(f"convert_date. Error in convert_date: {date_str} is not a string or date object")
    
    return datetimeDate



def determine_is_debit(amount):
    """Determine if an amount is a debit."""
    return bool(amount < 0)

def findRowIndexOld(doc, sheet_name, row_data):
    try:
        sheets = doc.getSheets()
        sheet = sheets.getByName(sheet_name)
        # Find first empty row
        row_index = 1
        while sheet.getCellByPosition(0, row_index).getString() != "":
            row_index += 1
        return row_index

    except Exception as e:
        raise ValueError(f"Error in findRowIndex: {str(e)}")
    
def findRowIndex(doc, sheet_name, row_data):
    global globalRowIndex
    try:
        globalRowIndex += 1
        return globalRowIndex

    except Exception as e:
        raise ValueError(f"Error in findRowIndex: {str(e)}")
    


def write_to_spreadsheet(doc, sheet_name, row_data):
    """Write a row of data to the spreadsheet."""
    # from shared import debug_print
    start_time = time.time()
    try:
        sheets = doc.getSheets()
        sheet = sheets.getByName(sheet_name)

        # Find first empty row
        # row_index = 1
        # while sheet.getCellByPosition(0, row_index).getString() != "":
        #     row_index += 1

        row_index = findRowIndex(doc, sheet_name, row_data)

        # Write the data
        for col, (field, value) in enumerate(row_data.items()):
            cell = sheet.getCellByPosition(col, row_index)
            if field == "Date" and isinstance(value, date):
                delta = value - date(1899, 12, 30)
                cell.setValue(delta.days)
            elif field in ["Amount", "Account Type"] and isinstance(value, (int, float)):
                cell.setValue(float(value))
            elif field == "ID":
                cell.setString(str(value))
            elif field == "isDebit":
                cell.setValue(int(value))
            else:
                cell.setString(str(value))

        # Update ROW_KEYS with the new row key
        row_id = row_data.get("ID")
        if row_id is not None:
            ROW_KEYS.append(row_id)

        end_time = time.time()
        elapsed_time = end_time - start_time
        # if elapsed_time > 0.00001:
        #     print(f"Elapsed time when writing to spreadsheet: {elapsed_time:.6f} seconds")

        return 1

    except Exception as e:
        debug_print(f"Error in write_to_spreadsheet: {str(e)}")
        return 0

def update_sheet_rows(sheet_name, rows_to_add):
    """Update the global row counter for a sheet."""
    global SHEET_ROWS
    current_count = SHEET_ROWS.get(sheet_name, 0)
    SHEET_ROWS[sheet_name] = current_count + rows_to_add
    return SHEET_ROWS[sheet_name]

def is_duplicate_rowOld(existing_row, new_row):
    """Check if a row is a duplicate."""
    return existing_row == new_row

def is_duplicate_row(existing_row, new_row):
    """Check if a row is a duplicate."""
    numberOfComparisons +- 1
    return existing_row["Date"] == new_row["Date"]  and existing_row["Counter Party"] == new_row["Counter Party"] and existing_row["Reference"] == new_row["Reference"] and existing_row["Amount"] == new_row["Amount"] and existing_row["Payment Type"] == new_row["Payment Type"] and existing_row["Currency"] == new_row["Currency"] and existing_row["Bank Cat"] == new_row["Bank Cat"] and existing_row["Notes"] == new_row["Notes"] and existing_row["Description"] == new_row["Description"] and existing_row["Address"] == new_row["Address"] and existing_row["Account Type"] == new_row["Account Type"] and existing_row["Account Nickname"] == new_row["Account Nickname"]

def add_autofilter(doc, sheet_name):
    """
    Adds autofilters to the header row of a sheet and hides the column with header "ID".
    
    Args:
        doc: The LibreOffice document object.
        sheet_name: The name of the sheet to add autofilters to.
    
    Returns:
        bool: True if autofilters were added successfully, False otherwise.
    """
    global autoFilterEnabled
    try:
        if not autoFilterEnabled:
            controller = doc.getCurrentController()
            frame = controller.getFrame()

            # Set the active sheet
            sheet = doc.Sheets.getByName(sheet_name)
            controller.setActiveSheet(sheet)

            # Get total columns and rows
            columns_count = sheet.Columns.Count
            rows_count = sheet.Rows.Count
            debug_print(f"autofilter data_range working with {columns_count} columns and {rows_count} rows")

            # Parse the first row to find headers and locate the "ID" column
            id_index = None
            headers = []
            for col in range(columns_count):
                header = sheet.getCellByPosition(col, 0).getString().strip()
                if not header:
                    # Assuming an empty header indicates no more columns with data
                    break
                headers.append(header)
                if header == "ID":
                    id_index = col
            debug_print(f"Parsed headers: {headers}")

            # Select the data range based on the number of header columns found
            data_range = sheet.getCellRangeByPosition(0, 0, len(headers) - 1, rows_count - 1)
            controller.select(data_range)

            # Create the DispatchHelper service
            dispatcher = uno.getComponentContext().ServiceManager.createInstanceWithContext(
                "com.sun.star.frame.DispatchHelper", uno.getComponentContext()
            )

            # Execute the autofilter command
            dispatcher.executeDispatch(frame, ".uno:DataFilterAutoFilter", "", 0, ())

            # Hide the column whose header is "ID"
            if id_index is not None:
                id_range = sheet.getCellRangeByPosition(id_index, 0, id_index, rows_count - 1)
                controller.select(id_range)
                dispatcher.executeDispatch(frame, ".uno:HideColumn", "", 0, ())
            else:
                debug_print("Column 'ID' not found in the spreadsheet headers.")

            # Freeze the first row
            dispatcher.executeDispatch(frame, ".uno:FreezePanesRow", "", 0, ())

            autoFilterEnabled = True
            debug_print(f"Autofilter added, frozen row, hidden 'ID' column in sheet '{sheet_name}'")
            return True
        else:
            debug_print(f"Autofilter is already enabled on sheet '{sheet_name}'")
            return True
        
    except Exception as e:
        autoFilterEnabled = False
        debug_print(f"Error adding autofilter to sheet '{sheet_name}': {str(e)}")
        return False


def returnNextRow():
    """
    Returns the next row in the dataset with the field "My Cat" equal to an empty string.
    """
    global current_range_data
    debug_print("return current row called")

    try:
        # Ensure current_range_data is synchronized with existing_data
        current_range_data = existing_data.copy()

        # Check if there is any data imported
        if not current_range_data:
            return 2, "No Data imported", None

        for row in current_range_data:
            if row.get("My Cat") == "":
                debug_print(f"Returning row: {row}")
                # Convert row to an array of tuples (field name, value as string)
                row_data = [(key, str(value)) for key, value in row.items()]
                return 1, "", row_data

        return -1, "All rows have been categorized.", None
    except Exception as e:
        return 0, f"Unexpected error: {str(e)}", None
    
def create_sheet(doc, sheet_name):
    """
    Creates a new sheet in the LibreOffice document.
    """
    try:
        sheets = doc.getSheets()
        if sheets.hasByName(sheet_name):
            return None, 0, f"Sheet '{sheet_name}' already exists"

        sheet = sheets.createSheet(sheet_name, len(sheets))
        return sheet, 1, ""
    except Exception as e:
        debug_print(f"Error in create_sheet: {str(e)}")
        return None, 0, f"Error: {str(e)}"
    
def get_sheet_row_count(sheet):
    """Gets the number of rows currently used in a sheet."""
    row = 0
    while sheet.getCellByPosition(0, row).getString() != "":
        row += 1
    return row

def create_and_format_sheet(doc, sheet_name, mode):
    """
    Creates a new sheet with headers and formatted columns.
    Args:
        doc: LibreOffice document
        sheet_name: Name of the sheet to create
        headers: List of headers for the columns
        mode: 0 for create (when called from "beginning"), 1 for update (from csv_importer)
    Returns:
        tuple: (sheet object, status, error_message)
        status: 1 if new sheet created or reset, 0 if error
    """
    debug_print(f"create_and_format_sheet in '{sheet_name}', mode: {mode}")
    try:
        headers = get_processed_row_headers()
        sheets = doc.getSheets()
        if sheets is None:
            raise RuntimeError("Unable to access sheets in the document.")

        if mode == 0:
            if sheets.hasByName(sheet_name):
                # If the sheet exists, reset it
                sheet = sheets.getByName(sheet_name)
                sheet.getCellRangeByPosition(0, 1, sheet.Columns.Count - 1, sheet.Rows.Count - 1).clearContents(1023)  # Clear all contents
                debug_print(f"Sheet '{sheet_name}' already exists. Resetting sheet.")
            else:
                # Create new sheet
                sheet = doc.createInstance("com.sun.star.sheet.Spreadsheet")
                if sheet is None:
                    raise RuntimeError(f"Failed to create sheet '{sheet_name}'.")
                sheets.insertByName(sheet_name, sheet)
                debug_print(f"Sheet '{sheet_name}' successfully created.")

        # here the sheet exists
        sheet = sheets.getByName(sheet_name)
        existing_rows_count = sheet.Rows.Count

        # Write headers and format columns
        for col, header in enumerate(headers):
            # Write header
            sheet.getCellByPosition(col, 0).setString(header)

            # Get column object for width adjustment
            column = sheet.getColumns().getByIndex(col)

            # Format cells in the column
            cell = sheet.getCellByPosition(col, 1)  # Format first data row

            try:
                if header == "Amount":
                    cell.NumberFormat = 104  # [$£-809]#,##0;[RED]-[$£-809]#,##0
                    column.Width = 3000
                elif header == "Date":
                    cell.NumberFormat = 36 # DD/MM/YYYY
                    column.Width = 3000
                elif header == "Account Type" or header == "ID":
                    cell.NumberFormat = 0  # General number
                    column.Width = 2000
                elif header == "isDebit":
                    cell.NumberFormat = 99  # Boolean
                    column.Width = 1500
                else:
                    # Default text format for other columns
                    column.Width = 4000

                # Apply the format to the entire column
                # debug_print("FORMATTING SHEET")
                cell_range = sheet.getCellRangeByPosition(col, 1, col, sheet.Rows.Count-1)
                cell_range.NumberFormat = cell.NumberFormat

            except Exception as e:
                debug_print(f"Error formatting column '{header}': {e}")

        debug_print("Headers written and formatted")

        # skipping adding autofilter for now
        # return sheet, 1, ""
    
        if add_autofilter(doc, sheet_name):
            debug_print(f"Successfully created and formatted sheet '{sheet_name}' with autofilters")
            return sheet, 1, ""
        else:
            return None, 0, "Failed to add autofilters to the sheet"

    except Exception as e:
        error_message = f"Error creating sheet: {str(e)}"
        debug_print(error_message)
        return None, 0, error_message
    
def check_sheet_exists(doc, sheet_name):
    global existing_data
    # returns 0 ERROR
    # returns 1 SHEET DOES NOT EXIST
    # returns 2 SHEET EXISTS BUT IT'S EMPTY
    # returns 3 SHEET EXISTS AND HAS DATA
    """
    Checks if sheet exists and creates it if needed.
    Returns:
        tuple: (sheet object, status, error_message)
        status: 0 for error, 1 for new sheet created, 2 for existing sheet
    """
    try:
        sheets = doc.getSheets()
        if sheets is None:
            existing_data = []
            return None, 0, "Unable to access sheets in the document"
        else:

            if sheets.hasByName(sheet_name):        # sheet exists
                sheet = sheets.getByName(sheet_name)

                row_count = get_sheet_row_count(sheet)
                if row_count <= 1:  # Only headers or empty
                    existing_data = []
                    return None, 2, "Sheet exists but it is empty"
                else:
                    return sheet, 3, "" # Sheet exists and has data
            else:
                existing_data = []
                return None, 1, ""  # Sheet does not exist. will be created later with proper column formats

    except Exception as e:
        error_message = f"Error checking sheet: {str(e)}"
        debug_print(error_message)
        return None, 0, error_message
    
def read_sheet_data(df, earliest_date, latest_date):
    """
    Reads existing sheet data from a pandas DataFrame.
    
    Args:
        df (pd.DataFrame): DataFrame loaded from the ODS file.
        earliest_date (str or datetime.date): The minimum date (format dd/mm/YYYY or date object).
        latest_date (str or datetime.date): The maximum date (format dd/mm/YYYY or date object).
    
    Returns:
        tuple: (list of processed rows as dicts, error_message)
            If no error, error_message is an empty string.
    """
    try:
        import pandas as pd
        from datetime import datetime, date

        # Check if df is a pandas DataFrame and print the received type
        print(f"read_sheet_data received object type: {type(df)}")
        if not isinstance(df, pd.DataFrame):
            print("The provided object is NOT a pandas DataFrame.")
            return [], "Input is not a pandas DataFrame"

        # Ensure the Date column is in datetime format
        if "Date" not in df.columns:
            return [], "Column 'Date' not found in the dataframe"
        
        if not pd.api.types.is_datetime64_any_dtype(df["Date"]):
            # Attempt conversion assuming dd/mm/YYYY format
            df["Date"] = pd.to_datetime(df["Date"], format="%d/%m/%Y", errors="coerce")
        
        # Check if conversion was successful
        if df["Date"].isnull().all():
            return [], "All dates could not be converted. Check the date format in your data."
        
        # Convert earliest_date and latest_date to datetime objects if necessary
        if isinstance(earliest_date, str):
            earliest_date = datetime.strptime(earliest_date, "%d/%m/%Y")
        if isinstance(latest_date, str):
            latest_date = datetime.strptime(latest_date, "%d/%m/%Y")
        
        # Sort data by Date
        df_sorted = df.sort_values(by="Date").reset_index(drop=True)

        # Convert sorted dataframe to a list of dictionaries
        processed_rows = df_sorted.to_dict(orient="records")

        print(f"{len(processed_rows)} processed rows)")

        # Filter rows by the provided date range
        df_filtered = df_sorted[(df_sorted["Date"] >= earliest_date) & (df_sorted["Date"] <= latest_date)]
        filtered_rows = df_filtered.to_dict(orient="records")

        print(f"{len(filtered_rows)} filtered rows)")

        # Global variables update (if used elsewhere)
        #global existing_data, current_range_data
        #existing_data = processed_rows  # all rows
        #current_range_data = filtered_rows

        return filtered_rows, ""
    except Exception as e:
        # global existing_data, current_range_data
        # existing_data = []
        # current_range_data = []
        return [], f"Error reading sheet data: {str(e)}"


def read_sheet_data_UNOVERSION(doc, sheet_name, earliest_date, latest_date):
    """
    Reads existing sheet data into the global existing_data variable.
    Returns:
        tuple: (list of processed rows, error_message)
    """
    global existing_data, ROW_KEYS, current_range_data
    debug_print(f"read_sheet_data in '{sheet_name}', earliest_date: {earliest_date}, latest_date: {latest_date}")
    try:
        sheets = doc.getSheets()
        if not sheets.hasByName(sheet_name):
            existing_data = []
            return [], "Sheet not found"

        sheet = sheets.getByName(sheet_name)
        row_count = get_sheet_row_count(sheet)
        if row_count <= 1:  # Only headers or empty
            existing_data = []
            return [], "Sheet is empty"

        processed_rows = []

        # Get headers from first row
        headers = []
        col = 0
        while True:
            header = sheet.getCellByPosition(col, 0).getString()
            if not header:
                break
            headers.append(header)
            col += 1

        # debug_print(f"arriva qui A, earliest_date: {earliest_date}, latest_date: {latest_date}")

        # Reads all data in the spreadsheet and stores it in processed_rows and updates existing_data
        # Read data rows
        for row in range(1, row_count):
            row_data = {}
            for col, header in enumerate(headers):
                cell = sheet.getCellByPosition(col, row)

                # Handle different data types
                if header == "Date":
                    # Convert LibreOffice Float (date serial number) to Python class 'datetime.date'
                    serial = cell.getValue()         

                    if serial:
                        base_date = date(1899, 12, 30)
                        try:
                            # creates datetime.date object
                            value = base_date + timedelta(days=int(serial))
                            
                        except (ValueError, TypeError) as e:
                            debug_print(f"Row {row}, Column {col}: Error converting date - {e}")
                            value = None  # Fallback to None if conversion fails
                    else:
                        debug_print(f"Row {row}, Column {col}: Empty date cell")  # Debug
                        value = None

                elif header == "isDebit":
                    value = bool(cell.getValue())
                elif header in ["Amount", "ID", "Account Type"]:
                    value = cell.getValue()
                    if header == "ID":
                        # Update ROW_KEYS with the row key
                        ROW_KEYS.append(value)
                else:
                    value = cell.getString()

                row_data[header] = value

            # INSERT HERE UPDATE CATEGORY LIST WITH DATA FROM PROCESSED ROW
            updateCategoriesList(row_data)
            processed_rows.append(row_data)

        
        # Update global row counter
        SHEET_ROWS[sheet_name] = row_count
        
        existing_data = processed_rows
        
        sort_existing_data()  # Sort after reading

        

        debug_print(f"read_sheet_data: Now I should filter by date between {earliest_date} and {latest_date}")
    

        if existing_data:
            earliest_date = existing_data[0]["Date"]
            latest_date = existing_data[-1]["Date"]
            debug_print(f"Earliest date: {earliest_date}, Latest date: {latest_date}")
        else:
            earliest_date = latest_date = None
            debug_print("existing_data is empty")

        debug_print(f"read_sheet_data. Successfully read {len(existing_data)} rows from sheet '{sheet_name}'")
        
        current_range_data = [row for row in existing_data if earliest_date <= row["Date"] <= latest_date]
        debug_print(f"ALL DATA: {len(existing_data)} ROWS, FILTERED DATA: {len(current_range_data)} ROWS")
        # debug_print(f"current_range_data is {current_range_data}")


        

        # return processed_rows, ""
        return current_range_data, ""

    except Exception as e:
        error_message = f"Error reading sheet data: {str(e)}"
        debug_print(error_message)
        existing_data = []
        return [],  error_message
    
def sort_existing_data():
    """
    Sorts the global existing_data by date.
    """
    global existing_data
    # debug_print("sort starts")
    existing_data.sort(key=lambda x: x.get("Date", date.min))
    # debug_print("sort ends")

def sort_existing_data_pro():
    """
    Sorts the global existing_data by date.
    Handles None values and logs rows with invalid dates.
    """
    global existing_data
    debug_print("sort starts")

    # Debug: Log rows with missing or invalid dates
    invalid_rows = [row for row in existing_data if not row.get("Date")]
    if invalid_rows:
        debug_print(f"Found {len(invalid_rows)} rows with missing or invalid dates:")
        for row in invalid_rows:
            debug_print(f"Row with missing/invalid date: {row}")

    # Sort existing_data, replacing None with date.min
    existing_data.sort(key=lambda x: x.get("Date", date.min))

    debug_print("sort ends")

def get_test_formats(doc):
    """
    Retrieves detailed format information from test cells in 'formatCells' sheet.
    """
    try:
        sheets = doc.getSheets()
        if sheets.hasByName("formatCells"):
            test_sheet = sheets.getByName("formatCells")
            
            # Get test cells
            date_cell = test_sheet.getCellByPosition(0, 0)    # A1
            number_cell = test_sheet.getCellByPosition(1, 0)  # B1
            currency_cell = test_sheet.getCellByPosition(2, 0) # C1
            boolean_cell = test_sheet.getCellByPosition(3, 0)  # D1 
            
            # Get format information
            number_formats = doc.NumberFormats
            
            def get_cell_info(cell, cell_name):
                format_obj = number_formats.getByKey(cell.NumberFormat)
                debug_print(f"\n{cell_name} Cell Properties:")
                debug_print(f"Value: {cell.Value}")
                debug_print(f"String: {cell.String}")
                debug_print(f"Formula: {cell.Formula}")
                debug_print(f"NumberFormat: {cell.NumberFormat}")
                debug_print(f"FormatString: {format_obj.FormatString}")
                return format_obj.FormatString
            
            date_format = get_cell_info(date_cell, "Date")
            number_format = get_cell_info(number_cell, "Number")
            currency_format = get_cell_info(currency_cell, "Currency")
            boolean_format = get_cell_info(boolean_cell, "Boolean")
            
            return date_format, number_format, currency_format, boolean_format
            
    except Exception as e:
        debug_print(f"Error getting test formats: {str(e)}")
        return None, None, None, None
    
def group_by_account_nickname(data):
    """
    Groups data by account nickname.
    """
    grouped_data = defaultdict(list)
    for row in data:
        nickname = row.get("Account Nickname")
        if nickname:
            grouped_data[nickname].append(row)
    return grouped_data

def find_first_and_last_dates(rows):
    """
    Finds the first and last dates in a list of rows.
    """
    dates = [row["Date"] for row in rows if "Date" in row]
    if not dates:
        return None, None
    sorted_dates = sorted(dates)
    return sorted_dates[0], sorted_dates[-1]

def find_gaps(rows, daysGap):
    """
    Finds gaps in the dates of the rows.
    """
    dates = [row["Date"] for row in rows if "Date" in row]
    if not dates:
        return []
    sorted_dates = sorted(dates)
    gaps = []
    for i in range(1, len(sorted_dates)):
        gap = (sorted_dates[i] - sorted_dates[i - 1]).days
        if gap > daysGap:
            gaps.append((sorted_dates[i - 1], sorted_dates[i]))
    return gaps

def debug_print(message):
    """Prints debug messages if debugMode is True."""
    if debugMode:
        print(f"[DEBUG] {message}")

def process_json(json_string, doc):
    """ Load user accounts from JSON """
    global user_accounts
    try:
        user_accounts = json.loads(json_string)
        
        # Ensure it's a list (if JSON was an object, convert to list of accounts)
        if isinstance(user_accounts, dict):
            user_accounts = list(user_accounts.values())

        return 1, ""  # Success
    except json.JSONDecodeError as e:
        return 0, f"JSON error: {str(e)}"
    except Exception as e:
        return 0, f"Unexpected error: {str(e)}"

def get_accounts():
    printInitialMessage("get_accounts")
    """ Return accounts in a LibreOffice-friendly format ('1:Nick|2:Admin|...') and JSON """ 
    try:
        if not user_accounts:
            return -1, "No accounts found", "", ""

        accounts_string = "|".join(f"{acc['type']}:{acc['nickname']}" for acc in user_accounts)
        accounts_json = json.dumps(user_accounts)
        return 1, "", accounts_string, accounts_json
    except Exception as e:
        return 0, f"Unexpected error: {str(e)}", "", ""

def add_account(account_type, account_nickname):
    """ Add a new account to the list and return updated JSON """
    debug_print("[TOOLS] add_account started")
    global user_accounts
    try:
        # Ensure user_accounts is a list
        if not isinstance(user_accounts, list):
            user_accounts = []

        # Check if account_nickname already exists
        if any(acc['nickname'] == account_nickname for acc in user_accounts):
            return 0, f"Account nickname '{account_nickname}' already exists"

        # Append new account
        user_accounts.append({"type": account_type, "nickname": account_nickname})

        # Convert back to JSON
        updated_json = json.dumps(user_accounts)

        return 1, ""  # Success
    except Exception as e:
        return 0, f"Unexpected error: {str(e)}"

def sanitize_field(value: str) -> str:
    """Sanitize a field by removing spaces and special characters."""
    if value is None:
        return ""  # Handle None values gracefully
    # Replace spaces and special characters with underscores
    sanitized = re.sub(r"[^\w]", "_", str(value))  # \w matches alphanumeric and underscore
    # Convert to lowercase for consistency
    return sanitized.lower()

def generate_row_keyOld(row: Dict) -> str:
    """Generate a unique key for a row based on relevant fields."""
    return (
        f"{sanitize_field(row.get('Date'))}_"
        f"{sanitize_field(row.get('Account Nickname'))}_"
        f"{sanitize_field(row.get('Counter Party'))}_"
        f"{sanitize_field(row.get('Reference'))}_"
        f"{sanitize_field(row.get('Amount'))}_"
        f"{sanitize_field(row.get('Payment Type'))}_"
        f"{sanitize_field(row.get('Bank Cat'))}_"
        f"{sanitize_field(row.get('Notes'))}_"
        f"{sanitize_field(row.get('Description'))}_"
        f"{sanitize_field(row.get('Address'))}_"
        f"{sanitize_field(row.get('Account Type'))}"
    )

def generate_row_key(row: Dict) -> str:
    """Generate a unique key for a row based on relevant fields."""
    # Cast 'Account Type' to an integer if it's a float
    account_type = row.get('Account Type')
    if isinstance(account_type, float):
        account_type = int(account_type)  # Cast to integer
    elif isinstance(account_type, str) and account_type.replace(".", "").isdigit():
        account_type = int(float(account_type))  # Handle string representation of float

    return (
        f"{sanitize_field(row.get('Date'))}_"
        f"{sanitize_field(row.get('Account Nickname'))}_"
        f"{sanitize_field(row.get('Counter Party'))}_"
        f"{sanitize_field(row.get('Reference'))}_"
        f"{sanitize_field(row.get('Amount'))}_"
        f"{sanitize_field(row.get('Payment Type'))}_"
        f"{sanitize_field(row.get('Bank Cat'))}_"
        f"{sanitize_field(row.get('Notes'))}_"
        f"{sanitize_field(row.get('Description'))}_"
        f"{sanitize_field(row.get('Address'))}_"
        f"{sanitize_field(account_type)}"  # Use the casted value
    )




def process_monzo_gbp_2025(row, account_type, account_nickname):
    try:
        # debug_print(f"Starting processing for MonzoGBP2025 format.")

        row_date = convert_date(row["Date"])

        local_amount = float(row["Local amount"])

        # Create the Account Nickname string
        formatted_nickname = account_nickname

        processed_row = {
            "ID": "",  # Leave ID blank for now
            "Date": row_date,
            "Counter Party": row["Name"],
            "Reference": row["Description"],
            "Payment Type": row["Type"],
            "Amount": -local_amount,
            "isDebit": determine_is_debit(local_amount),
            "Currency": "GBP",
            "Bank Cat": row["Category"],
            "Notes": row["Notes and #tags"],
            "Description": row["Description"],
            "Address": row["Address"],
            "Account Type": account_type,
            "Account Nickname": formatted_nickname,  # Add the new field
            "My Cat": "",
        }

        # print(f"row_date: {row_date}, earliest_date: {earliest_date}, latest_date: {latest_date}")
        row_key = generate_row_key(processed_row)
        processed_row["ID"] = row_key

        return processed_row    
    
    except Exception as e:
        debug_print(f"Error processing row: {row}. Error: {str(e)}")
        return None



    except Exception as e:
        debug_print(f"Error in process_monzo_gbp_2025: {str(e)}")
        return 0

def updateCategoriesList(processed_row):
    global categoriesList
    try:
        account_type = int(float(processed_row.get("Account Type")))
        bank_cat = processed_row.get("Bank Cat").strip()
        if bank_cat == "":
            bank_cat = "%%%"
        # print(f"updateCategoriesList. account_type: {account_type}, bank_cat: {bank_cat}")
        new_entry = (account_type, bank_cat)
        if new_entry not in categoriesList:
            categoriesList.append(new_entry)
    except Exception as e:
        debug_print(f"Error updateCategoriesList: {e}")
        
    
def process_csv_data(doc, csv_data, account_type, sheet_name, account_nickname):
    global existing_data
    global numberOfComparisons
    global globalRowIndex

    try:
        debug_print(f"Starting processing csv")
        skippedRowsCount = 0
        numberOfComparisons = 0
        advancedAlgorithm = False

        csv_info = CSV_TYPE_MAPPING[account_type]
        csvType = csv_info["csvType"]
        debug_print(f"Processing CSV type: {csvType} ({csv_info['description']})")

        # Process new rows
        new_rows = []
        existing_keys: Set[str] = set()
        current_keys_set: Set[str] = set()

        # ASSUMING EXISTING DATA IS SORTED BY DATE

        if existing_data:
            earliest_date = existing_data[0]["Date"]
            latest_date = existing_data[-1]["Date"]
            debug_print(f"Earliest date: {earliest_date}, Latest date: {latest_date}")
        else:
            earliest_date = BEGINNING_OF_TIME
            latest_date = END_OF_TIME
            debug_print("existing_data is empty")

        """
        # Find the earliest and latest dates in the existing data
        if existing_data:
            earliest_date = min(existing_row["Date"] for existing_row in existing_data)
            latest_date = max(existing_row["Date"] for existing_row in existing_data)
        else:
            date_str_early = "01/01/0001"
            date_str_late = "31/12/9999"
            # Convert the string to a datetime.date object
            earliest_date = datetime.strptime(date_str_early, "%d/%m/%Y").date()
            latest_date = datetime.strptime(date_str_late, "%d/%m/%Y").date()

        # Populate the set with keys from existing data
        for existing_row in existing_data:
            key = generate_row_key(existing_row)
            # print(f"key generated (existingdata): {key}")
            existing_keys.add(key)

        """

        startImportTime = time.time()
        globalRowIndex = len(existing_data)

        for row in csv_data:
            try:

                if csvType == "MonzoGBP2025":
                    processed_row = process_monzo_gbp_2025(row, account_type, account_nickname)
                elif csvType == "StarlingGBP2025":
                    processed_row = process_starling_gbp_2025(row, account_type, account_nickname)
                elif csvType == "LloydsGBP2025":
                    processed_row = process_lloyds_gbp_2025(row, account_type, account_nickname)
                else:
                    raise ValueError(f"Unsupported CSV type: {csvType}")

                row_key = processed_row["ID"]
                row_date = processed_row["Date"]

                updateCategoriesList(processed_row)

                # Skip duplicate checks for rows outside the date range of existing data
                if earliest_date and row_date < earliest_date:
                    # Row is before the earliest date in existing data → add directly
                    # print(f"row_date {row_date} < existing earliest date {earliest_date}: skipping comparison")
                    pass  # No need to check for duplicates
                elif latest_date and row_date > latest_date:
                    # Row is after the latest date in existing data → add directly
                    # print(f"row_date {row_date} > existing latest_date {latest_date}: skipping comparison")
                    pass  # No need to check for duplicates
                else:
                    # Row is within the date range of existing data → check for duplicates
                    # print(f"row_date {row_date} needs comparison. row_key: {row_key}")
                    start_time = time.time()
                    if (not advancedAlgorithm) and row_key in existing_keys:
                        # debug_print(f"Skipping duplicate row: {processed_row}")
                        end_time = time.time()
                        elapsed_time = end_time - start_time
                        if elapsed_time > 0.00001:
                            print(f"Elapsed time when found duplicate: {elapsed_time:.6f} seconds")
                        skippedRowsCount += 1
                        continue  # Skip duplicate row
                    else:
                        end_time = time.time()
                        elapsed_time = end_time - start_time
                        if elapsed_time > 0.00001:
                            print(f"Elapsed time when duplicate NOT found: {elapsed_time:.6f} seconds")
                        
                # print(f"row_date {row_date} being added")
                
                # Add the row to new_rows
                new_rows.append(processed_row)
                current_keys_set.add(generate_row_key(processed_row))
                # existing_keys.add(generate_row_key(processed_row))  # Update the set with the new key
                write_to_spreadsheet(doc, sheet_name, processed_row)

            except Exception as e:
                debug_print(f"Error processing row: {row}. Error: {str(e)}")
                return 0

        debug_print(f"categoriesList: {categoriesList}")
        
        endImportTime = time.time()
        importTime = endImportTime - startImportTime

        debug_print(f"Imported {len(new_rows)} rows in {importTime:.6f} seconds, skipped {skippedRowsCount} duplicates")

        # Update existing_data with new rows
        if len(new_rows) > 0:
            debug_print(f"Average import time: {importTime / len(new_rows):.6f} seconds per row")
            existing_data.extend(new_rows)

            # Update global row counter
            update_sheet_rows(sheet_name, len(new_rows))

        return 1

    except Exception as e:
        debug_print(f"process_csv_data: {str(e)}")
        return 0


def process_lloyds_gbp_2025(row, account_type, account_nickname):
    
    try:
        # debug_print(f"Starting processing for Lloyds format.")
    

        if row["Debit Amount"] == "":  
            debit_amount = 0
        else:
            debit_amount = float(row["Debit Amount"])
        if row["Credit Amount"] == "":
            credit_amount = 0
        else:
            credit_amount = float(row["Credit Amount"])
        
        local_amount = credit_amount - debit_amount
        row_date = convert_date(row["Transaction Date"])

        # Create the Account Nickname string
        formatted_nickname = account_nickname

        processed_row = {
            "ID": "",  # Leave ID blank for now
            "Date": row_date,
            "Counter Party": row["Transaction Description"],
            "Reference": "",  # No reference field in Lloyds CSV
            "Payment Type": row["Transaction Type"],
            "Amount": local_amount,
            "isDebit": determine_is_debit(local_amount),
            "Currency": "GBP",
            "Bank Cat": "",  # No category field in Lloyds CSV",
            "Notes": "",  # No notes field in Lloyds CSV"",
            "Description": "",  # No description field in Lloyds CSV
            "Address": "",  # No address field in Lloyds CSV
            "Account Type": account_type,
            "Account Nickname": formatted_nickname,  # Add the new field
            "My Cat": "",
        }

        processed_row["ID"] = generate_row_key(processed_row)
               
        return processed_row
    
    except Exception as e:
        debug_print(f"Error processing row: {row}. Error: {str(e)}")
        return None




def process_starling_gbp_2025(row, account_type, account_nickname):
    try:
        # debug_print(f"Starting processing for StarlingGBP2025 format.")
        
        local_amount = float(row["Amount (GBP)"])

        # Create the Account Nickname string
        formatted_nickname = account_nickname

        processed_row = {
            "ID": "",  # blank for now
            "Date": convert_date(row["Date"]),
            "Counter Party": row["Counter Party"],
            "Reference": row["Reference"],
            "Payment Type": row["Type"],
            "Amount": local_amount,
            "isDebit": determine_is_debit(local_amount),
            "Currency": "GBP",
            "Bank Cat": row["Spending Category"],
            "Notes": row["Notes"],
            "Description": row["Reference"],  # Assuming Description is the same as Reference
            "Address": "",  # No address field in Starling CSV
            "Account Type": account_type,
            "Account Nickname": formatted_nickname,  # Add the new field
            "My Cat": "",
        }

        processed_row["ID"] = generate_row_key(processed_row)

        return processed_row
                
    except Exception as e:
        debug_print(f"Error processing row: {row}. Error: {str(e)}")
        return None       

    return processed_row

   

def update_sheet_rows(sheet_name, rows_to_add):
    """
    Updates the global row counter for a sheet.
    """
    global SHEET_ROWS
    current_count = SHEET_ROWS.get(sheet_name, 0)
    SHEET_ROWS[sheet_name] = current_count + rows_to_add
    return SHEET_ROWS[sheet_name]


def write_to_spreadsheetOld(doc, sheet_name, row_data):
    """
    Writes a row of data to the spreadsheet.
    """
    try:
        # debug_print("Writing row to sheet")
        sheets = doc.getSheets()
        sheet = sheets.getByName(sheet_name)

        # Find first empty row by checking all columns in the row
        row_index = 1
        while True:
            is_empty = True
            for col in range(len(row_data.keys())):
                cell = sheet.getCellByPosition(col, row_index)
                if cell.getString() != "" or cell.getValue() != 0:
                    is_empty = False
                    break
            if is_empty:
                break
            row_index += 1

        # debug_print(f"First empty row found at index {row_index}")

        # Get the row range for formatting
        row_range = sheet.getCellRangeByPosition(0, row_index, len(row_data.keys()) - 1, row_index)

        # Set background color if not a debit
        if not row_data.get("isDebit", True):
            try:
                row_range.CellBackColor = 0xCCFFCC
            except Exception as e:
                debug_print(f"Error setting background color: {e}")

        # Write the data
        for col, (field, value) in enumerate(row_data.items()):
            try:
                cell = sheet.getCellByPosition(col, row_index)
                if field == "Date":
                    if isinstance(value, date):
                        delta = value - date(1899, 12, 30)
                        cell.setValue(delta.days)
                    else:
                        debug_print(f"Error: Field '{field}' has invalid date value '{value}'")
                elif field in ["Amount", "Account Type"] and isinstance(value, (int, float)):
                    cell.setValue(float(value))
                elif field == "ID":
                    cell.setString(str(value))  # Ensure UUID is written as a string
                elif field == "isDebit":
                    cell.setValue(int(value))
                else:
                    cell.setString(str(value))

                # debug_print(f"Written field '{field}' with value '{value}' to cell ({col}, {row_index})")
            except Exception as e:
                debug_print(f"Error writing field '{field}' with value '{value}': {e}")
                raise


    except Exception as e:
        debug_print(f"Error in write_to_spreadsheet: {str(e)}")


def import_csv(csvFilePath, account_type, sheet_name, doc, account_nickname, daysGap):
    global existing_data
    printInitialMessage(f"import_csv ------ {account_nickname}")
    try:
        # Validate account_type
        if account_type not in CSV_TYPE_MAPPING:
            raise ValueError(f"Unsupported account_type: {account_type}")

        # Get CSV type and description
        csv_info = CSV_TYPE_MAPPING[account_type]
        csvType = csv_info["csvType"]
        debug_print(f"Processing CSV type: {csvType} ({csv_info['description']})")

        # Read the CSV file with UTF-8 encoding
        with open(csvFilePath, mode="r", encoding="utf-8") as file:
            csv_reader = csv.DictReader(file)
            csv_data = [row for row in csv_reader]
        debug_print(f"Successfully read {len(csv_data)} rows from the CSV file.")

        # make sure spreadsheet is correctly formatted for all rows to be added
        # debug_print(f"About to format next '{len(csv_data)}' rows")
        create_and_format_sheet(doc, sheet_name, 1)

        status = process_csv_data(doc, csv_data, account_type, sheet_name, account_nickname)

        if status > 0:
            sort_existing_data()  # Sort after successful import
        else:
            raise ValueError(f"Unsupported CSV type: {csvType}")

        debug_print(f"Successfully processed {len(csv_data)} rows.")
        return beginning(doc, sheet_name, daysGap)

    except Exception as e:
        error_message = f"Error processing CSV: {str(e)}"
        debug_print(error_message)
        return 0, error_message, None, None  # Return 0 for errors
    
def filter_by_date(doc, sheet_name, earliest_date, latest_date, daysGap):
    global existing_data, current_range_data
    printInitialMessage("filter_by_date")
    try:
        debug_print(f"Filter_by_date: earliest_date={earliest_date} ({type(earliest_date)}), latest_date={latest_date} ({type(latest_date)})")   

        dateTimeEarliestDate = convert_date(earliest_date)
        dateTimeLatestDate = convert_date(latest_date)

        debug_print(f"typesOfData before reading spreadsheet: {typesOfData}")
        

        current_range_data, read_error_msg = read_sheet_data(doc, sheet_name, earliest_date, latest_date)
        if len(current_range_data) == 0:
            return 0, "No data found in this datarange", None
        
        debug_print(f"typesOfData after reading spreadsheet: {typesOfData}")

        # current_range_data = [row for row in existing_data if valueEarliestDate <= row["Date"] <= valueLatestDate]
        debug_print(f"Filtering by date: total rows in existing data: {len(existing_data)} - rows filtered: {len(current_range_data)} rows found")
        account_data = process_account_data(current_range_data, daysGap, dateTimeEarliestDate, dateTimeLatestDate)
        account_data_json = json.dumps(account_data)  # Convert to JSON string
        debug_print(f"Filter by date  returning {account_data_json}")
        return 2, "Data successfully filtered", account_data_json
    except Exception as e:
        current_range_data = []
        return 0, f"Error in filtering data by date: {e}", None  
    
    

def beginning(doc, sheet_name, daysGap):
    global existing_data
    printInitialMessage("beginning")
    # debug_print(f"Python executable: {sys.executable}")

    # String in dd/mm/aaaa format
    # date_str_early = "01/01/0001"
    # date_str_late = "31/12/9999"

    # Convert the string to a datetime.date object
    # earliest_date = datetime.strptime(date_str_early, "%d/%m/%Y").date()
    # latest_date = datetime.strptime(date_str_late, "%d/%m/%Y").date()

    try:
        # Ensure daysGap is an integer
        daysGap = int(daysGap)
        
        # Check sheet status early
        # debug_print(f"Checking if sheet '{sheet_name}' exists")
        sheet, status, error_msg = check_sheet_exists(doc, sheet_name)

        # returns 0 ERROR
        # returns 1 SHEET DOES NOT EXIST
        # returns 2 SHEET EXISTS BUT IT'S EMPTY
        # returns 3 SHEET EXISTS AND HAS DATA

        debug_print(f"Sheet check result: status={status}, error_msg='{error_msg}'")
        
        if status == 0:
            debug_print(f"Sheet error: {error_msg}")
            return 0, error_msg, None, None
        elif status == 1: # SHEET DOES NOT EXIST
            
            # debug_print(f"Creating and formatting sheet '{sheet_name}'")
            sheet, create_status, create_error_msg = create_and_format_sheet(doc, sheet_name, 0)
            if create_status == 0:
                return 0, f"Error creating and formatting sheet: {create_error_msg}", None, None

            return 1, "Sheet created and formatted successfully", None, None
        
        elif status == 2: # SHEET EXISTS BUT IT'S EMPTY
            sheet, create_status, create_error_msg = create_and_format_sheet(doc, sheet_name, 0)
            if create_status == 0:
                return 0, f"Error creating and formatting sheet: {create_error_msg}", None, None
            return 1, "Sheet existed but no data found. Re-created and formatted", None, None

        elif status == 3: # SHEET EXISTS BUT COULD BE EMPTY
            # debug_print(f"Reading data from existing sheet '{sheet_name}'")
            existing_data, read_error_msg = read_sheet_data(doc, sheet_name, BEGINNING_OF_TIME, END_OF_TIME)

            debug_print(f"Loaded {len(existing_data)} existing rows")
            # comment what it seems to be a useless line
            # headers = get_processed_row_headers()  # Ensure headers are defined
            
            # Find the earliest and latest dates in the dataset
            all_dates = [row["Date"] for row in existing_data if "Date" in row]
            
            if all_dates:
                earliest_date = min(all_dates)
                latest_date = max(all_dates)
            else:
                earliest_date = BEGINNING_OF_TIME
                latest_date = END_OF_TIME
            
            # Process the data to find gaps
            debug_print(f"Processing account data with daysGap: {daysGap}")
            account_data = process_account_data(existing_data, daysGap, earliest_date, latest_date)
            account_data_json = json.dumps(account_data)  # Convert to JSON string

            # Return found Categories
            # "|".join(account_data)
            categoriesListJson = "|".join("::".join(str(value) for value in tup) for tup in categoriesList)
            categoriesListJson = json.dumps(categoriesListJson)
            debug_print(f"beginning categoriesListJson {categoriesListJson}")

            debug_print(f"beginning returning {account_data_json}")
            debug_print("beginning returning back to libre")
            return 2, "Sheet exists and data loaded", account_data_json, categoriesListJson
        else:
            existing_data = []
            return 0, "Sheet exists but no data found. SHOULD BE MANAGED ON PYTHON INITIATING DATASHEET", None, None

    except Exception as e:
        debug_print(f"Error in beginning: {str(e)}")
        return 0, f"Error Beginning: {str(e)}", None, None

def process_account_data(data, daysGap, earliest_date, latest_date):
    debug_print(f"Processing account data for {len(data)} rows")
    debug_print(f"Earliest date: {earliest_date} ({type(earliest_date)}), Latest date: {latest_date} ({type(earliest_date)})")
    grouped_data = group_by_account_nickname(data)
    account_data = []
    output_dir = r"C:/Users/simon/AppData/Roaming/LibreOffice/4/user/Scripts/python/images/"


    # Hard-coded color for now
    color = "ffa07a"

    for nickname, rows in grouped_data.items():
        first_date_this_account, last_date_this_account = find_first_and_last_dates(rows)
        if earliest_date and latest_date:
            first_date = earliest_date
            last_date = latest_date
        else:
            raise ValueError("Earliest and latest dates not found")
        
        gaps = find_gaps(rows, daysGap)
        debug_print(f"Found {len(gaps)}. considering {daysGap} days")

        # test image generation
        # image_test()
        # temporarily using generate_gap_image_test to generate the image path

        
        image_path = generate_gap_image(nickname, first_date, last_date, gaps, rows, output_dir)
        
        # image_path = "/tmp/test_gap_image.png"

        if first_date_this_account < first_date:
            first_date_this_account = first_date
        if last_date_this_account > last_date:
            last_date_this_account = last_date


        
        # Replace colons in the file path with carets and backslashes with forward slashes
        image_path = image_path.replace(":", "^").replace("\\", "/")
        
        # Flatten gaps into a single string using semicolon to separate each gap
        gaps_str = ";".join([f"{gap[0].strftime('%d/%m/%Y')}-{gap[1].strftime('%d/%m/%Y')}" for gap in gaps])
        
        # Get account type from the first row (assuming all rows have the same account type)
        account_type = rows[0].get("Account Type", 0)
        
        #account_data.append(f"{nickname}:{first_date.strftime('%d/%m/%Y')}:{last_date.strftime('%d/%m/%Y')}:{gaps_str}:{image_path}:{account_type}:{color}")
        account_data.append(f"{nickname}:{first_date_this_account.strftime('%d/%m/%Y')}:{last_date_this_account.strftime('%d/%m/%Y')}:{gaps_str}:{image_path}:{account_type}:{color}")

    # debug_print(f"Processed account data for {len(account_data)} accounts")
    # debug_print(f"Processed_account_data returning {account_data}")
    return "|".join(account_data)

def get_processed_row_headers():
    """
    Returns the headers for the processed row structure.
    """
    return [
        "ID",
        "Date",
        "Counter Party",
        "Reference",
        "Payment Type",
        "Amount",
        "isDebit",
        "Currency",
        "Bank Cat",
        "Notes",
        "Description",
        "Address",
        "Account Type",
        "Account Nickname",
        "My Cat",
    ]

def importPythonScript(csvFilePath, account_type, sheet_name, doc, account_nickname, daysGap):
    """Main function called by LibreOffice."""
    try:
        status, error, jsonstring, bankAccountsJson = import_csv(csvFilePath, account_type, sheet_name, doc, account_nickname, daysGap)  # Changed from debug_import_csv
        return status, error, jsonstring, bankAccountsJson
    except Exception as e:
        return 0, f"Unexpected error: {str(e)}", None, None
    
def matpotlib_test():
    debug_print("Matplotlib test")
    # import matplotlib.pyplot as plt
    # Minimal bar chart example
    fig, ax = plt.subplots(figsize=(20, 2))
    ax.bar(range(350), [1, 0] * 175, color='red', width=1.0)
    ax.axis('off')
    relative_path = "test_gap_image.png"
    relative_path = "C:/Users/simon/AppData/Roaming/LibreOffice/4/user/Scripts/python/images/"
    relative_path = f"{relative_path}test_gap_image.png"
    print(f"relative_path: {relative_path}")
    # Convert to absolute path
    absolute_path = os.path.abspath(relative_path)

    # Debug: Print the absolute path
    print(f"Attempting to save file to: {absolute_path}")
    plt.savefig(relative_path, bbox_inches='tight', pad_inches=0, transparent=True)
    plt.close()
    debug_print("Matplotlib test complete")

def image_test():
    debug_print("Image test")
    nickname = "test"
    first_date = "01/01/2023"
    last_date = "01/02/2023"
    gaps = []
    rows = [{"Date": datetime.strptime("01/01/2023", "%d/%m/%Y").date()},
            {"Date": datetime.strptime("05/01/2023", "%d/%m/%Y").date()},
            {"Date": datetime.strptime("01/02/2023", "%d/%m/%Y").date()}]
    output_dir = "/test_output/"
    generate_gap_image(nickname, first_date, last_date, gaps, rows, output_dir)


def generate_gap_image(nickname, first_date, last_date, gaps, rows, output_dir):
    """
    Generates an image visualizing where the gaps are in the dataset.
    All images use the same date range (first_date to last_date).
    Dates are class 'datetime.date'
    """

    # debug_print(f"Generating gap[{gaps}] image for {nickname}, with combined first date: {first_date}, last date: {last_date}")
    debug_print(f"Generating gap image for {nickname}")
    # Debug: Check input parameters
    # debug_print(f"output_dir: {output_dir}")

    # Parse dates (assuming first_date and last_date are strings)
    # debug_print("Parsing dates...")
    """
    if isinstance(first_date, str):
        # debug_print("first date is instance")
        first_date = datetime.strptime(first_date, "%d/%m/%Y").date()  # Convert to datetime.date
    else:
        debug_print("first date is not instance")
    if isinstance(last_date, str):
        # debug_print("last date is instance")
        last_date = datetime.strptime(last_date, "%d/%m/%Y").date()  # Convert to datetime.date
    else:
        # debug_print("last date is not instance")
        pass
    """

    # debug_print(f"Parsed first_date: {first_date}")
    # debug_print(f"Parsed last_date: {last_date}")

    # Create a list of all dates in the range
    # debug_print("Generating all_dates list...")
    all_dates = [first_date + timedelta(days=x) for x in range((last_date - first_date).days + 1)]
    # debug_print(f"Total dates in range: {len(all_dates)}")
    # debug_print(f"First date: {all_dates[0]}")
    # debug_print(f"Last date: {all_dates[-1]}")

    # Create a list of 0s representing data absence
    # debug_print("Initializing data_presence list...")
    data_presence = [0] * len(all_dates)  # Initialize with 0s (no data)
    # debug_print(f"data_presence length: {len(data_presence)}")

    # Find the start and end dates of the dataset
    # debug_print("Finding dataset start and end dates...")
    try:
        dataset_start_date = min([row["Date"] for row in rows])  # Already datetime.date
        dataset_end_date = max([row["Date"] for row in rows])  # Already datetime.date
        # debug_print(f"Dataset start date: {dataset_start_date}")
        # debug_print(f"Dataset end date: {dataset_end_date}")
    except Exception as e:
        # debug_print(f"Error finding dataset start/end dates: {str(e)}")
        return ""

    # Set data_presence to 1 for the dataset range
    # debug_print("Setting data_presence for dataset range...")
    for i, date in enumerate(all_dates):
        if dataset_start_date <= date <= dataset_end_date:
            data_presence[i] = 1
    # debug_print(f"data_presence after dataset range: {data_presence}")

    # Apply gaps to data_presence
    # debug_print("Applying gaps to data_presence...")
    for gap in gaps:
        gap_start, gap_end = gap  # Unpack the tuple
        if isinstance(gap_start, str):
            gap_start = datetime.strptime(gap_start, "%d/%m/%Y").date()  # Convert to datetime.date
        if isinstance(gap_end, str):
            gap_end = datetime.strptime(gap_end, "%d/%m/%Y").date()  # Convert to datetime.date
        for i, date in enumerate(all_dates):
            if gap_start <= date <= gap_end:
                data_presence[i] = 0  # Mark data as missing
    # debug_print(f"data_presence after gaps: {data_presence}")

    # Debug: Check data_presence and all_dates before plotting
    # debug_print("Checking data_presence and all_dates before plotting...")
    # debug_print(f"Length of all_dates: {len(all_dates)}")
    # debug_print(f"Length of data_presence: {len(data_presence)}")
    # debug_print(f"Sample of all_dates: {all_dates[:5]}")
    # debug_print(f"Sample of data_presence: {data_presence[:5]}")

    # Validate data before plotting
    if not all_dates or not data_presence:
        # debug_print("Error: all_dates or data_presence is empty")
        return ""
    if len(all_dates) != len(data_presence):
        # debug_print("Error: all_dates and data_presence have different lengths")
        return ""

    # Create the bar chart
    # debug_print("Creating bar chart...")
    try:
        fig, ax = plt.subplots(figsize=(10, 2))
        # fig, ax = plt.subplots(figsize=(30, 2))
        ax.fill_between(range(len(all_dates)), data_presence, color='red', step="pre")
        ax.axis('off')
    except Exception as e:
        debug_print(f"Error creating plot: {e}")
        return ""

    # Save the image
    # debug_print(f"Saving image in {output_dir}...")
    if not os.path.exists(output_dir):
        try:
            os.makedirs(output_dir)
        except Exception as e:
            debug_print(f"Error creating output directory: {e}")
            return ""
    file_path = os.path.join(output_dir, f"{nickname.replace(' ', '_')}_gaps.png")
    try:
        plt.savefig(file_path, bbox_inches='tight', pad_inches=0, transparent=True)
        plt.close()
    except Exception as e:
        debug_print(f"Error saving image: {e}")
        return ""

    # debug_print(f"Generated gap image for {nickname} saved at: {file_path}")
    return file_path


def test_plot():
    try:
        debug_print("test_plot started")
        # Create a simple bar chart
        fig, ax = plt.subplots(figsize=(10, 2))
        ax.bar([0, 1, 2], [1, 2, 3], color='blue', width=0.5)
        ax.axis('off')

        # Save the plot to a file
        output_dir = "C:/Users/simon/AppData/Roaming/LibreOffice/4/user/Scripts/python/images"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        file_path = os.path.join(output_dir, "test_plot.png")
        plt.savefig(file_path, bbox_inches='tight', pad_inches=0, transparent=True)
        plt.close()

        debug_print(f"Test plot saved as '{file_path}'")
        return file_path

    except Exception as e:
        debug_print(f"Error in test_plot: {str(e)}")
        return ""
    
def main():
    """Main function for debugging."""
    try:
        debug_print("Starting debug run")
        matpotlib_test()  # for testing
        image_test()
        # return status, ""
    except Exception as e:
        debug_print(f"Unexpected error: {str(e)}")
    
# Add this at the end of your file
if __name__ == "__main__":
    main()