"""
Financial Reports Module
Provides category-based spending analysis with charts and Excel export
"""

import pandas as pd
from datetime import datetime, timedelta
import os

# Matplotlib imports for chart generation
try:
    import matplotlib
    matplotlib.use('Agg')  # Use non-interactive backend
    import matplotlib.pyplot as plt
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    # Create placeholder classes for graceful degradation
    class Figure:
        def __init__(self, *args, **kwargs):
            pass
    class FigureCanvas:
        def __init__(self, *args, **kwargs):
            pass
    plt = None

class ReportGenerator:
    """Generate financial reports from transaction data"""
    
    def __init__(self, main_window=None):
        self.figure_size = (10, 6)
        self.dpi = 100
        self.main_window = main_window  # Reference to main window for category colors
        
    def generate_category_summary(self, df):
    # Fallback logic for category summary (if needed)
    # If you need to fallback to categorized data, implement here
        
        # Filter out uncategorized transactions for the report
        categorized_df = df[df['My Cat'].notna() & (df['My Cat'] != '')]
        
        if categorized_df.empty:
            return {
                'summary_table': pd.DataFrame(),
                'total_transactions': len(df),
                'total_amount': df['Amount'].sum() if 'Amount' in df.columns else 0,
                'date_range': self._get_date_range_string(df),
                'categories_count': 0,
                'uncategorized_count': len(df)
            }
        
        # Group by category and calculate statistics
        summary = categorized_df.groupby('My Cat').agg({
            'Amount': ['sum', 'count', 'mean'],
            'ID': 'count'
        }).round(2)
        
        # Flatten column names
        summary.columns = ['Total_Amount', 'Transaction_Count', 'Average_Amount', 'ID_Count']
        summary = summary.drop('ID_Count', axis=1)  # Remove duplicate count
        
        # Calculate percentages
        total_amount = summary['Total_Amount'].sum()
        summary['Percentage'] = (summary['Total_Amount'] / total_amount * 100).round(1)
        
        # Sort by total amount (descending)
        summary = summary.sort_values('Total_Amount', ascending=False)
        
        # Format for display
        summary_display = summary.copy()
        summary_display['Total_Amount'] = summary_display['Total_Amount'].apply(lambda x: f"£{x:,.2f}")
        summary_display['Average_Amount'] = summary_display['Average_Amount'].apply(lambda x: f"£{x:,.2f}")
        summary_display['Percentage'] = summary_display['Percentage'].apply(lambda x: f"{x}%")
        
        # Rename columns for display
        summary_display.columns = ['Total Amount', 'Transactions', 'Average', 'Percentage']
        
        return {
            'summary_table': summary_display,
            'raw_summary': summary,  # For charts (numeric values)
            'total_transactions': len(df),
            'categorized_transactions': len(categorized_df),
            'uncategorized_count': len(df) - len(categorized_df),
            'total_amount': df['Amount'].sum() if 'Amount' in df.columns else 0,
            'categorized_amount': total_amount,
            'date_range': self._get_date_range_string(df),
            'categories_count': len(summary)
        }
    
    def _get_date_range_string(self, df):
    # Docstring temporarily removed to fix syntax errors
        if df is None or df.empty or 'Date' not in df.columns:
            return 'No data'
        try:
            min_date = df['Date'].min()
            max_date = df['Date'].max()
            if pd.isna(min_date) or pd.isna(max_date):
                return 'No valid dates'
            if min_date == max_date:
                return min_date.strftime('%d/%m/%Y')
            else:
                return f"{min_date.strftime('%d/%m/%Y')} - {max_date.strftime('%d/%m/%Y')}"
        except Exception as e:
            print(f"Error formatting date range: {e}")
            return 'Date range error'
    
    def create_category_pie_chart(self, summary_data, parent_widget=None):
    # Docstring temporarily removed to fix syntax errors
        if not MATPLOTLIB_AVAILABLE:
            print("⚠️ matplotlib not available - pie chart generation disabled")
            return self._create_empty_chart("matplotlib not available", parent_widget)
            
        if not summary_data or summary_data['categories_count'] == 0:
            return self._create_empty_chart("No categorized data available", parent_widget)
        
        # Create figure and canvas
        fig = Figure(figsize=self.figure_size, dpi=self.dpi)
        canvas = FigureCanvas(fig)
        if parent_widget:
            canvas.setParent(parent_widget)
        
        ax = fig.add_subplot(111)
        
        # Get data for pie chart
        raw_summary = summary_data['raw_summary']
        categories = raw_summary.index.tolist()
        amounts = raw_summary['Total_Amount'].abs()  # Use absolute values for pie chart
        
        # Limit to top 10 categories for readability
        if len(categories) > 10:
            top_categories = amounts.head(10)
            other_amount = amounts.iloc[10:].sum()
            if other_amount > 0:
                categories = top_categories.index.tolist() + ['Others']
                amounts = top_categories.tolist() + [other_amount]
            else:
                categories = top_categories.index.tolist()
                amounts = top_categories.tolist()
        
        # Create pie chart
        colors = plt.cm.Set3(range(len(categories)))
        wedges, texts, autotexts = ax.pie(amounts, labels=categories, autopct='%1.1f%%', 
                                         colors=colors, startangle=90)
        
        # Improve text readability
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_weight('bold')
            autotext.set_fontsize(9)
        
        for text in texts:
            text.set_fontsize(8)
        
        ax.set_title(f'Spending by Category\n({summary_data["date_range"]})', 
                    fontsize=12, fontweight='bold', pad=20)
        
        # Equal aspect ratio ensures that pie is drawn as a circle
        ax.axis('equal')
        
        fig.tight_layout()
        return canvas
    
    def create_category_bar_chart(self, summary_data, parent_widget=None):
    # Removed stray triple-quoted string and comment lines
        if not MATPLOTLIB_AVAILABLE:
            print("⚠️ matplotlib not available - bar chart generation disabled")
            return self._create_empty_chart("matplotlib not available", parent_widget)
            
        if not summary_data or summary_data['categories_count'] == 0:
            return self._create_empty_chart("No categorized data available", parent_widget)
        
        # Create figure and canvas
        fig = Figure(figsize=self.figure_size, dpi=self.dpi)
        canvas = FigureCanvas(fig)
        if parent_widget:
            canvas.setParent(parent_widget)
        
        ax = fig.add_subplot(111)
        
        # Get data for bar chart
        raw_summary = summary_data['raw_summary']
        categories = raw_summary.index.tolist()
        amounts = raw_summary['Total_Amount'].tolist()
        
        # Limit to top 15 categories for readability
        if len(categories) > 15:
            categories = categories[:15]
            amounts = amounts[:15]
        
        # Create bar chart
        bars = ax.bar(range(len(categories)), amounts, 
                     color=plt.cm.Set3(range(len(categories))))
        
        # Set y-axis limits to start from 0 and eliminate negative space
        ax.set_ylim(0, max(amounts) * 1.1 if amounts else 1)
        
        # Customize appearance
        ax.set_xlabel('Categories', fontweight='bold')
        ax.set_ylabel('Amount (£)', fontweight='bold')
        ax.set_title(f'Spending by Category\n({summary_data["date_range"]})', 
                    fontsize=12, fontweight='bold', pad=20)
        
        # Set x-axis labels
        ax.set_xticks(range(len(categories)))
        ax.set_xticklabels(categories, rotation=45, ha='right', fontsize=9)
        
        # Format y-axis with currency
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'£{x:,.0f}'))
        
        # Add value labels on bars
        for i, (bar, amount) in enumerate(zip(bars, amounts)):
            height = bar.get_height()
            ax.annotate(f'£{amount:,.0f}',
                       xy=(bar.get_x() + bar.get_width() / 2, height),
                       xytext=(0, 3),  # 3 points vertical offset
                       textcoords="offset points",
                       ha='center', va='bottom', fontsize=8)
        
        # Add grid for better readability
        ax.grid(axis='y', alpha=0.3)
        ax.set_axisbelow(True)
        
        fig.tight_layout()
        return canvas
    
    def _create_empty_chart(self, message, parent_widget=None):
    # Docstring removed to fix syntax errors
        if not MATPLOTLIB_AVAILABLE:
            # Return a simple widget or None when matplotlib is not available
            from PyQt5.QtWidgets import QLabel
            label = QLabel(message)
            if parent_widget:
                label.setParent(parent_widget)
            return label
            
        fig = Figure(figsize=self.figure_size, dpi=self.dpi)
        canvas = FigureCanvas(fig)
        if parent_widget:
            canvas.setParent(parent_widget)
        
        ax = fig.add_subplot(111)
        ax.text(0.5, 0.5, message, ha='center', va='center', 
               transform=ax.transAxes, fontsize=14, 
               bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray"))
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')
        
        fig.tight_layout()
        return canvas
    
    def export_to_excel(self, summary_data, filepath, monthly_pivot_data=None, source_data=None, ui_filter_start_date=None, ui_filter_end_date=None):
        try:
            # Store source data for category analysis
            # Use source_data argument directly

            # Check if we have openpyxl available
            try:
                import openpyxl
                from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
                from openpyxl.utils.dataframe import dataframe_to_rows
                has_openpyxl = True
            except ImportError:
                has_openpyxl = False

            if not has_openpyxl:
                # Basic export using pandas
                with pd.ExcelWriter(filepath, engine='xlsxwriter') as writer:
                    # Summary sheet
                    summary_data['summary_table'].to_excel(writer, sheet_name='Category Summary')

                    # Monthly pivot sheet (if data provided)
                    if monthly_pivot_data is not None and not monthly_pivot_data.empty:
                        try:
                            formatted_pivot = self._format_monthly_pivot_for_export(monthly_pivot_data)

                            # Additional sanitization for xlsxwriter engine
                            # xlsxwriter is more strict about column names than openpyxl
                            safe_columns = []
                            for col in formatted_pivot.columns:
                                safe_col = self._sanitize_excel_column_name(col)
                                safe_columns.append(safe_col)

                            formatted_pivot.columns = safe_columns
                            formatted_pivot.to_excel(writer, sheet_name='Monthly Breakdown', index=False)
                        except Exception as e:
                            print(f"Error exporting monthly pivot with xlsxwriter: {e}")
                            # Continue without monthly data rather than failing completely

                    # Create overview sheet
                    overview_data = {
                        'Metric': ['Total Transactions', 'Categorized Transactions', 'Uncategorized Transactions',
                                  'Total Amount', 'Categorized Amount', 'Date Range', 'Number of Categories'],
                        'Value': [
                            summary_data['total_transactions'],
                            summary_data['categorized_transactions'],
                            summary_data['uncategorized_count'],
                            f"£{summary_data['total_amount']:,.2f}",
                            f"£{summary_data['categorized_amount']:,.2f}",
                            summary_data['date_range'],
                            summary_data['categories_count']
                        ]
                    }
                    overview_df = pd.DataFrame(overview_data)
                    overview_df.to_excel(writer, sheet_name='Overview', index=False)

                return True

            # Enhanced export with formatting using openpyxl
            wb = openpyxl.Workbook()

            # Remove default sheet
            wb.remove(wb.active)

            # Create Overview sheet
            overview_ws = wb.create_sheet("Overview")
            self._create_overview_sheet(overview_ws, summary_data)

            # Create Category Summary sheet
            summary_ws = wb.create_sheet("Category Summary")
            self._create_summary_sheet(summary_ws, summary_data)

            # Create Monthly Breakdown sheet (if data provided)
            if monthly_pivot_data is not None and not monthly_pivot_data.empty:
                monthly_ws = wb.create_sheet("Monthly Breakdown")
                self._create_monthly_pivot_sheet(monthly_ws, monthly_pivot_data)

            # Create category-specific sheets for the first category found (data only, no charts yet)
            temp_files_to_cleanup = []
            if source_data is not None:
                temp_files_to_cleanup = self._create_category_analysis_sheets_data_only(wb, source_data, ui_filter_start_date, ui_filter_end_date)

            # Save workbook FIRST (with data but no charts)
            wb.save(filepath)

            # THEN apply standard auto-width to all columns and uniform width to visual sheets
            self._apply_standard_and_visual_column_widths(wb)

            # NOW insert charts with correct sizing based on actual column widths
            if source_data is not None:
                chart_temp_files = self._insert_charts_with_accurate_sizing(wb, source_data)
                temp_files_to_cleanup.extend(chart_temp_files)

                # 🔍 IMMEDIATE DEBUG SUMMARY - Added directly here since function debug isn't working
                print("\n" + "="*80)
                print("📅 DATE RANGE DEBUG SUMMARY")
                print("="*80)

            # Save again after width adjustments and chart insertion
            wb.save(filepath)

            # THEN cleanup temporary files after Excel has processed them
            for temp_file_path in temp_files_to_cleanup:
                try:
                    # Handle case where temp_file_path might be a list of files
                    if isinstance(temp_file_path, list):
                        for individual_file in temp_file_path:
                            if os.path.exists(individual_file):
                                os.remove(individual_file)
                                print(f"🧹 Cleaned up temporary file: {individual_file}")
                    else:
                        if os.path.exists(temp_file_path):
                            os.remove(temp_file_path)
                            print(f"🧹 Cleaned up temporary file: {temp_file_path}")
                except Exception as cleanup_error:
                    print(f"⚠️ Could not cleanup temp file {temp_file_path}: {cleanup_error}")

            return True

        except Exception as e:
            print(f"Error exporting to Excel: {e}")
            return False
    
    def _create_overview_sheet(self, worksheet, summary_data):
    # Removed docstring
        try:
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            
            # Header
            worksheet['A1'] = 'Financial Report Overview'
            worksheet['A1'].font = Font(size=16, bold=True)
            worksheet['A1'].fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
            worksheet['A1'].font = Font(size=16, bold=True, color='FFFFFF')
            worksheet.merge_cells('A1:B1')
            
            # Overview data
            overview_data = [
                ['Generated', datetime.now().strftime('%d/%m/%Y %H:%M')],
                ['Date Range', summary_data['date_range']],
                ['', ''],
                ['Total Transactions', summary_data['total_transactions']],
                ['Categorized Transactions', summary_data['categorized_transactions']],
                ['Uncategorized Transactions', summary_data['uncategorized_count']],
                ['', ''],
                ['Total Amount', f"£{summary_data['total_amount']:,.2f}"],
                ['Categorized Amount', f"£{summary_data['categorized_amount']:,.2f}"],
                ['', ''],
                ['Number of Categories', summary_data['categories_count']]
            ]
            
            for row_idx, (label, value) in enumerate(overview_data, 3):
                worksheet[f'A{row_idx}'] = label
                worksheet[f'B{row_idx}'] = value
                
                if label:  # Non-empty labels
                    worksheet[f'A{row_idx}'].font = Font(bold=True)
            
            # Column widths will be handled by _apply_standard_and_visual_column_widths()
            
        except Exception as e:
            print(f"Error creating overview sheet: {e}")
    
    def _create_summary_sheet(self, worksheet, summary_data):
    # Removed docstring
        try:
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils.dataframe import dataframe_to_rows
            
            # Header
            worksheet['A1'] = 'Category Summary'
            worksheet['A1'].font = Font(size=16, bold=True)
            worksheet['A1'].fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
            worksheet['A1'].font = Font(size=16, bold=True, color='FFFFFF')
            worksheet.merge_cells('A1:E1')
            
            # Add DataFrame to sheet
            df = summary_data['summary_table']
            
            # Headers
            headers = ['Category'] + list(df.columns)
            for col_idx, header in enumerate(headers, 1):
                cell = worksheet.cell(row=3, column=col_idx, value=header)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color='D9E1F2', end_color='D9E1F2', fill_type='solid')
            
            # Data
            for row_idx, (index, row) in enumerate(df.iterrows(), 4):
                worksheet.cell(row=row_idx, column=1, value=index)  # Category name
                for col_idx, value in enumerate(row, 2):
                    worksheet.cell(row=row_idx, column=col_idx, value=value)
            
            # Column widths will be handled by _apply_standard_and_visual_column_widths()
            
        except Exception as e:
            print(f"Error creating summary sheet: {e}")
    
    def _format_monthly_pivot_for_export(self, pivot_df):
    # Removed docstring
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
            print(f"Error formatting pivot table for export: {e}")
            import traceback
            traceback.print_exc()
            return pivot_df
    
    def _sanitize_excel_column_name(self, name):
    # Removed docstring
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
    
    def _print_date_range_debug_summary(self, debug_info_list):
    # Removed docstring
        # Debug summary simplified for production use
        pass
    
    def _create_category_analysis_sheets(self, workbook, source_data):
    # Removed docstring
        temp_files_to_cleanup = []
        try:
            if source_data is None or source_data.empty:
                print("No source data available for category analysis")
                return temp_files_to_cleanup
            
            # Check if we have the required columns
            if 'My Cat' not in source_data.columns:
                print("'My Cat' column not found in source data")
                return temp_files_to_cleanup
            
            # Get all categorized transactions
            categorized_data = source_data[
                source_data['My Cat'].notna() & 
                (source_data['My Cat'].str.strip() != '')
            ].copy()
            
            if categorized_data.empty:
                print("No categorized transactions found")
                return temp_files_to_cleanup
            
            # Get the first category
            first_category = categorized_data['My Cat'].iloc[0]
            print(f"Creating analysis sheets for category: '{first_category}'")
            
            # Filter data for this category
            category_data = categorized_data[categorized_data['My Cat'] == first_category].copy()
            
            if category_data.empty:
                print(f"No transactions found for category '{first_category}'")
                return temp_files_to_cleanup
            
            # Create the raw data sheet
            self._create_category_data_sheet(workbook, category_data, first_category)
            
            # Create the visual chart sheet and collect temp files
            chart_temp_files = self._create_category_chart_sheet(workbook, category_data, first_category)
            if chart_temp_files:
                temp_files_to_cleanup.extend(chart_temp_files)
            
        except Exception as e:
            print(f"Error creating category analysis sheets: {e}")
        
        return temp_files_to_cleanup
    
    def _create_category_analysis_sheets_data_only(self, workbook, source_data, ui_filter_start_date=None, ui_filter_end_date=None):
    # Removed docstring
        # No try/except needed here
        debug_info = {
            'function': 'Individual Category Analysis Sheets',
            'source_data_count': 0,
            'categorized_data_count': 0,
            'date_range_source': '',
            'min_date': None,
            'max_date': None,
            'total_months': 0,
            'month_list': [],
            'categories_found': []
        }
        if source_data is None or source_data.empty:
            return []
        debug_info['source_data_count'] = len(source_data)
        # Check if we have the required columns
        if 'My Cat' not in source_data.columns:
            return []
        # Get all categorized transactions
        categorized_data = source_data[
            source_data['My Cat'].notna() & 
            (source_data['My Cat'].str.strip() != '')
        ].copy()
        debug_info['categorized_data_count'] = len(categorized_data)
        if categorized_data.empty:
            return []
        # Get ALL unique categories (not just the first one)
        all_categories = sorted(categorized_data['My Cat'].unique())
        debug_info['categories_found'] = all_categories
        # Calculate the complete date range from UI FILTER DATES
        # This ensures we show all months in the user's filtered date range, not just months with categorized data
        complete_date_range = None
        if ui_filter_start_date is not None and ui_filter_end_date is not None:
            min_date = ui_filter_start_date
            max_date = ui_filter_end_date
            debug_info['date_range_source'] = 'UI FILTER DATES (user selected range)'
            debug_info['min_date'] = min_date
            debug_info['max_date'] = max_date
            # Generate ALL months in the filtered date range
            from pandas import period_range
            complete_date_range = period_range(start=min_date, end=max_date, freq='M').tolist()
            debug_info['total_months'] = len(complete_date_range)
            debug_info['month_list'] = [p.strftime('%m/%Y') for p in complete_date_range]
        elif not source_data.empty and 'Date' in source_data.columns:
            # Fallback to source data if UI filter dates not provided
            source_data_copy = source_data.copy()
            source_data_copy['date'] = pd.to_datetime(source_data_copy['Date'])
            min_date = source_data_copy['date'].min()
            max_date = source_data_copy['date'].max()
            debug_info['date_range_source'] = 'SOURCE DATA (fallback - includes uncategorized)'
            debug_info['min_date'] = min_date
            debug_info['max_date'] = max_date
            # Generate ALL months in the filtered date range
            from pandas import period_range
            complete_date_range = period_range(start=min_date, end=max_date, freq='M').tolist()
            debug_info['total_months'] = len(complete_date_range)
            debug_info['month_list'] = [p.strftime('%m/%Y') for p in complete_date_range]
        elif not source_data.empty and not categorized_data.empty:
            # Fallback to categorized data if source data is not available
            categorized_data_copy = categorized_data.copy()
            categorized_data_copy['date'] = pd.to_datetime(categorized_data_copy['Date'])
            min_date = categorized_data_copy['date'].min()
            max_date = categorized_data_copy['date'].max()
            debug_info['date_range_source'] = 'CATEGORIZED DATA ONLY (fallback)'
            debug_info['min_date'] = min_date
            debug_info['max_date'] = max_date
            from pandas import period_range
            complete_date_range = period_range(start=min_date, end=max_date, freq='M').tolist()
            debug_info['total_months'] = len(complete_date_range)
            debug_info['month_list'] = [p.strftime('%m/%Y') for p in complete_date_range]
        # Create a single sheet per category with summary/charts in rows 1-10 and data table from row 11
        for category_name in all_categories:
            print(f"Creating unified sheet for category: '{category_name}'")
            # Filter data for this category
            category_data = categorized_data[categorized_data['My Cat'] == category_name].copy()
            if category_data.empty:
                print(f"No transactions found for category '{category_name}'")
                continue
            # Create the unified sheet
            self._create_category_unified_sheet(workbook, category_data, category_name, complete_date_range)
        # No temp files to clean up in this logic
        return []

    def _write_category_data_table(self, sheet, category_data, start_row=11):
    # Removed docstring
        from openpyxl.styles import Font, Alignment
        import pandas as pd
        # Write headers
        headers = list(category_data.columns)
        for col_idx, header in enumerate(headers, start=1):
            cell = sheet.cell(row=start_row, column=col_idx, value=header)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')
        # Write data rows
        for row_idx, (_, row) in enumerate(category_data.iterrows(), start=start_row+1):
            for col_idx, value in enumerate(row, start=1):
                cell = sheet.cell(row=row_idx, column=col_idx, value=value)
                cell.alignment = Alignment(horizontal='left')
        # Create a placeholder debug entry for now - real consolidated sheet will be created after charts
        consolidated_debug = {
            'function': 'Consolidated Categories Visual Sheet (Deferred)',
            'note': 'Will be created by copy-paste after individual charts are inserted'
        }
    
    def _insert_charts_with_accurate_sizing(self, workbook, source_data):
    # Removed docstring
        temp_files_to_cleanup = []
        try:
            if source_data is None or source_data.empty:
                print("No source data available for chart insertion")
                return temp_files_to_cleanup
            
            # Check if we have the required columns
            if 'My Cat' not in source_data.columns:
                print("'My Cat' column not found in source data")
                return temp_files_to_cleanup
            
            # Get all categorized transactions
            categorized_data = source_data[
                source_data['My Cat'].notna() & 
                (source_data['My Cat'].str.strip() != '')
            ].copy()
            
            if categorized_data.empty:
                print("No categorized transactions found")
                return temp_files_to_cleanup
            
            # Get ALL unique categories (not just the first one)
            all_categories = sorted(categorized_data['My Cat'].unique())
            # Insert charts into individual Visual sheets for each category
            for i, category_name in enumerate(all_categories):
                
                # Filter data for this category
                category_data = categorized_data[categorized_data['My Cat'] == category_name].copy()
                
                if category_data.empty:
                    continue
                
                try:
                    # Insert chart into the existing individual Visual sheet AND simultaneously into Categories Visual
                    chart_temp_files = self._insert_chart_into_visual_sheet(workbook, category_data, category_name)
                    if chart_temp_files:
                        temp_files_to_cleanup.extend(chart_temp_files) if isinstance(chart_temp_files, list) else temp_files_to_cleanup.append(chart_temp_files)
                except Exception as e:
                    print(f"ERROR creating charts for '{category_name}': {e}")
                    import traceback
                    traceback.print_exc()
            
            # Create consolidated Categories Visual by copying from individual sheets
            try:
                # Remove the old consolidated sheet if it exists
                if "Categories Visual" in workbook.sheetnames:
                    workbook.remove(workbook["Categories Visual"])
                
                # Create new consolidated sheet by copying from individual sheets
                consolidated_debug = self._create_consolidated_categories_visual_sheet_copy_paste(workbook, all_categories)
                
            except Exception as copy_error:
                print(f"Error creating copy-paste consolidated sheet: {copy_error}")
                import traceback
                traceback.print_exc()
            
        except Exception as e:
            print(f"Error inserting charts with accurate sizing: {e}")
        
        return temp_files_to_cleanup
    
    def _determine_charts_needed_for_category(self, visual_sheet, category_data_row, invertDisplay=True):
    # Removed docstring
        try:
            # Extract monthly data from the data row for this category
            monthly_data = self._extract_monthly_data_from_sheet(visual_sheet, category_data_row)
            if not monthly_data:
                return 0
            
            # Separate positive and negative values based on DISPLAY values (after invertDisplay logic)
            display_positive_values = []
            display_negative_values = []
            
            for v in monthly_data.values():
                display_value = -v if invertDisplay else v
                if display_value > 0:
                    display_positive_values.append(display_value)
                elif display_value < 0:
                    display_negative_values.append(display_value)
            
            charts_needed = 0
            if display_positive_values:
                charts_needed += 1
            if display_negative_values:
                charts_needed += 1
                
            return charts_needed
            
        except Exception as e:
            print(f"Error determining charts needed: {e}")
            return 2  # Default to 2 charts for safety

    def _insert_charts_into_consolidated_visual_sheet(self, workbook, categorized_data, all_categories):
    # Removed docstring
        temp_files_to_cleanup = []
        
        try:
            if 'Categories Visual' not in workbook.sheetnames:
                print(f"⚠️ 'Categories Visual' sheet not found - skipping chart insertion")
                return temp_files_to_cleanup
            
            visual_sheet = workbook['Categories Visual']
            print(f"📊 Inserting charts into consolidated 'Categories Visual' sheet for {len(all_categories)} categories")
            print(f"🎯 Using DYNAMIC SPACING: Adapt spacing based on number of charts per category")
            
            # DYNAMIC APPROACH: Calculate spacing based on actual charts needed per category
            current_row = 7  # Start at row 7 (first category data row)
            
            for category_idx, category_name in enumerate(all_categories):
                try:
                    print(f"   📈 Category {category_idx + 1}/{len(all_categories)}: '{category_name}'")
                    
                    # First, determine how many charts this category needs
                    charts_needed = self._determine_charts_needed_for_category(visual_sheet, current_row, invertDisplay=True)
                    print(f"      🎨 Charts needed: {charts_needed}")
                    
                    category_data_row = current_row
                    
                    if charts_needed == 0:
                        print(f"      ⏭️ Skipping '{category_name}' - no charts needed")
                        current_row += 2  # Just data row + 1 spacer
                        continue
                    elif charts_needed == 1:
                        # 3 rows: data (1) + empty (1) + chart (1), then 1 spacer = 4 total
                        chart_row = current_row + 2
                        category_positive_chart_row = chart_row
                        category_negative_chart_row = chart_row  # Same row for single chart
                        next_row = current_row + 4  # 3 rows + 1 spacer
                        print(f"      📊 Single chart layout - Data: {category_data_row}, Chart: {chart_row}")
                    else:
                        # 5 rows: data (1) + empty (1) + positive chart (1) + negative chart (1) + empty (1), then 1 spacer = 6 total
                        category_positive_chart_row = current_row + 2
                        category_negative_chart_row = current_row + 4
                        next_row = current_row + 6  # 5 rows + 1 spacer
                        print(f"      📊 Dual chart layout - Data: {category_data_row}, Positive: {category_positive_chart_row}, Negative: {category_negative_chart_row}")
                    
                    print(f"      📊 Data row: {category_data_row}")
                    print(f"      📈 Positive chart row: {category_positive_chart_row}")
                    print(f"      📉 Negative chart row: {category_negative_chart_row}")
                    
                    
                    # Get month columns for the consolidated sheet
                    month_columns = self._find_month_columns_in_sheet(visual_sheet)
                    if not month_columns:
                        print(f"   ⚠️ No month columns found in consolidated sheet - skipping charts for '{category_name}'")
                        current_row = next_row
                        continue
                    
                    uniform_width = 10  # Standard width used for Visual sheets
                    
                    # Extract monthly data from the data row for this category
                    monthly_data = self._extract_monthly_data_from_sheet(visual_sheet, category_data_row)
                    if not monthly_data:
                        print(f"   ⚠️ No monthly data found for '{category_name}' - skipping charts")
                        current_row = next_row
                        continue
                    
                    # Create charts with dynamic positioning
                    chart_temp_files = self._create_and_insert_chart_with_actual_widths(
                        visual_sheet,
                        monthly_data,
                        category_name, 
                        month_columns,
                        uniform_width,
                        fixed_positive_row=category_positive_chart_row,
                        fixed_negative_row=category_negative_chart_row,
                        invertDisplay=True  # Enable inverted display for testing
                    )
                    
                    if chart_temp_files:
                        if isinstance(chart_temp_files, list):
                            temp_files_to_cleanup.extend(chart_temp_files)
                        else:
                            temp_files_to_cleanup.append(chart_temp_files)
                        print(f"   ✅ Charts inserted for '{category_name}' using dynamic spacing")
                    else:
                        print(f"   ❌ Failed to create charts for '{category_name}'")
                    
                    # Move to next category position
                    current_row = next_row
                    
                except Exception as e:
                    print(f"   ❌ Error inserting charts for '{category_name}': {e}")
                    # Move to next position even on error to avoid infinite loop
                    current_row = current_row + 6  # Fallback spacing
            
            print(f"✅ Completed chart insertion into consolidated 'Categories Visual' sheet using dynamic spacing")
            
        except Exception as e:
            print(f"Error inserting charts into consolidated Visual sheet: {e}")
            import traceback
            traceback.print_exc()
        
        return temp_files_to_cleanup
    
    def _create_category_unified_sheet(self, workbook, category_data, category_name, complete_date_range=None):
        # Create the sheet
        safe_sheet_name = self._sanitize_sheet_name(category_name)
        sheet = workbook.create_sheet(safe_sheet_name)

        # --- Summary/Charts Section (Rows 1–10) ---
        # Row 1: Category Title
        sheet['A1'] = f"Category: {category_name}"
        from openpyxl.styles import Font, PatternFill
        sheet['A1'].font = Font(size=14, bold=True)
        sheet['A1'].fill = PatternFill(start_color='D9E1F2', end_color='D9E1F2', fill_type='solid')

        # Row 2: Date Range
        date_range = self._get_date_range_string(category_data)
        sheet['A2'] = f"Date Range: {date_range}"
        sheet['A2'].font = Font(italic=True)

        # Row 3: Total Transactions
        sheet['A3'] = f"Total Transactions: {len(category_data)}"

        # Row 4: Total Amount
        total_amount = category_data['Amount'].sum() if 'Amount' in category_data.columns else 0
        sheet['A4'] = f"Total Amount: £{total_amount:,.2f}"

        # Row 5: Placeholder for Pie Chart
        sheet['A5'] = "[Pie Chart Placeholder]"

        # Row 6: Placeholder for Bar Chart
        sheet['A6'] = "[Bar Chart Placeholder]"

        # Optionally, you could generate and insert images here using openpyxl's image support
        # For now, just placeholders

        # --- Transaction Table Section (Row 11 onward) ---
        self._write_category_data_table(sheet, category_data, start_row=11)
