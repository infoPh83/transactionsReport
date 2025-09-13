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

# Optional imports for enhanced styling - imported only when needed
try:
    import seaborn as sns
    SEABORN_AVAILABLE = True
except ImportError:
    SEABORN_AVAILABLE = False

class ReportGenerator:
    """Generate financial reports from transaction data"""
    
    def __init__(self, main_window=None):
        self.figure_size = (10, 6)
        self.dpi = 100
        self.main_window = main_window  # Reference to main window for category colors
        
    def generate_category_summary(self, df):
        """
        Generate category summary statistics from filtered DataFrame
        
        Args:
            df (pd.DataFrame): Filtered transaction data
            
        Returns:
            dict: Summary statistics and data for charts
        """
        if df is None or df.empty:
            return {
                'summary_table': pd.DataFrame(),
                'total_transactions': 0,
                'total_amount': 0,
                'date_range': 'No data',
                'categories_count': 0
            }
        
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
        """Get formatted date range string from DataFrame"""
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
        """
        Create a pie chart showing category spending breakdown
        
        Args:
            summary_data (dict): Output from generate_category_summary
            parent_widget: Qt parent widget for the canvas
            
        Returns:
            FigureCanvas: Qt widget containing the chart
        """
        if not MATPLOTLIB_AVAILABLE:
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
        """
        Create a bar chart showing category spending amounts
        
        Args:
            summary_data (dict): Output from generate_category_summary
            parent_widget: Qt parent widget for the canvas
            
        Returns:
            FigureCanvas: Qt widget containing the chart
        """
        if not MATPLOTLIB_AVAILABLE:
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
        """Create an empty chart with a message"""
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
    
    def export_to_excel_optimized(self, summary_data, filepath, monthly_pivot_data=None, source_data=None, ui_filter_start_date=None, ui_filter_end_date=None):
        """OPTIMIZED export: Creates 'All Transactions' + 'Categories Visual' ONLY (no individual sheets)"""
        try:
            from openpyxl import Workbook
            import os
            
            # Store source data for use in sheet creation
            if source_data is not None:
                self._source_data = source_data
            
            wb = Workbook()
            
            # Remove default sheet
            if 'Sheet' in wb.sheetnames:
                wb.remove(wb['Sheet'])
            
            # Create Overview sheet
            print("Creating Overview sheet...")
            overview_sheet = wb.create_sheet("Overview")
            self._create_overview_sheet(overview_sheet, summary_data)
            
            # Create Category Summary sheet  
            print("Creating Category Summary sheet...")
            summary_sheet = wb.create_sheet("Category Summary")
            self._create_summary_sheet(summary_sheet, summary_data)
            
            # OPTIMIZED APPROACH: Create ONLY the sheets we need
            temp_files_to_cleanup = []
            if hasattr(self, '_source_data') and self._source_data is not None:
                print(f"🎯 OPTIMIZED: Creating essential sheets from {len(self._source_data)} transactions...")
                
                # CREATE THE "ALL TRANSACTIONS" SHEET (same as before)
                try:
                    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
                    
                    # Get all categorized transactions
                    categorized_data = self._source_data[
                        self._source_data['My Cat'].notna() & 
                        (self._source_data['My Cat'].str.strip() != '')
                    ].copy()
                    
                    if not categorized_data.empty:
                        # Create the "All Transactions" sheet
                        all_trans_sheet = wb.create_sheet("All Transactions")
                        
                        # Format data like the main table display (using existing logic)
                        formatted_data = self._format_data_for_display(categorized_data.copy())
                        
                        # Header
                        all_trans_sheet['A1'] = f'All Categorized Transactions'
                        all_trans_sheet['A1'].font = Font(size=14, bold=True, color='FFFFFF')
                        all_trans_sheet['A1'].fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
                        
                        # Merge header across relevant columns
                        num_cols = len(formatted_data.columns)
                        if num_cols > 1:
                            col_letter = chr(64 + num_cols)  # Convert to column letter
                            all_trans_sheet.merge_cells(f'A1:{col_letter}1')
                        
                        # Column headers (row 2)
                        for col_idx, col_name in enumerate(formatted_data.columns, start=1):
                            cell = all_trans_sheet.cell(row=2, column=col_idx, value=col_name)
                            cell.font = Font(bold=True, color='FFFFFF')
                            cell.fill = PatternFill(start_color='4F81BD', end_color='4F81BD', fill_type='solid')
                            cell.alignment = Alignment(horizontal='center')
                        
                        # Data rows
                        for row_idx, (_, row_data) in enumerate(formatted_data.iterrows(), start=3):
                            for col_idx, value in enumerate(row_data, start=1):
                                cell = all_trans_sheet.cell(row=row_idx, column=col_idx, value=value)
                                # Apply borders
                                thin_border = Border(
                                    left=Side(style='thin'), right=Side(style='thin'),
                                    top=Side(style='thin'), bottom=Side(style='thin')
                                )
                                cell.border = thin_border
                        
                        # Width adjustment is handled by _create_all_transactions_data_sheet with proper date formatting
                        
                        print(f"✅ Successfully created 'All Transactions' sheet with {len(formatted_data)} transactions")
                    else:
                        print("No categorized transactions found for All Transactions sheet")
                        
                except Exception as e:
                    print(f"Error creating All Transactions sheet: {e}")
                    import traceback
                    traceback.print_exc()
                
                # CREATE CATEGORIES VISUAL DIRECTLY (no individual sheets)
                visual_temp_files = self._create_categories_visual_only_optimized(wb, self._source_data, ui_filter_start_date, ui_filter_end_date)
                temp_files_to_cleanup.extend(visual_temp_files)
                
                print("🎯 OPTIMIZED: Essential sheets creation completed")
            else:
                print("No source data available for optimized sheets creation")
            
            # Apply column width optimization
            print("📏 Applying column width optimization...")
            self._apply_standard_and_visual_column_widths(wb)
            
            # Save the workbook
            wb.save(filepath)
            
            # Cleanup temporary files
            for temp_file in temp_files_to_cleanup:
                try:
                    if os.path.exists(temp_file):
                        os.remove(temp_file)
                        print(f"🧹 Cleaned up temporary file: {temp_file}")
                except Exception as e:
                    print(f"Warning: Could not cleanup temporary file {temp_file}: {e}")
            
            print(f"✅ OPTIMIZED export successful! File created: {filepath}")
            
            # Get file size for verification
            if os.path.exists(filepath):
                file_size = os.path.getsize(filepath)
                print(f"📁 File size: {file_size:,} bytes")
            
            return True
            
        except Exception as e:
            print(f"Error in OPTIMIZED export: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def export_to_excel(self, summary_data, filepath, monthly_pivot_data=None, source_data=None, ui_filter_start_date=None, ui_filter_end_date=None):
        """
        Export report data to Excel file
        
        Args:
            summary_data (dict): Output from generate_category_summary
            filepath (str): Path to save Excel file
            monthly_pivot_data (pd.DataFrame): Monthly pivot table data
            source_data (pd.DataFrame): Original transaction data for category analysis
            ui_filter_start_date (pd.Timestamp): Start date from UI filter
            ui_filter_end_date (pd.Timestamp): End date from UI filter
            
        Returns:
            bool: Success status
        """
        try:
            # Store source data for category analysis
            self._source_data = source_data
            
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
            
            # Create single consolidated sheet with ALL category transactions (data only)
            # AND create individual category visual sheets for the Categories Visual functionality
            temp_files_to_cleanup = []
            if hasattr(self, '_source_data') and self._source_data is not None:
                print(f"Creating consolidated transactions sheet and category visual sheets from {len(self._source_data)} transactions...")
                
                # CREATE THE "ALL TRANSACTIONS" SHEET DIRECTLY (preserves all existing functionality)
                try:
                    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
                    
                    # Get all categorized transactions
                    categorized_data = self._source_data[
                        self._source_data['My Cat'].notna() & 
                        (self._source_data['My Cat'].str.strip() != '')
                    ].copy()
                    
                    if not categorized_data.empty:
                        # Create the "All Transactions" sheet
                        all_trans_sheet = wb.create_sheet("All Transactions")
                        
                        # Format data like the main table display (using existing logic)
                        formatted_data = self._format_data_for_display(categorized_data.copy())
                        
                        # Header
                        all_trans_sheet['A1'] = f'All Categorized Transactions'
                        all_trans_sheet['A1'].font = Font(size=14, bold=True, color='FFFFFF')
                        all_trans_sheet['A1'].fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
                        
                        # Merge header across relevant columns
                        num_cols = len(formatted_data.columns)
                        if num_cols > 1:
                            col_letter = chr(64 + num_cols)  # Convert to column letter
                            all_trans_sheet.merge_cells(f'A1:{col_letter}1')
                        
                        # Column headers (row 2)
                        for col_idx, col_name in enumerate(formatted_data.columns, start=1):
                            cell = all_trans_sheet.cell(row=2, column=col_idx, value=col_name)
                            cell.font = Font(bold=True, color='FFFFFF')
                            cell.fill = PatternFill(start_color='4F81BD', end_color='4F81BD', fill_type='solid')
                            cell.alignment = Alignment(horizontal='center')
                        
                        # Data rows with enhanced formatting
                        for row_idx, (_, row_data) in enumerate(formatted_data.iterrows(), start=3):
                            for col_idx, value in enumerate(row_data, start=1):
                                cell = all_trans_sheet.cell(row=row_idx, column=col_idx, value=value)
                                
                                # Special formatting for Date column
                                col_name = formatted_data.columns[col_idx - 1]
                                if col_name == 'Date' and value is not None:
                                    try:
                                        # Convert to datetime if it's not already
                                        import pandas as pd
                                        from datetime import datetime
                                        
                                        if isinstance(value, str):
                                            # Try parsing as dd/mm/yyyy format
                                            date_obj = pd.to_datetime(value, format='%d/%m/%Y', errors='coerce')
                                            if pd.notna(date_obj):
                                                cell.value = date_obj.date()
                                        elif hasattr(value, 'date'):
                                            cell.value = value.date()
                                        
                                        # Apply date formatting (dd/mm/yyyy display format)
                                        cell.number_format = 'dd/mm/yyyy'
                                    except:
                                        # If date conversion fails, keep original value
                                        pass
                                
                                # Apply borders
                                thin_border = Border(
                                    left=Side(style='thin'), right=Side(style='thin'),
                                    top=Side(style='thin'), bottom=Side(style='thin')
                                )
                                cell.border = thin_border
                        
                        # Apply autofilter to the header row (row 2)
                        if num_cols > 0:
                            all_trans_sheet.auto_filter.ref = f"A2:{chr(64 + num_cols)}{all_trans_sheet.max_row}"
                        
                        # Auto-adjust column widths AFTER formatting is applied
                        for col_idx, col_name in enumerate(formatted_data.columns, start=1):
                            column_letter = chr(64 + col_idx)
                            
                            # Calculate width based on actual display content (skip row 1 title)
                            header_length = len(str(col_name))  # Row 2 header
                            
                            # For width calculation, check actual cell display values from row 2 onwards
                            content_lengths = [header_length]  # Start with header length
                            
                            # Check data rows (starting from row 3, skip title in row 1)
                            for row_idx in range(3, min(all_trans_sheet.max_row + 1, 23)):  # Check up to 20 data rows for efficiency
                                cell_value = all_trans_sheet.cell(row=row_idx, column=col_idx).value
                                
                                if cell_value is not None:
                                    if col_name == 'Date' and hasattr(cell_value, 'strftime'):
                                        # For date columns, use the display format length (dd/mm/yyyy = 10 chars)
                                        display_value = "01/01/2024"  # Representative date format
                                        content_lengths.append(len(display_value))
                                    else:
                                        # For other columns, use string representation
                                        content_lengths.append(len(str(cell_value)))
                            
                            if content_lengths:
                                max_content_length = max(content_lengths)
                            else:
                                max_content_length = header_length
                            
                            # Set reasonable width limits based on column type
                            if col_name == 'Date':
                                # Date column: fixed width for dd/mm/yyyy format
                                adjusted_width = 12  # Perfect for dd/mm/yyyy format
                            elif col_name == 'Description':
                                # Description can be wider but not too wide
                                adjusted_width = min(max(max_content_length + 2, header_length + 2), 40)
                            elif col_name == 'Counter Party':
                                # Counter Party moderate width
                                adjusted_width = min(max(max_content_length + 2, header_length + 2), 25)
                            elif col_name == 'Amount':
                                # Amount column narrower
                                adjusted_width = max(12, header_length + 2)
                            else:
                                # Default for other columns
                                adjusted_width = min(max(max_content_length + 2, header_length + 2), 20)
                            
                            all_trans_sheet.column_dimensions[column_letter].width = adjusted_width
                        
                        print(f"✅ Successfully created 'All Transactions' sheet with {len(formatted_data)} transactions")
                    else:
                        print("No categorized transactions found for All Transactions sheet")
                        
                except Exception as e:
                    print(f"Error creating All Transactions sheet: {e}")
                    import traceback
                    traceback.print_exc()
                
                # CREATE CATEGORIES VISUAL DIRECTLY (no individual sheets) - OPTIMIZED APPROACH
                visual_temp_files = self._create_categories_visual_only_optimized(wb, self._source_data, ui_filter_start_date, ui_filter_end_date)
                temp_files_to_cleanup.extend(visual_temp_files)
                
                print("🎯 OPTIMIZED: Essential sheets creation completed (All Transactions + Categories Visual only)")
            else:
                print("No source data available for sheets creation")
            
            # Save workbook FIRST (with data but no charts)
            wb.save(filepath)
            
            # THEN apply standard auto-width to all columns and uniform width to visual sheets
            self._apply_standard_and_visual_column_widths(wb)
            
            # NOW insert charts with correct sizing based on actual column widths - OPTIMIZED APPROACH
            # TEMPORARILY DISABLED to avoid conflicts with direct chart creation
            if False and hasattr(self, '_source_data') and self._source_data is not None:
                print(f"📊 OPTIMIZED: Inserting charts directly into Categories Visual...")
                chart_temp_files = self._insert_charts_optimized_direct(wb, self._source_data)
                temp_files_to_cleanup.extend(chart_temp_files)
                print(f"✅ OPTIMIZED: Charts inserted with perfect alignment")
                
                # Calculate any necessary data validations
                if hasattr(self, '_source_data') and self._source_data is not None and 'Date' in self._source_data.columns:
                    import pandas as pd
                    dates = pd.to_datetime(self._source_data['Date'])
                    min_date = dates.min()
                    max_date = dates.max()
                    from pandas import period_range
                    expected_months = period_range(start=min_date, end=max_date, freq='M').tolist()
                    if 'My Cat' in self._source_data.columns:
                        categorized = self._source_data[self._source_data['My Cat'].notna() & (self._source_data['My Cat'].str.strip() != '')]
            
            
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
        """Create formatted overview sheet in Excel"""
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
        """Create formatted summary sheet in Excel"""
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
        """Format monthly pivot table for Excel export"""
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
    

    
    def _create_category_analysis_sheets(self, workbook, source_data):
        """Create category-specific analysis sheets for the first category found"""
        temp_files_to_cleanup = []
        try:
            if source_data is None or source_data.empty:
                return temp_files_to_cleanup
            
            # Check if we have the required columns
            if 'My Cat' not in source_data.columns:
                return temp_files_to_cleanup            # Get all categorized transactions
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
    
    def _create_categories_visual_only_optimized(self, workbook, source_data, ui_filter_start_date=None, ui_filter_end_date=None):
        """OPTIMIZED: Create ONLY the 'Categories Visual' sheet directly from source data (no individual sheets)"""
        temp_files_to_cleanup = []
        try:
            if source_data is None or source_data.empty:
                print("No source data available for categories visual creation")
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
            
            # Get ALL unique categories
            all_categories = sorted(categorized_data['My Cat'].unique())
            print(f"🎯 OPTIMIZED: Creating Categories Visual directly for {len(all_categories)} categories: {all_categories}")
            
            # Calculate the complete date range from UI FILTER DATES
            complete_date_range = None
            if ui_filter_start_date is not None and ui_filter_end_date is not None:
                min_date = ui_filter_start_date
                max_date = ui_filter_end_date
                
                # Generate ALL months in the filtered date range
                from pandas import period_range
                complete_date_range = period_range(start=min_date, end=max_date, freq='M').tolist()
            elif not source_data.empty and 'Date' in source_data.columns:
                # Fallback to source data if UI filter dates not provided
                source_data_copy = source_data.copy()
                # Handle both date formats (dd/mm/yyyy and mm/dd/yyyy)
                try:
                    source_data_copy['date'] = pd.to_datetime(source_data_copy['Date'], format='%d/%m/%Y')
                except ValueError:
                    try:
                        source_data_copy['date'] = pd.to_datetime(source_data_copy['Date'], format='%m/%d/%Y')
                    except ValueError:
                        source_data_copy['date'] = pd.to_datetime(source_data_copy['Date'], dayfirst=True)
                min_date = source_data_copy['date'].min()
                max_date = source_data_copy['date'].max()
                
                # Generate ALL months in the filtered date range
                from pandas import period_range
                complete_date_range = period_range(start=min_date, end=max_date, freq='M').tolist()
            else:
                # Fallback to categorized data if source data is not available
                if not categorized_data.empty:
                    categorized_data_copy = categorized_data.copy()
                    # Handle both date formats (dd/mm/yyyy and mm/dd/yyyy)
                    try:
                        categorized_data_copy['date'] = pd.to_datetime(categorized_data_copy['Date'], format='%d/%m/%Y')
                    except ValueError:
                        try:
                            categorized_data_copy['date'] = pd.to_datetime(categorized_data_copy['Date'], format='%m/%d/%Y')
                        except ValueError:
                            categorized_data_copy['date'] = pd.to_datetime(categorized_data_copy['Date'], dayfirst=True)
                    min_date = categorized_data_copy['date'].min()
                    max_date = categorized_data_copy['date'].max()
                    
                    from pandas import period_range
                    complete_date_range = period_range(start=min_date, end=max_date, freq='M').tolist()
            
            # Create the Categories Visual sheet directly using the same logic as the copy/paste method
            # but building it from source data instead of copying from individual sheets
            self._create_categories_visual_direct_from_source(workbook, categorized_data, all_categories, complete_date_range)
            
            print("🎯 OPTIMIZED: Categories Visual sheet created directly from source data")
            
        except Exception as e:
            print(f"Error creating optimized categories visual: {e}")
            import traceback
            traceback.print_exc()
        
        return temp_files_to_cleanup

    def _create_category_analysis_sheets_data_only(self, workbook, source_data, ui_filter_start_date=None, ui_filter_end_date=None):
        """Create category-specific analysis sheets with data only (no charts) for ALL categories"""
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
            
            # Get ALL unique categories (not just the first one)
            all_categories = sorted(categorized_data['My Cat'].unique())
            print(f"📊 Creating data sheets for {len(all_categories)} categories: {all_categories}")
            
            # Calculate the complete date range from UI FILTER DATES
            # This ensures we show all months in the user's filtered date range, not just months with categorized data
            complete_date_range = None
            if ui_filter_start_date is not None and ui_filter_end_date is not None:
                min_date = ui_filter_start_date
                max_date = ui_filter_end_date
                
                # Generate ALL months in the filtered date range
                from pandas import period_range
                complete_date_range = period_range(start=min_date, end=max_date, freq='M').tolist()
            elif not source_data.empty and 'Date' in source_data.columns:
                # Fallback to source data if UI filter dates not provided
                source_data_copy = source_data.copy()
                source_data_copy['date'] = pd.to_datetime(source_data_copy['Date'])
                min_date = source_data_copy['date'].min()
                max_date = source_data_copy['date'].max()
                
                # Generate ALL months in the filtered date range
                from pandas import period_range
                complete_date_range = period_range(start=min_date, end=max_date, freq='M').tolist()
            else:
                # Fallback to categorized data if source data is not available
                if not categorized_data.empty:
                    categorized_data_copy = categorized_data.copy()
                    categorized_data_copy['date'] = pd.to_datetime(categorized_data_copy['Date'])
                    min_date = categorized_data_copy['date'].min()
                    max_date = categorized_data_copy['date'].max()
                    
                    from pandas import period_range
                    complete_date_range = period_range(start=min_date, end=max_date, freq='M').tolist()
            
            # Create individual data and visual sheets for each category
            for category_name in all_categories:
                print(f"Creating data sheets for category: '{category_name}'")
                
                # Filter data for this category
                category_data = categorized_data[categorized_data['My Cat'] == category_name].copy()
                
                if category_data.empty:
                    print(f"No transactions found for category '{category_name}'")
                    continue
                
                # Create the raw data sheet
                self._create_category_data_sheet(workbook, category_data, category_name)
                
                # Create the individual visual sheet structure with data (but no chart yet)
                # Pass the complete date range so all individual sheets have the same month columns
                self._create_category_visual_sheet_data_only(workbook, category_data, category_name, complete_date_range)
            
        except Exception as e:
            print(f"Error creating category analysis sheets (data only): {e}")
        
        return temp_files_to_cleanup
    
    def _insert_charts_optimized_direct(self, workbook, source_data):
        """OPTIMIZED: Insert charts directly into the consolidated Categories Visual sheet"""
        temp_files_to_cleanup = []
        try:
            if source_data is None or source_data.empty:
                print("No source data available for optimized chart insertion")
                return temp_files_to_cleanup
            
            # Check if we have the required columns
            if 'My Cat' not in source_data.columns:
                print("'My Cat' column not found in source data")
                return temp_files_to_cleanup
            
            # Check if Categories Visual sheet exists
            if 'Categories Visual' not in workbook.sheetnames:
                print("❌ Categories Visual sheet not found for chart insertion")
                return temp_files_to_cleanup
            
            categories_visual_sheet = workbook['Categories Visual']
            
            # Get all categorized transactions
            categorized_data = source_data[
                source_data['My Cat'].notna() & 
                (source_data['My Cat'].str.strip() != '')
            ].copy()
            
            if categorized_data.empty:
                print("No categorized transactions found for chart insertion")
                return temp_files_to_cleanup
            
            # Get all unique categories
            all_categories = sorted(categorized_data['My Cat'].unique())
            print(f"🎨 OPTIMIZED: Inserting charts directly into Categories Visual for {len(all_categories)} categories: {all_categories}")
            
            # Find month columns in the Categories Visual sheet (headers are in row 3 with new layout)
            month_columns = []
            print(f"🔍 Scanning for month columns from column 2 to {categories_visual_sheet.max_column}")
            for col_idx in range(2, categories_visual_sheet.max_column + 1):  # Start from column B (index 2)
                col_letter = self._get_column_letter(col_idx)  # Use proper method instead of chr()
                print(f"   Column {col_idx} -> '{col_letter}'")
                
                try:
                    header_value = categories_visual_sheet[f'{col_letter}3'].value  # Headers are in row 3 with new layout
                    print(f"   Header value: '{header_value}'")
                    
                    # Check for MM/YYYY format and exclude "Avg/Month"
                    if header_value and '/' in str(header_value) and str(header_value) != "Avg/Month" and len(str(header_value)) <= 7:
                        month_columns.append((col_idx, col_letter, header_value))
                        print(f"   ✅ Added month column: {col_idx}, {col_letter}, {header_value}")
                    else:
                        print(f"   ⏭️ Skipping non-date header: '{header_value}'")
                        
                except Exception as e:
                    print(f"   ❌ Error accessing cell {col_letter}3: {e}")
                    break
            
            print(f"📊 Found {len(month_columns)} month columns in Categories Visual sheet")
            
            if not month_columns:
                print("⚠️ No month columns found in Categories Visual sheet")
                return temp_files_to_cleanup
            
            # Get uniform width for month columns (should be set by column width optimization)
            uniform_width = 10.0  # Default fallback
            if month_columns:
                first_month_col = month_columns[0][1]  # Column letter
                if categories_visual_sheet.column_dimensions[first_month_col].width:
                    uniform_width = float(categories_visual_sheet.column_dimensions[first_month_col].width)
                    print(f"📏 Using uniform width: {uniform_width}")
            
            # Process each category and insert charts directly
            current_row = 5  # Start at row 5 where categories begin
            
            for category_idx, category_name in enumerate(all_categories):
                print(f"🎨 [{category_idx + 1}/{len(all_categories)}] Processing chart insertion for category: '{category_name}'")
                
                # Find the data row for this category in the Categories Visual sheet
                category_data_row = None
                for row_idx in range(3, categories_visual_sheet.max_row + 1):  # Start from row 3
                    cell_value = categories_visual_sheet[f'A{row_idx}'].value
                    if cell_value and str(cell_value).strip() == category_name:
                        category_data_row = row_idx
                        break
                
                if not category_data_row:
                    print(f"   ⚠️ Could not find data row for category '{category_name}' in Categories Visual sheet")
                    current_row += 4  # Move to next category position
                    continue
                
                print(f"   📊 Found '{category_name}' data at row {category_data_row}")
                
                # Extract monthly data from the Categories Visual sheet (optimized approach)
                monthly_data = {}
                
                # For Categories Visual sheet, use the month columns we already detected
                for col_idx, col_letter, month_header in month_columns:
                    try:
                        value_cell = categories_visual_sheet[f'{col_letter}{category_data_row}']
                        amount = value_cell.value
                        
                        if amount is not None:
                            try:
                                amount = float(amount) if not isinstance(amount, (int, float)) else amount
                                monthly_data[str(month_header)] = amount
                            except (ValueError, TypeError):
                                print(f"   ⚠️ Could not convert amount '{amount}' to float")
                                continue
                        else:
                            monthly_data[str(month_header)] = 0.0
                            
                    except Exception as e:
                        print(f"   ⚠️ Error reading cell {col_letter}{category_data_row}: {e}")
                        monthly_data[str(month_header)] = 0.0
                
                if not monthly_data:
                    print(f"   ⚠️ No monthly data found for '{category_name}' in Categories Visual sheet")
                    current_row += 4
                    continue
                
                print(f"   📊 Monthly data: {len(monthly_data)} months, values: {list(monthly_data.values())}")
                
                # DETERMINE CHART NEEDS USING SAME LOGIC AS DATA CREATION
                has_positive = any(amount > 0 for amount in monthly_data.values() if amount is not None)
                has_negative = any(amount < 0 for amount in monthly_data.values() if amount is not None)
                
                # CALCULATE CHART POSITIONS USING SAME LOGIC AS DATA CREATION
                if has_positive and has_negative:
                    # TWO CHARTS: 6 rows (upper_chart, empty, data, empty, lower_chart, separator)
                    upper_chart_row = current_row
                    lower_chart_row = current_row + 4
                    rows_used = 6
                    print(f"   📊 {category_name}: 2 charts - Upper:{upper_chart_row}, Data:{category_data_row}, Lower:{lower_chart_row}")
                    
                elif has_positive:
                    # ONE POSITIVE CHART: 4 rows (chart, empty, data, separator)
                    upper_chart_row = current_row
                    lower_chart_row = None
                    rows_used = 4
                    print(f"   📊 {category_name}: 1 chart (positive) - Chart:{upper_chart_row}, Data:{category_data_row}")
                    
                elif has_negative:
                    # ONE NEGATIVE CHART: 4 rows (data, empty, chart, separator)
                    upper_chart_row = None
                    lower_chart_row = current_row + 2
                    rows_used = 4
                    print(f"   📊 {category_name}: 1 chart (negative) - Data:{category_data_row}, Chart:{lower_chart_row}")
                    
                else:
                    # NO CHARTS: 2 rows (data, separator)
                    upper_chart_row = None
                    lower_chart_row = None
                    rows_used = 2
                    print(f"   📊 {category_name}: no charts - Data:{category_data_row}")

                # Now call the chart creation method with the calculated positions
                if upper_chart_row is not None or lower_chart_row is not None:
                    try:
                        # Extract just the column indices for chart positioning (the method expects a list of ints)
                        month_column_indices = [col_idx for col_idx, col_letter, month_header in month_columns]
                        
                        # Prepare chart row parameters - use -1 for None to avoid type issues
                        positive_row = upper_chart_row if upper_chart_row is not None else -1
                        negative_row = lower_chart_row if lower_chart_row is not None else -1
                        
                        chart_temp_files = self._create_and_insert_chart_with_actual_widths(
                            categories_visual_sheet,
                            monthly_data,  # Monthly data extracted from the actual sheet
                            category_name, 
                            month_column_indices,  # Pass just the column indices, not the full tuples
                            uniform_width,
                            fixed_positive_row=positive_row,  # Position for positive chart (or -1 if None)
                            fixed_negative_row=negative_row,  # Position for negative chart (or -1 if None)
                            invertDisplay=True,  # Enable inverted display
                            disable_unified_logic=True  # Disable unified logic since we're creating directly on Categories Visual
                        )
                        
                        if chart_temp_files:
                            if isinstance(chart_temp_files, list):
                                temp_files_to_cleanup.extend(chart_temp_files)
                            else:
                                temp_files_to_cleanup.append(chart_temp_files)
                            print(f"   ✅ Charts inserted for '{category_name}' - rows used: {rows_used}")
                        else:
                            print(f"   ❌ Failed to create charts for '{category_name}'")
                        
                    except Exception as e:
                        print(f"   ❌ Error processing '{category_name}': {e}")
                else:
                    print(f"   📊 {category_name}: No charts needed")
                
                # Move to next category position using same spacing as data creation
                current_row += rows_used
            
            print(f"✅ OPTIMIZED: Chart insertion completed for {len(all_categories)} categories")
            
        except Exception as e:
            print(f"Error in optimized chart insertion: {e}")
            import traceback
            traceback.print_exc()
        
        return temp_files_to_cleanup

    def _insert_charts_with_accurate_sizing(self, workbook, source_data):
        """Insert charts into Visual sheets with accurate sizing based on actual column widths for ALL categories"""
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
            print(f"🎨 Inserting charts for {len(all_categories)} categories: {all_categories}")
            
            # Insert charts into individual Visual sheets for each category
            for i, category_name in enumerate(all_categories):
                print(f"🎨 [{i+1}/{len(all_categories)}] Processing chart insertion for category: '{category_name}'")
                
                # Filter data for this category
                category_data = categorized_data[categorized_data['My Cat'] == category_name].copy()
                
                if category_data.empty:
                    print(f"   ❌ No transactions found for category '{category_name}' - skipping")
                    continue
                
                print(f"   📊 Found {len(category_data)} transactions for '{category_name}'")
                
                try:
                    # Insert chart into the existing individual Visual sheet AND simultaneously into Categories Visual
                    chart_temp_files = self._insert_chart_into_visual_sheet(workbook, category_data, category_name)
                    if chart_temp_files:
                        temp_files_to_cleanup.extend(chart_temp_files) if isinstance(chart_temp_files, list) else temp_files_to_cleanup.append(chart_temp_files)
                        print(f"   ✅ Successfully created charts for '{category_name}' - {len(chart_temp_files) if isinstance(chart_temp_files, list) else 1} temp files")
                    else:
                        print(f"   ❌ No charts created for '{category_name}' - function returned None/empty")
                except Exception as e:
                    print(f"   ❌ ERROR creating charts for '{category_name}': {e}")
                    import traceback
                    traceback.print_exc()
            
            print("Creating consolidated Categories Visual...")
            try:
                # Remove the old consolidated sheet if it exists
                if "Categories Visual" in workbook.sheetnames:
                    workbook.remove(workbook["Categories Visual"])
                    print("Removed existing Categories Visual sheet")
                
                # Create new consolidated sheet by copying from individual sheets
                self._create_consolidated_categories_visual_sheet_copy_paste(workbook, all_categories)
                print("Consolidated sheet created successfully")
                
            except Exception as copy_error:
                print(f"   ❌ Error creating copy-paste consolidated sheet: {copy_error}")
                import traceback
                traceback.print_exc()
            
        except Exception as e:
            print(f"Error inserting charts with accurate sizing: {e}")
        
        return temp_files_to_cleanup
    
    def _determine_charts_needed_for_category(self, visual_sheet, category_data_row, invertDisplay=True):
        """Determine how many charts a category needs based on its data"""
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
        """Insert charts for all categories into the consolidated Categories Visual sheet - DYNAMIC SPACING"""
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
                        invertDisplay=True,  # Enable inverted display for testing
                        disable_unified_logic=True  # Disable unified logic since we're creating directly on Categories Visual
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
    
    def _create_category_visual_sheet_data_only(self, workbook, category_data, category_name, complete_date_range=None):
        """Create a Visual sheet with data structure only (no chart)"""
        try:
            from openpyxl.styles import Font, PatternFill, Alignment
            import pandas as pd
            
            # Sanitize sheet name
            safe_sheet_name = self._sanitize_sheet_name(f"{category_name} Visual")
            sheet = workbook.create_sheet(safe_sheet_name)
            
            # Get the data sheet name (should be the category name without " Visual")
            data_sheet_name = self._sanitize_sheet_name(category_name)
            
            # Check if data sheet exists in workbook
            if data_sheet_name not in workbook.sheetnames:
                print(f"Data sheet '{data_sheet_name}' not found for Visual sheet creation")
                return
            
            data_sheet = workbook[data_sheet_name]
            
            # Set category name in C7 (same row as data)
            sheet['C7'] = category_name
            sheet['C7'].font = Font(size=12, bold=True)
            sheet['C7'].alignment = Alignment(horizontal='center', vertical='center')
            
            # Create monthly summary data structure (with complete date range if provided)
            self._populate_visual_sheet_data(sheet, data_sheet, category_data, category_name, complete_date_range)
            
            print(f"✅ Created Visual sheet data structure for category '{category_name}'")
            
        except Exception as e:
            print(f"Error creating Visual sheet data structure: {e}")
    
    def _create_categories_visual_direct_from_source(self, workbook, categorized_data, all_categories, complete_date_range):
        """Create Categories Visual sheet directly from source data without individual sheets"""
        try:
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
            import pandas as pd
            
            print(f"🎯 Creating Categories Visual sheet directly from source data for {len(all_categories)} categories")
            
            # Create the Categories Visual sheet
            sheet = workbook.create_sheet("Categories Visual")
            
            # Build the header structure like the individual visual sheets
            # Header (row 1)
            sheet['A1'] = 'Categories Visual Overview'
            sheet['A1'].font = Font(size=14, bold=True, color='FFFFFF')
            sheet['A1'].fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
            
            # Create month headers based on complete_date_range
            month_headers = []
            if complete_date_range:
                for period in complete_date_range:
                    month_str = period.strftime('%m/%Y')
                    month_headers.append(month_str)
            else:
                # Fallback: extract months from data
                categorized_data_copy = categorized_data.copy()
                categorized_data_copy['date'] = pd.to_datetime(categorized_data_copy['Date'])
                months = pd.to_datetime(categorized_data_copy['date']).dt.to_period('M').unique()
                month_headers = [m.strftime('%m/%Y') for m in sorted(months)]
            
            # Set up column headers (row 3 with new layout)
            sheet['A3'] = 'Category'
            sheet['A3'].font = Font(bold=True, color='FFFFFF')
            sheet['A3'].fill = PatternFill(start_color='4F81BD', end_color='4F81BD', fill_type='solid')
            sheet['A3'].alignment = Alignment(horizontal='center')
            
            # Add average column in B
            sheet['B3'] = 'Avg/Month'
            sheet['B3'].font = Font(bold=True, color='FFFFFF')
            sheet['B3'].fill = PatternFill(start_color='4F81BD', end_color='4F81BD', fill_type='solid')
            sheet['B3'].alignment = Alignment(horizontal='center')
            
            # Month column headers start from column C
            for col_idx, month_header in enumerate(month_headers, start=3):  # Start from column C
                col_letter = get_column_letter(col_idx)
                sheet[f'{col_letter}3'] = month_header
                sheet[f'{col_letter}3'].font = Font(bold=True, color='FFFFFF')
                sheet[f'{col_letter}3'].fill = PatternFill(start_color='4F81BD', end_color='4F81BD', fill_type='solid')
                sheet[f'{col_letter}3'].alignment = Alignment(horizontal='center')
            
            # Set column widths - Auto-width for A and B, UNIFORM for month columns
            # Auto-width for column A (Category names) will be calculated later
            # Auto-width for column B (Average) will be calculated later  
            month_column_width = 10  # Fixed uniform width for all month columns
            for col_idx in range(3, len(month_headers) + 3):  # Start from column C
                col_letter = get_column_letter(col_idx)
                sheet.column_dimensions[col_letter].width = month_column_width  # Uniform width
            
            # Merge header across all columns (including average column)
            if month_headers:
                end_col_letter = get_column_letter(len(month_headers) + 2)  # +2 for A and B columns
                sheet.merge_cells(f'A1:{end_col_letter}1')
            
            # Now build each category section using SIMPLE SEQUENTIAL LOGIC
            current_row = 5  # Start at row 5 like the copy/paste method
            
            print(f"📐 Using SIMPLE SEQUENTIAL LAYOUT for Categories Visual")
            
            for category_name in all_categories:
                # Filter data for this category
                category_data = categorized_data[categorized_data['My Cat'] == category_name].copy()
                
                if category_data.empty:
                    print(f"⚠️ No data for category '{category_name}' - skipping")
                    continue
                
                # Calculate monthly totals for this category
                category_data_copy = category_data.copy()
                # Handle both date formats (dd/mm/yyyy, mm/dd/yyyy, and ISO format)
                try:
                    category_data_copy['date'] = pd.to_datetime(category_data_copy['Date'], format='%d/%m/%Y')
                except ValueError:
                    try:
                        category_data_copy['date'] = pd.to_datetime(category_data_copy['Date'], format='%m/%d/%Y')
                    except ValueError:
                        try:
                            category_data_copy['date'] = pd.to_datetime(category_data_copy['Date'], format='%Y-%m-%d')
                        except ValueError:
                            category_data_copy['date'] = pd.to_datetime(category_data_copy['Date'])
                category_data_copy['month'] = category_data_copy['date'].dt.to_period('M')
                
                # Group by month and sum amounts
                monthly_totals = category_data_copy.groupby('month')['Amount'].sum()
                
                # DETERMINE CHART NEEDS using proper display transformation logic
                # Apply invertDisplay=True transformation (negative amounts become positive for display)
                display_positive_values = []
                display_negative_values = []
                
                for amount in monthly_totals.values:
                    if not pd.isna(amount):
                        display_value = -amount  # invertDisplay=True: negative becomes positive
                        if display_value > 0:
                            display_positive_values.append(display_value)
                        elif display_value < 0:
                            display_negative_values.append(display_value)
                
                has_positive = len(display_positive_values) > 0
                has_negative = len(display_negative_values) > 0
                
                # SIMPLE SEQUENTIAL ROW ALLOCATION
                if has_positive and has_negative:
                    # TWO CHARTS: 6 rows (upper_chart, empty, data, empty, lower_chart, separator)
                    data_row = current_row + 2
                    upper_chart_row = current_row
                    lower_chart_row = current_row + 4
                    rows_used = 6
                    print(f"   📊 {category_name}: 2 charts - Upper:{upper_chart_row}, Data:{data_row}, Lower:{lower_chart_row}")
                    
                elif has_positive:
                    # ONE POSITIVE CHART: 4 rows (chart, empty, data, separator)
                    data_row = current_row + 2
                    upper_chart_row = current_row
                    lower_chart_row = None
                    rows_used = 4
                    print(f"   📊 {category_name}: 1 chart (positive) - Chart:{upper_chart_row}, Data:{data_row}")
                    
                elif has_negative:
                    # ONE NEGATIVE CHART: 4 rows (data, empty, chart, separator)
                    data_row = current_row
                    upper_chart_row = None
                    lower_chart_row = current_row + 2
                    rows_used = 4
                    print(f"   📊 {category_name}: 1 chart (negative) - Data:{data_row}, Chart:{lower_chart_row}")
                    
                else:
                    # NO CHARTS: 2 rows (data, separator)
                    data_row = current_row
                    upper_chart_row = None
                    lower_chart_row = None
                    rows_used = 2
                    print(f"   📊 {category_name}: no charts - Data:{data_row}")
                
                # CREATE DATA ROW at calculated position
                sheet[f'A{data_row}'] = category_name
                sheet[f'A{data_row}'].font = Font(bold=True)
                
                # Calculate average monthly amount
                total_amount = monthly_totals.sum() if not monthly_totals.empty else 0
                num_months = len(month_headers) if month_headers else 1
                average_monthly = total_amount / num_months
                
                # Add average in column B
                sheet[f'B{data_row}'] = average_monthly
                sheet[f'B{data_row}'].number_format = '[$£-809]#,##0.00'
                sheet[f'B{data_row}'].alignment = Alignment(horizontal='center')
                
                # Fill in monthly data starting from column C
                for col_idx, month_header in enumerate(month_headers, start=3):  # Start from column C
                    col_letter = get_column_letter(col_idx)
                    
                    # Convert month_header back to period for lookup
                    try:
                        month_period = pd.Period(month_header, freq='M')
                        if month_period in monthly_totals:
                            value = monthly_totals[month_period]
                            sheet[f'{col_letter}{data_row}'] = value
                        else:
                            sheet[f'{col_letter}{data_row}'] = 0
                    except:
                        sheet[f'{col_letter}{data_row}'] = 0
                    
                    # Add center alignment for monthly values
                    sheet[f'{col_letter}{data_row}'].alignment = Alignment(horizontal='center')
                    
                    # Add currency formatting for monthly values
                    sheet[f'{col_letter}{data_row}'].number_format = '[$£-809]#,##0.00'
                    
                    # Add borders
                    thin_border = Border(
                        left=Side(style='thin'), right=Side(style='thin'),
                        top=Side(style='thin'), bottom=Side(style='thin')
                    )
                    sheet[f'{col_letter}{data_row}'].border = thin_border
                
                # Add border to average column too
                thin_border = Border(
                    left=Side(style='thin'), right=Side(style='thin'),
                    top=Side(style='thin'), bottom=Side(style='thin')
                )
                sheet[f'B{data_row}'].border = thin_border
                
                # CREATE CHARTS using the sequential row allocation
                # Build monthly data dictionary for chart creation (using month/year format)
                monthly_data = {}
                for month_period, amount in monthly_totals.items():
                    month_str = month_period.strftime('%m/%Y')  # Format as "01/2024" to match chart expectations
                    monthly_data[month_str] = amount
                
                print(f"   📊 {category_name}: Creating charts with {len(monthly_data)} months of data")
                
                # Create positive chart if needed
                if upper_chart_row is not None:
                    print(f"   🎨 Creating positive chart for '{category_name}' at row {upper_chart_row}")
                    # Add label for positive chart
                    sheet[f'A{upper_chart_row}'] = f"{category_name} - OUT"
                    sheet[f'A{upper_chart_row}'].font = Font(italic=True, color='666666')
                    
                    # Create chart with direct call to chart creation method
                    month_cols = [get_column_letter(i) for i in range(3, len(month_headers) + 3)]
                    self._create_and_insert_chart_with_actual_widths(
                        sheet, monthly_data, category_name, month_cols, month_column_width, 
                        fixed_positive_row=upper_chart_row, fixed_negative_row=-1,  # -1 means no negative chart
                        invertDisplay=True, disable_unified_logic=True
                    )
                
                # Create negative chart if needed  
                if lower_chart_row is not None:
                    print(f"   🎨 Creating negative chart for '{category_name}' at row {lower_chart_row}")
                    # Add label for negative chart
                    sheet[f'A{lower_chart_row}'] = f"{category_name} - IN"
                    sheet[f'A{lower_chart_row}'].font = Font(italic=True, color='666666')
                    
                    # Create chart with direct call to chart creation method
                    month_cols = [get_column_letter(i) for i in range(3, len(month_headers) + 3)]
                    self._create_and_insert_chart_with_actual_widths(
                        sheet, monthly_data, category_name, month_cols, month_column_width,
                        fixed_positive_row=-1, fixed_negative_row=lower_chart_row,  # -1 means no positive chart
                        invertDisplay=True, disable_unified_logic=True
                    )
                
                # MOVE TO NEXT CATEGORY BLOCK
                current_row += rows_used
            
            # Calculate auto-width for columns A and B after all data is populated
            print("📏 Calculating auto-width for columns A and B...")
            
            # Auto-width for column A (Category names)
            max_a_width = len('Category')  # Header length
            for row_num in range(1, sheet.max_row + 1):
                cell_value = sheet[f'A{row_num}'].value
                if cell_value:
                    max_a_width = max(max_a_width, len(str(cell_value)))
            sheet.column_dimensions['A'].width = min(max_a_width + 2, 30)  # Add padding, limit to 30
            
            # Auto-width for column B (Average/Month)
            max_b_width = len('Avg/Month')  # Header length
            for row_num in range(1, sheet.max_row + 1):
                cell_value = sheet[f'B{row_num}'].value
                if cell_value:
                    if isinstance(cell_value, (int, float)):
                        # Format as currency for width calculation
                        formatted_value = f"£{cell_value:,.2f}"
                        max_b_width = max(max_b_width, len(formatted_value))
                    else:
                        max_b_width = max(max_b_width, len(str(cell_value)))
            sheet.column_dimensions['B'].width = min(max_b_width + 2, 15)  # Add padding, limit to 15
            
            print(f"✅ Auto-width set: Column A = {sheet.column_dimensions['A'].width}, Column B = {sheet.column_dimensions['B'].width}")
            
            print(f"✅ Categories Visual sheet structure created directly with {len(all_categories)} categories")
            
        except Exception as e:
            print(f"Error creating Categories Visual directly from source: {e}")
            import traceback
            traceback.print_exc()

    def _create_consolidated_categories_visual_sheet_copy_paste(self, workbook, all_categories):
        """Create consolidated Categories Visual sheet by intelligently copying only needed rows based on chart presence"""
        try:
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter
            from copy import copy
            import io
            
            print(f"🎯 Creating consolidated 'Categories Visual' sheet by copying only needed rows from {len(all_categories)} individual sheets")
            
            # Create the consolidated sheet
            sheet = workbook.create_sheet("Categories Visual")
            
            # Copy the complete header structure from the first individual Visual sheet
            if all_categories:
                first_category = all_categories[0]
                first_visual_sheet_name = f"{first_category} Visual"
                
                if first_visual_sheet_name in workbook.sheetnames:
                    first_visual_sheet = workbook[first_visual_sheet_name]
                    
                    # Copy header rows (1-6) COMPLETELY from the first individual sheet
                    for row_num in range(1, 7):
                        self._copy_complete_row_with_formatting(first_visual_sheet, sheet, row_num, row_num)
                    
                    # Copy column widths from the first sheet
                    for col_num in range(1, first_visual_sheet.max_column + 1):
                        col_letter = get_column_letter(col_num)
                        if first_visual_sheet.column_dimensions[col_letter].width:
                            sheet.column_dimensions[col_letter].width = first_visual_sheet.column_dimensions[col_letter].width
                        
                    print(f"   ✅ Copied header structure and column widths from '{first_visual_sheet_name}'")
            
            # FIXED: Start from row 5 as requested, track row index consistently
            current_index = 5  # Set the row index for Category Visual to row 5
            
            # Copy each category's needed section based on actual chart presence
            for category_name in all_categories:
                visual_sheet_name = f"{category_name} Visual"
                
                if visual_sheet_name not in workbook.sheetnames:
                    print(f"⚠️ Visual sheet '{visual_sheet_name}' not found - skipping")
                    continue
                
                visual_sheet = workbook[visual_sheet_name]
                
                # FIXED: Determine what charts exist by checking for images in the sheet
                has_upper_chart = False
                has_lower_chart = False
                
                if hasattr(visual_sheet, '_images') and visual_sheet._images:
                    for image in visual_sheet._images:
                        image_row = None
                        if hasattr(image, 'anchor') and hasattr(image.anchor, '_from') and hasattr(image.anchor._from, 'row'):
                            image_row = image.anchor._from.row + 1  # Convert to 1-based
                        
                        if image_row == 5:  # Upper chart position
                            has_upper_chart = True
                        elif image_row == 9:  # Lower chart position  
                            has_lower_chart = True
                
                # FIXED: Apply the 4 cases as requested
                if not has_upper_chart and not has_lower_chart:
                    # Case 1: No graphs - copy only row 7 (data row)
                    source_start, source_end = 7, 7
                    print(f"📋 Case 1 - No charts: copying row 7 from '{visual_sheet_name}' to row {current_index}")
                    
                elif has_upper_chart and has_lower_chart:
                    # Case 2: Both graphs - copy rows 5 to 9
                    source_start, source_end = 5, 9
                    print(f"📋 Case 2 - Both charts: copying rows 5-9 from '{visual_sheet_name}' to row {current_index}")
                    
                elif has_upper_chart and not has_lower_chart:
                    # Case 3: Only upper chart - copy rows 5 to 7
                    source_start, source_end = 5, 7
                    print(f"📋 Case 3 - Upper chart only: copying rows 5-7 from '{visual_sheet_name}' to row {current_index}")
                    
                else:  # has_lower_chart and not has_upper_chart
                    # Case 4: Only lower chart - copy rows 7 to 9
                    source_start, source_end = 7, 9
                    print(f"📋 Case 4 - Lower chart only: copying rows 7-9 from '{visual_sheet_name}' to row {current_index}")
                
                # Copy the determined rows with all formatting and objects
                row_offset = current_index - source_start
                for source_row in range(source_start, source_end + 1):
                    target_row = source_row + row_offset
                    
                    # Copy the complete row with all formatting
                    self._copy_complete_row_with_formatting(visual_sheet, sheet, source_row, target_row)
                    
                    # Copy row height
                    if visual_sheet.row_dimensions[source_row].height:
                        sheet.row_dimensions[target_row].height = visual_sheet.row_dimensions[source_row].height
                
                # Copy merged cells from this section with proper positioning
                self._copy_merged_cells_from_section(visual_sheet, sheet, source_start, source_end, row_offset)
                
                # Copy all images/charts from this section with proper positioning
                self._copy_all_images_from_section(visual_sheet, sheet, source_start, source_end, row_offset)
                
                final_target_row = current_index + (source_end - source_start)
                print(f"   ✅ Copied section for '{category_name}': rows {source_start}-{source_end} → rows {current_index}-{final_target_row}")
                
                # FIXED: Update row index based on section size + 1 for proper spacing
                section_height = source_end - source_start + 1
                current_index += section_height + 1  # Section height + 1 empty row
            
            print(f"✅ Consolidated Categories Visual sheet created with consistent +2 spacing through row {current_index - 2}")
            
            return {
                'function': 'Consolidated Categories Visual Sheet (Smart Copy)',
                'categories_copied': len(all_categories),
                'final_row': current_index - 2
            }
            
        except Exception as e:
            print(f"❌ Error creating consolidated Categories Visual sheet: {e}")
            import traceback
            traceback.print_exc()
            return {
                'function': 'Consolidated Categories Visual Sheet (Smart Copy)',
                'error': str(e)
            }
    
    def _copy_complete_row_with_formatting(self, source_sheet, target_sheet, source_row, target_row):
        """Copy a complete row with all formatting, styles, and properties"""
        try:
            from copy import copy
            from openpyxl.utils import get_column_letter
            
            # Copy all cells in the row with complete formatting
            for col_num in range(1, source_sheet.max_column + 1):
                source_cell = source_sheet.cell(row=source_row, column=col_num)
                target_cell = target_sheet.cell(row=target_row, column=col_num)
                
                # Copy value
                target_cell.value = source_cell.value
                
                # Copy ALL formatting if it exists
                if source_cell.has_style:
                    target_cell.font = copy(source_cell.font)
                    target_cell.fill = copy(source_cell.fill)
                    target_cell.border = copy(source_cell.border)
                    target_cell.alignment = copy(source_cell.alignment)
                    target_cell.number_format = source_cell.number_format
                    target_cell.protection = copy(source_cell.protection)
                
                # NOTE: Merged cells will be handled separately after all rows are copied
            
            # Copy row height and other row properties
            source_row_dim = source_sheet.row_dimensions[source_row]
            target_row_dim = target_sheet.row_dimensions[target_row]
            
            if source_row_dim.height:
                target_row_dim.height = source_row_dim.height
            if hasattr(source_row_dim, 'hidden'):
                target_row_dim.hidden = source_row_dim.hidden
                
        except Exception as e:
            print(f"❌ Error copying row {source_row} → {target_row}: {e}")
    
    def _copy_merged_cells_from_section(self, source_sheet, target_sheet, section_start, section_end, row_offset):
        """Copy all merged cell ranges from a section with proper offset calculation"""
        try:
            from openpyxl.utils import get_column_letter
            
            if not hasattr(source_sheet, 'merged_cells'):
                return
            
            # Track merged ranges that we've already processed to avoid duplicates
            processed_ranges = set()
            
            # Find all merged ranges that intersect with our section
            for merged_range in list(source_sheet.merged_cells.ranges):
                # Check if this merged range intersects with our section
                if (merged_range.max_row >= section_start and 
                    merged_range.min_row <= section_end):
                    
                    # Calculate the new range with row offset
                    new_min_row = merged_range.min_row + row_offset
                    new_max_row = merged_range.max_row + row_offset
                    
                    # Create new range string
                    new_range_str = f"{get_column_letter(merged_range.min_col)}{new_min_row}:" \
                                   f"{get_column_letter(merged_range.max_col)}{new_max_row}"
                    
                    # Avoid duplicate merges
                    if new_range_str not in processed_ranges:
                        try:
                            target_sheet.merge_cells(new_range_str)
                            processed_ranges.add(new_range_str)
                            print(f"📐 Merged cells: {new_range_str}")
                        except Exception as merge_error:
                            print(f"⚠️ Could not merge {new_range_str}: {merge_error}")
                            
        except Exception as e:
            print(f"❌ Error copying merged cells from section: {e}")
    
    def _copy_all_images_from_section(self, source_sheet, target_sheet, section_start, section_end, row_offset):
        """Copy all images from a section with proper scaling and positioning"""
        try:
            if not hasattr(source_sheet, '_images') or not source_sheet._images:
                print(f"   📊 No images found in section rows {section_start}-{section_end}")
                return
            
            from openpyxl.drawing.image import Image
            from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
            from copy import deepcopy
            import io
            
            # Find images positioned within the section
            images_to_copy = []
            for image in source_sheet._images:
                image_row = None
                
                # Handle different anchor types  
                if hasattr(image, 'anchor'):
                    anchor = image.anchor
                    if hasattr(anchor, '_from') and hasattr(anchor._from, 'row'):
                        # TwoCellAnchor format
                        image_row = anchor._from.row + 1  # Convert to 1-based
                    elif hasattr(anchor, 'row'):
                        # Direct row format  
                        image_row = anchor.row + 1  # Convert to 1-based
                
                if image_row and section_start <= image_row <= section_end:
                    images_to_copy.append((image, image_row))
                    print(f"   🖼️ Found image at row {image_row} in section {section_start}-{section_end}")
            
            print(f"   📊 Found {len(images_to_copy)} images to copy from section")
            
            # Copy images with proper positioning and preserve original size
            for i, (image, original_row) in enumerate(images_to_copy):
                try:
                    # Create new image with same data and properties - FIXED: Avoid BytesIO reuse issues
                    if hasattr(image, '_data'):
                        # Use existing image data but create a fresh BytesIO stream
                        img_data = image._data()
                        # Create a fresh BytesIO stream for each image to avoid reuse issues
                        img_stream = io.BytesIO(img_data)
                        img_stream.seek(0)  # Ensure we're at the start
                        new_image = Image(img_stream)
                    else:
                        # Try to copy the image object directly (fallback)
                        new_image = deepcopy(image)
                    
                    # Preserve original size exactly
                    new_image.width = image.width
                    new_image.height = image.height
                    
                    # Calculate new position
                    new_row = original_row + row_offset
                    
                    # FIXED: Preserve original anchor properties completely
                    if hasattr(image.anchor, '_from') and hasattr(image.anchor, 'to'):
                        # Extract original anchor dimensions and positioning
                        original_from_col = image.anchor._from.col
                        original_from_row = image.anchor._from.row
                        original_to_col = image.anchor.to.col  
                        original_to_row = image.anchor.to.row
                        original_col_off = getattr(image.anchor._from, 'colOff', 0)
                        original_row_off = getattr(image.anchor._from, 'rowOff', 0)
                        original_to_col_off = getattr(image.anchor.to, 'colOff', 0)
                        original_to_row_off = getattr(image.anchor.to, 'rowOff', 0)
                        
                        # Calculate new row positions while preserving relative positioning
                        row_delta = (new_row - 1) - original_from_row  # Difference in rows
                        new_from_row = original_from_row + row_delta
                        new_to_row = original_to_row + row_delta
                        
                        # Create new anchor preserving ALL original properties
                        from_marker = AnchorMarker(
                            col=original_from_col, 
                            row=new_from_row,
                            colOff=original_col_off,
                            rowOff=original_row_off
                        )
                        to_marker = AnchorMarker(
                            col=original_to_col,
                            row=new_to_row, 
                            colOff=original_to_col_off,
                            rowOff=original_to_row_off
                        )
                        new_anchor = TwoCellAnchor(_from=from_marker, to=to_marker)
                        new_image.anchor = new_anchor
                        
                        print(f"   🎯 Preserved anchor: {original_from_col}:{new_from_row} → {original_to_col}:{new_to_row} (offsets: {original_col_off},{original_row_off} → {original_to_col_off},{original_to_row_off})")
                    else:
                        # Fallback to basic positioning
                        original_col = 4  # Default to column E
                        if hasattr(image.anchor, '_from') and hasattr(image.anchor._from, 'col'):
                            original_col = image.anchor._from.col
                        elif hasattr(image.anchor, 'col'):
                            original_col = image.anchor.col
                        
                        from_marker = AnchorMarker(col=original_col, row=new_row - 1)  # Convert back to 0-based
                        to_marker = AnchorMarker(col=original_col + 3, row=new_row + 1)  # Span 3 columns, 2 rows
                        new_anchor = TwoCellAnchor(_from=from_marker, to=to_marker)
                        new_image.anchor = new_anchor
                    
                    # Add to target sheet
                    target_sheet.add_image(new_image)
                    print(f"   🖼️ Copied image {i+1} from row {original_row} to row {new_row} with original size {image.width}x{image.height}")
                    
                except Exception as img_error:
                    print(f"   ⚠️ Could not copy image {i+1}: {img_error}")
                    import traceback
                    traceback.print_exc()
                    
        except Exception as e:
            print(f"❌ Error copying images from section: {e}")
            import traceback
            traceback.print_exc()
    
    def _copy_row_between_sheets(self, source_sheet, target_sheet, source_row, target_row):
        """Copy a complete row from source sheet to target sheet"""
        try:
            from copy import copy
            
            # Copy all cells in the row
            for col_num in range(1, source_sheet.max_column + 1):
                source_cell = source_sheet.cell(row=source_row, column=col_num)
                target_cell = target_sheet.cell(row=target_row, column=col_num)
                
                # Copy value
                target_cell.value = source_cell.value
                
                # Copy style if it exists
                if source_cell.has_style:
                    target_cell.font = copy(source_cell.font)
                    target_cell.fill = copy(source_cell.fill)
                    target_cell.border = copy(source_cell.border)
                    target_cell.alignment = copy(source_cell.alignment)
                    target_cell.number_format = source_cell.number_format
            
            # Copy row height
            if source_sheet.row_dimensions[source_row].height is not None:
                target_sheet.row_dimensions[target_row].height = source_sheet.row_dimensions[source_row].height
                
        except Exception as e:
            print(f"❌ Error copying row {source_row} → {target_row}: {e}")
    
    def _relocate_images_to_new_row(self, source_sheet, target_sheet, source_row, target_row):
        """Relocate any images/charts from source row to target row in target sheet"""
        try:
            if not hasattr(source_sheet, '_images') or not source_sheet._images:
                print(f"   📊 No images found in source sheet")
                return
            
            from openpyxl.drawing.image import Image
            from copy import deepcopy
            import io
            
            # Find images positioned at the source row
            images_to_relocate = []
            for image in source_sheet._images:
                image_row_1based = None
                
                # Handle different anchor types  
                if hasattr(image, 'anchor'):
                    anchor = image.anchor
                    if hasattr(anchor, '_from') and hasattr(anchor._from, 'row'):
                        # TwoCellAnchor format
                        image_row_1based = anchor._from.row + 1
                    elif hasattr(anchor, 'row'):
                        # Direct row format  
                        image_row_1based = anchor.row + 1
                
                print(f"   🔍 Image found at row {image_row_1based}, source row {source_row}")
                if image_row_1based == source_row:
                    images_to_relocate.append(image)
                    print(f"   ✅ Image matches source row {source_row}")
            
            print(f"   📊 Found {len(images_to_relocate)} images to relocate from row {source_row}")
            
            # Copy images to target sheet with updated position
            for i, image in enumerate(images_to_relocate):
                try:
                    # Create a new image from the source image data
                    if hasattr(image, 'ref') and hasattr(image, '_data'):
                        # Create new image from existing data
                        img_stream = io.BytesIO(image._data())
                        new_image = Image(img_stream)
                    elif hasattr(image, 'path'):
                        # Create new image from file path
                        new_image = Image(image.path)
                    else:
                        # Try to copy the image object directly
                        new_image = deepcopy(image)
                    
                    # Set the position for the new image (anchor to target row)
                    # Use the same column position as the original
                    if hasattr(image.anchor, '_from'):
                        original_col = image.anchor._from.col
                    elif hasattr(image.anchor, 'col'):
                        original_col = image.anchor.col
                    else:
                        original_col = 4  # Default to column E (4)
                        
                    cell_address = f"{chr(65 + original_col)}{target_row}"  # Convert to Excel cell address
                    new_image.anchor = cell_address
                    
                    # Add to target sheet
                    target_sheet.add_image(new_image)
                    print(f"   🖼️ Relocated image {i+1} from row {source_row} to row {target_row} at {cell_address}")
                    
                except Exception as img_error:
                    print(f"   ⚠️ Could not relocate image {i+1}: {img_error}")
                    import traceback
                    traceback.print_exc()
                    
        except Exception as e:
            print(f"❌ Error relocating images from row {source_row}: {e}")
            import traceback
            traceback.print_exc()

    def _create_consolidated_categories_visual_sheet(self, workbook, source_data, categorized_data, all_categories, ui_filter_start_date=None, ui_filter_end_date=None):
        """Create a consolidated 'Categories Visual' sheet with ALL categories and their charts"""
        
        # Initialize debug collector for consolidated sheet
        debug_info = {
            'function': 'Consolidated Categories Visual Sheet',
            'source_data_count': 0,
            'categorized_data_count': 0,
            'date_range_source': '',
            'min_date': None,
            'max_date': None,
            'total_months': 0,
            'month_list': [],
            'categories_found': []
        }
        
        try:
            from openpyxl.styles import Font, PatternFill, Alignment
            import pandas as pd
            
            debug_info['source_data_count'] = len(source_data) if source_data is not None else 0
            debug_info['categorized_data_count'] = len(categorized_data) if categorized_data is not None else 0
            debug_info['categories_found'] = all_categories
            
            print(f"🎯 Creating consolidated 'Categories Visual' sheet with {len(all_categories)} categories")
            
            # Create the consolidated sheet
            sheet = workbook.create_sheet("Categories Visual")
            
            # Set up the header row (row 3) - same as individual sheets
            current_col = 4  # Column D
            
            # Set up headers starting from D3
            sheet.cell(row=3, column=current_col, value="Total amount")
            sheet.cell(row=3, column=current_col).font = Font(bold=True)
            sheet.cell(row=3, column=current_col).alignment = Alignment(horizontal='center')
            current_col += 1
            
            # Calculate all months across all categories AND the complete date range
            all_monthly_data = {}
            
            # First, determine the complete date range from UI FILTER DATES
            # This ensures we show all months in the user's filtered date range, not just months with data
            if ui_filter_start_date is not None and ui_filter_end_date is not None:
                min_date = ui_filter_start_date
                max_date = ui_filter_end_date
                
                debug_info['date_range_source'] = 'UI FILTER DATES (user selected range)'
                debug_info['min_date'] = min_date
                debug_info['max_date'] = max_date
                
                # Generate ALL months in the UI filter date range (including months with no data)
                from pandas import period_range
                all_months = period_range(start=min_date, end=max_date, freq='M').tolist()
                debug_info['total_months'] = len(all_months)
                debug_info['month_list'] = [p.strftime('%m/%Y') for p in all_months]
                
                # Initialize all_monthly_data with all months (with 0 amounts)
                for month_period in all_months:
                    all_monthly_data[month_period] = {}
                    for category_name in all_categories:
                        all_monthly_data[month_period][category_name] = 0.0
                        
            elif not source_data.empty and 'Date' in source_data.columns:
                # Fallback to source data if UI filter dates not provided
                source_data_copy = source_data.copy()
                source_data_copy['date'] = pd.to_datetime(source_data_copy['Date'])
                min_date = source_data_copy['date'].min()
                max_date = source_data_copy['date'].max()
                
                debug_info['date_range_source'] = 'SOURCE DATA (fallback - includes uncategorized)'
                debug_info['min_date'] = min_date
                debug_info['max_date'] = max_date
                
                # Generate ALL months in the date range (including months with no data)
                from pandas import period_range
                all_months = period_range(start=min_date, end=max_date, freq='M').tolist()
                debug_info['total_months'] = len(all_months)
                debug_info['month_list'] = [p.strftime('%m/%Y') for p in all_months]
                
                # Initialize all_monthly_data with all months (with 0 amounts)
                for month_period in all_months:
                    all_monthly_data[month_period] = {}
                    for category_name in all_categories:
                        all_monthly_data[month_period][category_name] = 0  # Default to 0
                
                # Now populate actual data for months that have transactions
                for category_name in all_categories:
                    category_data = categorized_data[categorized_data['My Cat'] == category_name].copy()
                    if not category_data.empty:
                        # Process monthly data for this category
                        df = category_data.copy()
                        df['date'] = pd.to_datetime(df['Date'])
                        df['month_year'] = df['date'].dt.to_period('M')
                        monthly_totals = df.groupby('month_year')['Amount'].sum().sort_index()
                        
                        # Update the pre-initialized data with actual amounts
                        for month_period, amount in monthly_totals.items():
                            if month_period in all_monthly_data:
                                all_monthly_data[month_period][category_name] = amount
            else:
                # Final fallback to categorized data if both UI filter dates and source data are not available
                if not categorized_data.empty:
                    categorized_data_copy = categorized_data.copy()
                    categorized_data_copy['date'] = pd.to_datetime(categorized_data_copy['Date'])
                    min_date = categorized_data_copy['date'].min()
                    max_date = categorized_data_copy['date'].max()
                    
                    debug_info['date_range_source'] = 'CATEGORIZED DATA ONLY (final fallback)'
                    debug_info['min_date'] = min_date
                    debug_info['max_date'] = max_date
                    
                    from pandas import period_range
                    all_months = period_range(start=min_date, end=max_date, freq='M').tolist()
                    debug_info['total_months'] = len(all_months)
                    debug_info['month_list'] = [p.strftime('%m/%Y') for p in all_months]
                    
                    # Initialize all_monthly_data with all months (with 0 amounts)
                    for month_period in all_months:
                        all_monthly_data[month_period] = {}
                        for category_name in all_categories:
                            all_monthly_data[month_period][category_name] = 0  # Default to 0
                    
                    # Now populate actual data for months that have transactions
                    for category_name in all_categories:
                        category_data = categorized_data[categorized_data['My Cat'] == category_name].copy()
                        if not category_data.empty:
                            # Process monthly data for this category
                            df = category_data.copy()
                            df['date'] = pd.to_datetime(df['Date'])
                            df['month_year'] = df['date'].dt.to_period('M')
                            monthly_totals = df.groupby('month_year')['Amount'].sum().sort_index()
                            
                            # Update the pre-initialized data with actual amounts
                            for month_period, amount in monthly_totals.items():
                                if month_period in all_monthly_data:
                                    all_monthly_data[month_period][category_name] = amount
                else:
                    all_months = []
                    debug_info['date_range_source'] = 'NO DATA AVAILABLE'
            
            # Create month headers
            month_columns = []
            for month_period in all_months:
                month_str = month_period.strftime('%m/%Y')
                sheet.cell(row=3, column=current_col, value=month_str)
                sheet.cell(row=3, column=current_col).font = Font(bold=True)
                sheet.cell(row=3, column=current_col).alignment = Alignment(horizontal='center')
                month_columns.append(current_col)
                current_col += 1
            
            # 🚀 CRITICAL FIX: Use the SAME row calculation logic as _calculate_consolidated_row_mapping
            # to ensure data rows match the chart row mapping expectations
            
            # Calculate consolidated row mapping first to get the correct data row positions
            temp_consolidated_row_mapping = {}
            current_row = 7  # Start at row 7 (first category)
            
            # Pre-calculate where each category's data should go using the SAME logic as _calculate_consolidated_row_mapping
            for category_name in all_categories:
                category_data = categorized_data[categorized_data['My Cat'] == category_name].copy()
                if category_data.empty:
                    continue
                
                # Determine chart requirements (same logic as _calculate_consolidated_row_mapping)
                if 'Date' in category_data.columns and 'Amount' in category_data.columns:
                    df = category_data.copy()
                    df['date'] = pd.to_datetime(df['Date'])
                    df['month_year'] = df['date'].dt.to_period('M')
                    monthly_totals = df.groupby('month_year')['Amount'].sum()
                    
                    # Apply invertDisplay logic for Income categories
                    is_income_category = 'income' in category_name.lower()
                    if is_income_category:
                        display_totals = -monthly_totals  # Invert for income
                    else:
                        display_totals = monthly_totals
                    
                    has_positive_display = (display_totals > 0).any()
                    has_negative_display = (display_totals < 0).any()
                else:
                    # Fallback - assume category needs both charts
                    has_positive_display = True
                    has_negative_display = True
                
                # Apply the SAME logic as individual sheets to determine spacing:
                if has_positive_display and has_negative_display:
                    # BOTH charts: positive at current_row, data at current_row+2, negative at current_row+4
                    temp_consolidated_row_mapping[category_name] = {
                        'positive_row': current_row,      # Upper chart
                        'data_row': current_row + 2,      # Data (MATCHES individual sheet logic)
                        'negative_row': current_row + 4   # Lower chart
                    }
                    next_category_row = current_row + 6  # Skip 2 rows before next category
                    
                elif has_positive_display:
                    # ONLY positive chart: positive at current_row, data at current_row+2
                    temp_consolidated_row_mapping[category_name] = {
                        'positive_row': current_row,      # Upper chart
                        'data_row': current_row + 2,      # Data
                        'negative_row': None
                    }
                    next_category_row = current_row + 4  # Skip 2 rows before next category
                    
                elif has_negative_display:
                    # ONLY negative chart: data at current_row, negative at current_row+2 (to match individual sheet pattern)
                    temp_consolidated_row_mapping[category_name] = {
                        'positive_row': None,
                        'data_row': current_row,          # Data at current position (matches individual sheet row 7)
                        'negative_row': current_row + 2   # Chart below data
                    }
                    next_category_row = current_row + 4  # Skip 2 rows before next category
                    
                else:
                    # No charts needed (shouldn't happen)
                    temp_consolidated_row_mapping[category_name] = {
                        'positive_row': None,
                        'data_row': current_row,          # Just data
                        'negative_row': None
                    }
                    next_category_row = current_row + 2  # Minimal spacing
                
                current_row = next_category_row
            
            # Now populate data for each category using the calculated data rows
            for category_index, category_name in enumerate(all_categories):
                if category_name not in temp_consolidated_row_mapping:
                    print(f"   ⚠️ No row mapping for category '{category_name}', skipping")
                    continue
                
                data_row = temp_consolidated_row_mapping[category_name]['data_row']
                print(f"   📊 Adding category '{category_name}' at data row {data_row}")
                
                # Filter data for this category
                category_data = categorized_data[categorized_data['My Cat'] == category_name].copy()
                
                if category_data.empty:
                    print(f"   ⚠️ No data for category '{category_name}', skipping")
                    continue
                
                # Set category name in column C at the CORRECT data row
                sheet.cell(row=data_row, column=3, value=category_name)
                sheet.cell(row=data_row, column=3).font = Font(size=11, bold=True)
                sheet.cell(row=data_row, column=3).alignment = Alignment(horizontal='left', vertical='center')
                
                # Calculate monthly totals for this category
                df = category_data.copy()
                df['date'] = pd.to_datetime(df['Date'])
                df['month_year'] = df['date'].dt.to_period('M')
                monthly_totals = df.groupby('month_year')['Amount'].sum().sort_index()
                total_amount = df['Amount'].sum()
                
                # Set total amount in column D at the CORRECT data row
                sheet.cell(row=data_row, column=4, value=total_amount)
                sheet.cell(row=data_row, column=4).number_format = '[$£-809]#,##0.00'
                sheet.cell(row=data_row, column=4).alignment = Alignment(horizontal='center')
                
                # Set monthly values at the CORRECT data row
                for col_idx, month_period in zip(month_columns, all_months):
                    amount = monthly_totals.get(month_period, 0)  # Default to 0 if no data for this month
                    sheet.cell(row=data_row, column=col_idx, value=amount)
                    sheet.cell(row=data_row, column=col_idx).number_format = '[$£-809]#,##0.00'
                    sheet.cell(row=data_row, column=col_idx).alignment = Alignment(horizontal='center')
                
                # Chart rows are now RESERVED and will not overlap with data
                positive_row = temp_consolidated_row_mapping[category_name]['positive_row']
                negative_row = temp_consolidated_row_mapping[category_name]['negative_row']
                print(f"   🎨 Charts reserved: positive={positive_row}, data={data_row}, negative={negative_row}")
            
            # Calculate final row for summary
            max_data_row = max(temp_consolidated_row_mapping[cat]['data_row'] for cat in temp_consolidated_row_mapping.keys()) if temp_consolidated_row_mapping else 7
            
            print(f"✅ Created consolidated 'Categories Visual' sheet structure for {len(all_categories)} categories")
            print(f"   📊 Total months: {len(all_months)}")
            print(f"   📏 Data spans columns D to {self._get_column_letter(month_columns[-1]) if month_columns else 'D'}")
            print(f"   📐 Categories span rows 7 to {max_data_row}")  # Updated to use actual max data row
            print(f"   🎯 Data rows are now correctly positioned to match chart row mapping")
            
            return debug_info
            
        except Exception as e:
            print(f"Error creating consolidated Categories Visual sheet: {e}")
            import traceback
            traceback.print_exc()
            debug_info['date_range_source'] = f'ERROR: {str(e)}'
            return debug_info
    
    def _insert_chart_into_visual_sheet(self, workbook, category_data, category_name):
        """Insert chart into existing Visual sheet with accurate sizing based on actual column widths"""
        temp_files_to_cleanup = []
        try:
            print(f"   🔍 Starting chart insertion for '{category_name}'")
            
            # Find the Visual sheet  
            safe_sheet_name = self._sanitize_sheet_name(f"{category_name} Visual")
            print(f"   📄 Looking for sheet: '{safe_sheet_name}'")
            
            if safe_sheet_name not in workbook.sheetnames:
                print(f"   ❌ Visual sheet '{safe_sheet_name}' not found for chart insertion")
                print(f"   📋 Available sheets: {workbook.sheetnames}")
                return temp_files_to_cleanup
            
            sheet = workbook[safe_sheet_name]
            print(f"   ✅ Found Visual sheet: '{safe_sheet_name}'")
            
            # Find the month columns (already populated with data)
            month_columns = self._find_month_columns_in_sheet(sheet)
            # print(f"   📅 Month columns found: {month_columns}")
            
            if not month_columns:
                print(f"   ❌ No month columns found in Visual sheet '{safe_sheet_name}'")
                return temp_files_to_cleanup
            
            # Get the actual column widths that were set by the column width optimization
            actual_column_widths = {}
            uniform_width = None
            
            for col_idx in month_columns:
                column_letter = self._get_column_letter(col_idx) 
                actual_width = sheet.column_dimensions[column_letter].width
                if actual_width:
                    actual_column_widths[col_idx] = actual_width
                    if uniform_width is None:
                        uniform_width = actual_width  # All month columns should have same width
                    # print(f"      📏 Column {column_letter} actual width: {actual_width}")
            
            if not actual_column_widths:
                print("   ⚠️ No actual column widths found - using fallback sizing")
                uniform_width = 12  # Fallback
                for col_idx in month_columns:
                    actual_column_widths[col_idx] = uniform_width
            else:
                print(f"   ✅ Using uniform width: {uniform_width}")
            
            print(f"   🎨 About to create charts for '{category_name}' with {len(category_data)} transactions")
            
            # Create chart with accurate sizing based on actual column widths
            # For individual Visual sheets: positive chart at row 5, negative at row 9, data at row 7
            chart_temp_files = self._create_and_insert_chart_with_actual_widths(
                sheet, category_data, category_name, month_columns, uniform_width, 
                fixed_positive_row=5,  # Fixed positive chart position
                fixed_negative_row=9,  # Fixed negative chart position
                workbook=workbook,     # Pass workbook for consolidated sheet access
                disable_unified_logic=True  # Disable unified logic since Categories Visual is created separately
            )
            
            print(f"   📊 Chart creation result: {chart_temp_files}")
            
            if chart_temp_files:
                if isinstance(chart_temp_files, list):
                    temp_files_to_cleanup.extend(chart_temp_files)
                    print(f"   ✅ Added {len(chart_temp_files)} chart temp files to cleanup list")
                else:
                    temp_files_to_cleanup.append(chart_temp_files)
                    print(f"   ✅ Added 1 chart temp file to cleanup list")
            else:
                print(f"   ❌ No chart files returned for '{category_name}'")
            
        except Exception as e:
            print(f"   ❌ ERROR in _insert_chart_into_visual_sheet for '{category_name}': {e}")
            import traceback
            traceback.print_exc()
        
        print(f"   📋 Returning {len(temp_files_to_cleanup)} temp files for '{category_name}'")
        return temp_files_to_cleanup
    
    def _populate_visual_sheet_data(self, sheet, data_sheet, category_data, category_name, complete_date_range=None):
        """Populate Visual sheet with monthly summary data (no chart) - optionally using complete date range"""
        try:
            import pandas as pd
            from openpyxl.styles import Font, Alignment
            
            # Find Date and Amount columns in the data sheet
            date_col = None
            amount_col = None
            
            # Check the header row (row 3) to find column positions
            print(f"🔍 Scanning headers in data sheet '{data_sheet.title}':")
            for col_idx in range(1, min(data_sheet.max_column + 1, 20)):  # Limit scan to first 20 columns
                header_cell = data_sheet.cell(row=3, column=col_idx)
                header_value = header_cell.value
                print(f"   Column {col_idx}: '{header_value}'")
                
                if header_value == 'Date':
                    date_col = col_idx
                    print(f"   ✅ Found Date column at position {col_idx}")
                elif header_value == 'Amount':
                    amount_col = col_idx
                    print(f"   ✅ Found Amount column at position {col_idx}")
            
            if not date_col or not amount_col:
                print(f"❌ Could not find required columns in data sheet '{data_sheet.title}'")
                return
            
            # Get all data from the source sheet
            data_rows = []
            for row_idx in range(4, data_sheet.max_row + 1):
                date_value = data_sheet.cell(row=row_idx, column=date_col).value
                amount_value = data_sheet.cell(row=row_idx, column=amount_col).value
                
                if date_value and amount_value is not None:
                    try:
                        # Convert amount to float if it's a string
                        if isinstance(amount_value, str):
                            amount_value = float(amount_value.replace('£', '').replace(',', ''))
                        amount_value = float(amount_value)
                        data_rows.append({'date': date_value, 'amount': amount_value})
                    except (ValueError, TypeError):
                        continue
                else:
                    break
            
            if not data_rows:
                print(f"❌ No valid data found in sheet '{data_sheet.title}'")
                return
            
            # Create DataFrame and group by month/year
            df = pd.DataFrame(data_rows)
            df['date'] = pd.to_datetime(df['date'])
            df['month_year'] = df['date'].dt.to_period('M')
            
            # Calculate monthly totals for this category's actual data
            monthly_totals = df.groupby('month_year')['amount'].sum().sort_index()
            total_amount = df['amount'].sum()
            
            # Determine which months to show
            if complete_date_range:
                # Use the complete date range (all months from min to max across all categories)
                all_months = complete_date_range
                print(f"   📅 Using complete date range: {len(all_months)} months")
            else:
                # Fallback to just months with data for this category
                all_months = sorted(monthly_totals.index.tolist())
                print(f"   📅 Using category-specific months: {len(all_months)} months")
            
            # Set up headers starting from D3
            current_col = 4  # Column D
            
            # Total amount header and value
            sheet.cell(row=3, column=current_col, value="Total amount")
            sheet.cell(row=3, column=current_col).font = Font(bold=True)
            sheet.cell(row=3, column=current_col).alignment = Alignment(horizontal='center')
            
            sheet.cell(row=7, column=current_col, value=total_amount)  # Moved from row 5 to row 7
            sheet.cell(row=7, column=current_col).number_format = '[$£-809]#,##0.00'
            sheet.cell(row=7, column=current_col).alignment = Alignment(horizontal='center')
            
            current_col += 1
            
            # Monthly headers and values (for ALL months in range, even if no data)
            for month_period in all_months:
                # Format month as MM/YYYY
                month_str = month_period.strftime('%m/%Y')
                
                # Set header
                sheet.cell(row=3, column=current_col, value=month_str)
                sheet.cell(row=3, column=current_col).font = Font(bold=True)
                sheet.cell(row=3, column=current_col).alignment = Alignment(horizontal='center')
                
                # Set value (0 if no data for this month) - moved to row 7
                amount = monthly_totals.get(month_period, 0)  # Default to 0 if no data
                sheet.cell(row=7, column=current_col, value=amount)  # Moved from row 5 to row 7
                sheet.cell(row=7, column=current_col).number_format = '[$£-809]#,##0.00'
                sheet.cell(row=7, column=current_col).alignment = Alignment(horizontal='center')
                
                current_col += 1
            
            print(f"✅ Populated Visual sheet with {len(all_months)} months of data")
            
        except Exception as e:
            print(f"Error populating Visual sheet data: {e}")
    
    def _find_month_columns_in_sheet(self, sheet):
        """Find month columns in an existing Visual sheet"""
        month_columns = []
        try:
            # Scan from column C (3) onwards for month/year headers in row 3
            # Updated to match new layout where months start from column C
            for col_idx in range(3, min(sheet.max_column + 1, 200)):  # Start from column C
                header_cell = sheet[f'{self._get_column_letter(col_idx)}3']
                
                if header_cell.value:
                    header_text = str(header_cell.value)
                    # Check if this looks like a month/year header (MM/YYYY format)
                    # Skip the "Avg/Month" column
                    if '/' in header_text and len(header_text) <= 7 and header_text != "Avg/Month":  # MM/YYYY format only
                        month_columns.append(col_idx)
                        # print(f"      📅 Found existing month column {self._get_column_letter(col_idx)}: '{header_text}'")
            
            print(f"Found {len(month_columns)} month columns in Visual sheet (starting from column C)")
            return month_columns
            
        except Exception as e:
            print(f"Error finding month columns: {e}")
            return []
    
    def _create_and_insert_chart_with_actual_widths(self, sheet, category_data, category_name, month_columns, uniform_width, fixed_positive_row=5, fixed_negative_row=9, invertDisplay=True, workbook=None, consolidated_row_mapping=None, disable_unified_logic=False):
        """Create and insert charts with accurate sizing based on actual column widths - ENHANCED with unified Categories Visual logic"""
        try:
            from openpyxl.styles import Font
            
            # Create charts first - now with positive/negative separation
            # For individual Visual sheets, data is always at row 7
            # Calculate data row based on sheet type
            if sheet.title.endswith(" Visual") and not sheet.title == "Categories Visual":
                # Individual category visual sheet - data is at row 7
                data_row = 7
            elif sheet.title == "Categories Visual":
                # Consolidated sheet - use the monthly_data provided (already extracted above)
                # Don't extract again, just proceed with the chart creation
                pass
            else:
                print(f"⚠️ Unexpected sheet type: '{sheet.title}'")
                return None
            
            # Get the data from the sheet to separate positive and negative values
            if sheet.title == "Categories Visual":
                # For consolidated sheet, monthly_data is already provided as category_data parameter
                monthly_data = category_data
            else:
                # For individual sheets, extract from the sheet
                monthly_data = self._extract_monthly_data_from_sheet(sheet, data_row)
            
            if not monthly_data:
                print(f"❌ No monthly data found for category '{category_name}' on sheet '{sheet.title}'")
                return None
            
            print(f"📊 Found {len(monthly_data)} months of data for '{category_name}'")
            
            # Separate positive and negative values based on DISPLAY values (after invertDisplay logic)
            display_positive_values = []
            display_negative_values = []
            
            for v in monthly_data.values():
                display_value = -v if invertDisplay else v
                if display_value > 0:
                    display_positive_values.append(display_value)
                elif display_value < 0:
                    display_negative_values.append(display_value)
            
            # print(f"   📈 Positive display values: {len(display_positive_values)} months")
            # print(f"   📉 Negative display values: {len(display_negative_values)} months")
            
            # 🎯 UNIFIED SCALING: Calculate unified scale for consistent visual proportions
            # Calculate the scale range from ALL values (both positive and negative display values)
            unified_scale_min = None
            unified_scale_max = None
            
            if display_positive_values or display_negative_values:
                all_display_values = display_positive_values + display_negative_values
                if all_display_values:
                    unified_scale_min = min(all_display_values)
                    unified_scale_max = max(all_display_values)
                    print(f"   📏 Calculated unified scale: min={unified_scale_min:.2f}, max={unified_scale_max:.2f}")
                    # print(f"   📊 This ensures both positive and negative charts have proportional visual heights")
            
            temp_files = []
            
            # For individual Visual sheets, use fixed row positions for consistency
            # Individual category visual sheet - use fixed rows for consistency
            positive_chart_row = fixed_positive_row  # Row 5 for positive charts
            negative_chart_row = fixed_negative_row  # Row 9 for negative charts
            
            # 🎯 SMART POSITIONING: If only one chart type exists, center it at the primary position
            # NOTE: Only apply smart positioning to individual category sheets, not Categories Visual
            if sheet.title == "Categories Visual":
                # For Categories Visual: Always use the provided row positions (no smart repositioning)
                positive_chart_row = fixed_positive_row
                negative_chart_row = fixed_negative_row
                print(f"   📍 Categories Visual: Using fixed positions - positive: {positive_chart_row}, negative: {negative_chart_row}")
            elif display_positive_values and not display_negative_values:
                # Only positive chart: use primary position (individual sheets only)
                positive_chart_row = fixed_positive_row
            elif display_negative_values and not display_positive_values:
                # Only negative chart: move it to primary position instead of secondary (individual sheets only)
                negative_chart_row = fixed_positive_row
                print(f"   🎯 SMART: Only negative chart for '{category_name}' - positioning at primary row {fixed_positive_row}")
            else:
                # Both charts: use standard spacing
                positive_chart_row = fixed_positive_row
                negative_chart_row = fixed_negative_row
            
            # Create positive chart if there are positive DISPLAY values AND valid position
            if display_positive_values and fixed_positive_row > 0:
                print(f"   🎨 Creating positive chart for '{category_name}' at row {positive_chart_row}")
                # Upper chart (row 5): Always normal gravity (bars grow UP from bottom, zero at bottom)
                # When invertDisplay=True: This will show original negative values (expenses) as positive bars growing up
                # When invertDisplay=False: This will show original positive values (income) as positive bars growing up
                positive_chart_path = self._create_matplotlib_chart_filtered(monthly_data, category_name, filter_type='display_positive', invertDisplay=invertDisplay, negative_gravity=False, unified_scale_min=unified_scale_min, unified_scale_max=unified_scale_max)
                if positive_chart_path and os.path.exists(positive_chart_path):
                    print(f"   📈 Inserted positive chart for '{category_name}' at row {positive_chart_row}")
                    self._insert_chart_image_at_position(sheet, positive_chart_path, month_columns, uniform_width, positive_chart_row)
                    temp_files.append(positive_chart_path)
                else:
                    print(f"   ❌ Failed to create positive chart for '{category_name}'")
            elif display_positive_values and fixed_positive_row <= 0:
                print(f"   ⏭️ Skipping positive chart for '{category_name}' - position disabled (row {fixed_positive_row})")
            # else:
            #     print(f"   ⏭️ Skipping positive chart for '{category_name}' - no positive display values")
            
            # Create negative chart if there are negative DISPLAY values AND valid position
            if display_negative_values and fixed_negative_row > 0:
                print(f"   🎨 Creating negative chart for '{category_name}' at row {negative_chart_row}")
                # Lower chart (row 9): Always inverted gravity (bars grow DOWN from top, zero at top)
                # When invertDisplay=True: This will show original positive values (income) as negative bars growing down
                # When invertDisplay=False: This will show original negative values (expenses) as negative bars growing down
                negative_chart_path = self._create_matplotlib_chart_filtered(monthly_data, category_name, filter_type='display_negative', invertDisplay=invertDisplay, negative_gravity=True, unified_scale_min=unified_scale_min, unified_scale_max=unified_scale_max)
                if negative_chart_path and os.path.exists(negative_chart_path):
                    print(f"   📉 Inserted negative chart for '{category_name}' at row {negative_chart_row}")
                    self._insert_chart_image_at_position(sheet, negative_chart_path, month_columns, uniform_width, negative_chart_row)
                    
                    # Add label for the negative chart (IN = income when invertDisplay=True)
                    sheet[f'A{negative_chart_row}'] = f"{category_name} - IN"
                    sheet[f'A{negative_chart_row}'].font = Font(italic=True, color='666666')
                    
                    temp_files.append(negative_chart_path)
                else:
                    print(f"   ❌ Failed to create negative chart for '{category_name}'")
            elif display_negative_values and fixed_negative_row <= 0:
                print(f"   ⏭️ Skipping negative chart for '{category_name}' - position disabled (row {fixed_negative_row})")
            else:
                print(f"   ⏭️ Skipping negative chart for '{category_name}' - no negative display values")
            
            # 🚀 UNIFIED LOGIC: Simultaneously insert charts into Categories Visual sheet with SAME row logic
            # Skip this logic if we're already working directly on Categories Visual sheet (optimized approach)
            if (not disable_unified_logic and workbook and consolidated_row_mapping and 'Categories Visual' in workbook.sheetnames and 
                sheet.title != "Categories Visual"):
                consolidated_sheet = workbook['Categories Visual']
                consolidated_rows = consolidated_row_mapping.get(category_name)
                
                if consolidated_rows:
                    print(f"   🎯 UNIFIED: Also inserting charts into Categories Visual sheet for '{category_name}'")
                    
                    # Use the SAME logic as individual sheets:
                    # - If positive chart exists: positive at determined row, data at data row, negative at negative row
                    # - If only negative chart: negative at positive row position, data at data row
                    
                    consolidated_positive_row = consolidated_rows.get('positive_row')
                    consolidated_data_row = consolidated_rows.get('data_row') 
                    consolidated_negative_row = consolidated_rows.get('negative_row')
                    
                    # Get month columns for consolidated sheet
                    consolidated_month_columns = self._find_month_columns_in_sheet(consolidated_sheet)
                    
                    if consolidated_month_columns:
                        # Insert positive chart in consolidated sheet if it exists
                        if display_positive_values and len(temp_files) >= 1:
                            # Find which temp file is the positive chart (first one created)
                            positive_chart_file = temp_files[0] if display_positive_values else None
                            if positive_chart_file and consolidated_positive_row:
                                print(f"   📈 UNIFIED: Positive chart to Categories Visual row {consolidated_positive_row}")
                                self._insert_chart_image_at_position(consolidated_sheet, positive_chart_file, consolidated_month_columns, uniform_width, consolidated_positive_row)
                        
                        # Insert negative chart in consolidated sheet if it exists  
                        if display_negative_values and len(temp_files) >= 1:
                            # Find which temp file is the negative chart (last one if both exist, only one if just negative)
                            negative_chart_file = temp_files[-1] if display_negative_values else None
                            if negative_chart_file and consolidated_negative_row:
                                print(f"   📉 UNIFIED: Negative chart to Categories Visual row {consolidated_negative_row}")
                                self._insert_chart_image_at_position(consolidated_sheet, negative_chart_file, consolidated_month_columns, uniform_width, consolidated_negative_row)
            elif sheet.title == "Categories Visual":
                print(f"   🎯 OPTIMIZED: Working directly on Categories Visual sheet - skipping unified logic to avoid duplicates")
            
            return temp_files if temp_files else None
            
        except Exception as e:
            print(f"Error creating charts with actual widths: {e}")
            return None
    
    def _calculate_consolidated_row_mapping(self, workbook, all_categories, categorized_data):
        """Pre-calculate row positions for Categories Visual sheet using individual sheet logic"""
        try:
            print(f"🧮 Calculating consolidated row mapping for {len(all_categories)} categories")
            
            consolidated_row_mapping = {}
            current_row = 7  # Start at row 7 (first category)
            
            for category_name in all_categories:
                try:
                    # Get category data to determine chart requirements
                    category_data = categorized_data[categorized_data['My Cat'] == category_name]
                    if category_data.empty:
                        continue
                    
                    # For this calculation, we need to determine if category has positive/negative values
                    # This must use the SAME logic as the actual chart creation to ensure consistency
                    
                    # Use the same logic as _create_and_insert_chart_with_actual_widths
                    if 'Date' in category_data.columns and 'Amount' in category_data.columns:
                        # Process the data exactly like the chart creation does
                        df = category_data.copy()
                        df['date'] = pd.to_datetime(df['Date'])
                        df['month_year'] = df['date'].dt.to_period('M')
                        monthly_totals = df.groupby('month_year')['Amount'].sum().sort_index()
                        
                        # Create monthly_data dict like the chart creation logic
                        monthly_data = {}
                        for month_period, amount in monthly_totals.items():
                            month_str = month_period.strftime('%m/%Y')
                            monthly_data[month_str] = amount
                        
                        # Apply the SAME invertDisplay logic as chart creation
                        is_income_category = 'income' in category_name.lower()
                        invertDisplay = True  # This should match the chart creation setting
                        
                        # Separate positive and negative values based on DISPLAY values (same as chart logic)
                        display_positive_values = []
                        display_negative_values = []
                        
                        for v in monthly_data.values():
                            display_value = -v if invertDisplay else v
                            if display_value > 0:
                                display_positive_values.append(display_value)
                            elif display_value < 0:
                                display_negative_values.append(display_value)
                        
                        has_positive_display = len(display_positive_values) > 0
                        has_negative_display = len(display_negative_values) > 0
                    else:
                        # Fallback - assume category needs both charts
                        has_positive_display = True
                        has_negative_display = True
                    
                    # FIXED: Consistent spacing logic for Categories Visual sheet
                    # All categories use the same section height (6 rows) + 1 row spacing = 7 total
                    if has_positive_display and has_negative_display:
                        # BOTH charts: positive at current_row, data at current_row+2, negative at current_row+4
                        consolidated_row_mapping[category_name] = {
                            'positive_row': current_row,      # Upper chart
                            'data_row': current_row + 2,      # Data (same as individual sheet row 7)
                            'negative_row': current_row + 4   # Lower chart
                        }
                        
                    elif has_positive_display:
                        # ONLY positive chart: positive at current_row, data at current_row+2
                        consolidated_row_mapping[category_name] = {
                            'positive_row': current_row,      # Upper chart
                            'data_row': current_row + 2,      # Data
                            'negative_row': None
                        }
                        
                    elif has_negative_display:
                        # ONLY negative chart: negative at current_row (takes upper position), data at current_row+2
                        consolidated_row_mapping[category_name] = {
                            'positive_row': None,
                            'data_row': current_row + 2,      # Data
                            'negative_row': current_row       # Chart at upper position
                        }
                        
                    else:
                        # No charts needed (shouldn't happen)
                        consolidated_row_mapping[category_name] = {
                            'positive_row': None,
                            'data_row': current_row,          # Just data
                            'negative_row': None
                        }
                    
                    print(f"   📊 {category_name}: data_row={consolidated_row_mapping[category_name]['data_row']}, "
                          f"positive_row={consolidated_row_mapping[category_name]['positive_row']}, "
                          f"negative_row={consolidated_row_mapping[category_name]['negative_row']}")
                    
                    # FIXED: Consistent 7-row spacing for all categories (6 rows section + 1 spacing)
                    current_row += 7
                    
                except Exception as e:
                    print(f"   ❌ Error calculating mapping for {category_name}: {e}")
                    continue
            
            print(f"✅ Consolidated row mapping calculated for {len(consolidated_row_mapping)} categories")
            return consolidated_row_mapping
            
        except Exception as e:
            print(f"Error calculating consolidated row mapping: {e}")
            return {}
    
    def _extract_monthly_data_from_sheet(self, sheet, data_row):
        """Extract monthly data from the Visual sheet"""
        try:
            monthly_data = {}
            
            print(f"🔍 Extracting data from sheet '{sheet.title}' row {data_row}")
            
            # Scan for month columns in row 3, starting from column E (5)
            for col_idx in range(5, min(sheet.max_column + 1, 200)):
                column_letter = self._get_column_letter(col_idx)
                header_cell = sheet[f'{column_letter}3']
                value_cell = sheet[f'{column_letter}{data_row}']
                
                if header_cell.value and '/' in str(header_cell.value):
                    month_str = str(header_cell.value)
                    amount = value_cell.value
                    
                    # print(f"   📅 Column {column_letter}: {month_str} = {amount}")
                    
                    if amount is not None:
                        try:
                            amount = float(amount) if not isinstance(amount, (int, float)) else amount
                            monthly_data[month_str] = amount
                        except (ValueError, TypeError):
                            print(f"   ⚠️ Could not convert amount '{amount}' to float")
                            continue
            
            print(f"   📊 Extracted {len(monthly_data)} months of data")
            return monthly_data
            
        except Exception as e:
            print(f"Error extracting monthly data from sheet: {e}")
            return {}
    
    def _create_matplotlib_chart_filtered(self, monthly_data, category_name, filter_type='all', invertDisplay=True, negative_gravity=False, unified_scale_min=None, unified_scale_max=None):
        """Create matplotlib chart with filtering for positive/negative values - MAINTAINS FULL MONTH RANGE
        
        Args:
            monthly_data: Dictionary of month -> value
            category_name: Name of the category
            filter_type: 'positive', 'negative', 'display_positive', 'display_negative', or 'all'
            invertDisplay: If True, swap what's considered positive vs negative for display
            negative_gravity: If True, chart grows downward from zero (for row 9 charts)
            unified_scale_min: Optional minimum value for unified scaling between positive/negative charts
            unified_scale_max: Optional maximum value for unified scaling between positive/negative charts
        """
        try:
            import pandas as pd
            
            # CRITICAL FIX: Maintain full month range but filter values, don't filter months
            # This preserves the original month positioning and alignment
            filtered_data = {}
            
            for month, value in monthly_data.items():
                # Apply invertDisplay logic to determine what we consider "positive" vs "negative"
                original_value = value  # Keep original value for filtering logic
                display_value = -value if invertDisplay else value
                
                if filter_type == 'positive':
                    # Include values that are positive in the original data
                    if original_value > 0:
                        filtered_data[month] = display_value
                    else:
                        filtered_data[month] = 0  # Show as 0 for months with no positive values
                elif filter_type == 'negative':
                    # Include values that are negative in the original data
                    if original_value < 0:
                        filtered_data[month] = display_value
                    else:
                        filtered_data[month] = 0  # Show as 0 for months with no negative values
                elif filter_type == 'display_positive':
                    # Include values that are positive AFTER invertDisplay logic
                    if display_value > 0:
                        filtered_data[month] = display_value
                    else:
                        filtered_data[month] = 0  # Show as 0 for months with no positive display values
                elif filter_type == 'display_negative':
                    # Include values that are negative AFTER invertDisplay logic
                    if display_value < 0:
                        filtered_data[month] = display_value
                    else:
                        filtered_data[month] = 0  # Show as 0 for months with no negative display values
                else:
                    filtered_data[month] = display_value
            
            # Check if there are any actual values for this filter type
            if filter_type == 'positive':
                actual_values = [v for v in monthly_data.values() if v > 0]
            elif filter_type == 'negative':
                actual_values = [v for v in monthly_data.values() if v < 0]
            elif filter_type == 'display_positive':
                actual_values = [(-v if invertDisplay else v) for v in monthly_data.values() if (-v if invertDisplay else v) > 0]
            elif filter_type == 'display_negative':
                actual_values = [(-v if invertDisplay else v) for v in monthly_data.values() if (-v if invertDisplay else v) < 0]
            else:
                actual_values = [v for v in monthly_data.values() if v != 0]
                
            if not actual_values:
                print(f"No {filter_type} values found for '{category_name}' - skipping chart")
                return None
            
            # Convert to pandas Series for chart creation - KEEPING ALL MONTHS
            monthly_series = pd.Series(filtered_data)
            monthly_series.index = pd.to_datetime(monthly_series.index, format='%m/%Y')
            monthly_series = monthly_series.sort_index()
            
            # Use existing chart creation method with full month range and gravity setting
            return self._create_matplotlib_chart(monthly_series, category_name, negative_gravity=negative_gravity, unified_scale_min=unified_scale_min, unified_scale_max=unified_scale_max)
            
        except Exception as e:
            print(f"Error creating filtered chart: {e}")
            return None
    
    def _insert_chart_image_at_position(self, sheet, chart_path, month_columns, uniform_width, chart_row):
        """Insert chart image at specific position with zero-offset anchoring - SINGLE ROW METHOD"""
        try:
            from openpyxl.drawing.image import Image
            import os
            
            # DEBUG: Check if file exists before trying to use it
            if not os.path.exists(chart_path):
                print(f"❌ Chart file does not exist: {chart_path}")
                return
            
            file_size = os.path.getsize(chart_path)
            print(f"📁 Chart file check: {chart_path} (size: {file_size} bytes)")
            
            img = Image(chart_path)
            print(f"✅ Successfully created Image object from {chart_path}")
            
            # Calculate precise positioning to align with data columns
            if month_columns and uniform_width:
                # Handle both column letters and column numbers
                if isinstance(month_columns[0], str):
                    # month_columns contains letters like ['C', 'D', 'E']
                    start_col_letter = month_columns[0]  # First month column letter
                    end_col_letter = month_columns[-1]   # Last month column letter
                    # Convert letters to numbers for calculations
                    from openpyxl.utils import column_index_from_string
                    start_col = column_index_from_string(start_col_letter)
                    end_col = column_index_from_string(end_col_letter)
                else:
                    # month_columns contains numbers
                    start_col = month_columns[0]  # First month column number
                    end_col = month_columns[-1]   # Last month column number
                    start_col_letter = self._get_column_letter(start_col)
                    end_col_letter = self._get_column_letter(end_col)
                
                # DEBUG: Remove the fake error messages that were confusing
                # print(f"Error converting column number {start_col} to letter...")  # REMOVED
                
                # 🔥 REVERTED: Back to single-row chart method with proper sizing
                # Calculate the total width needed (number of columns * uniform width)
                total_cols = len(month_columns)
                total_width_points = total_cols * uniform_width * 7.5  # Convert Excel width to points
                total_height_points = 90  # Single row height for charts
                
                # Apply the calculated size to the image
                img.width = int(total_width_points)
                img.height = int(total_height_points)
                
                print(f"🎯 Chart sizing: {total_cols} columns × {uniform_width} width = {img.width}×{img.height} pixels")
                
                # Set appropriate row height to accommodate the chart (single row)
                chart_height_points = 90  # Points for Excel row height
                sheet.row_dimensions[chart_row].height = chart_height_points
                
                # Use TwoCellAnchor with zero-offset SINGLE ROW anchoring
                from openpyxl.drawing.spreadsheet_drawing import TwoCellAnchor, AnchorMarker
                
                # Convert to 0-based indexing for anchoring
                start_col_idx = start_col - 1
                start_row_idx = chart_row - 1  
                end_col_idx = end_col - 1
                end_row_idx = chart_row - 1
                
                # REVERTED: Anchor to NEXT column and SAME row (single row spanning)
                anchor = TwoCellAnchor()
                anchor._from = AnchorMarker(col=start_col_idx, row=start_row_idx, colOff=0, rowOff=0)
                anchor.to = AnchorMarker(col=end_col_idx + 1, row=end_row_idx + 1, colOff=0, rowOff=0)  # +1 row only
                
                # Apply the anchor to the image
                img.anchor = anchor
                
                # Add to worksheet
                sheet.add_image(img)
                print(f"✅ Image added to sheet '{sheet.title}' successfully")
                
                print(f"   🎯 Chart inserted at row {chart_row} spanning {start_col_letter} to {end_col_letter}")
                print(f"   📏 Final size: {img.width}×{img.height} pixels in SINGLE ROW")
                
            else:
                print("   ⚠️ No month columns or uniform width - using simple insertion")
                chart_anchor = f"E{chart_row}"
                sheet.add_image(img, chart_anchor)
                print(f"✅ Image added to sheet '{sheet.title}' with simple anchor {chart_anchor}")
            
        except Exception as e:
            print(f"❌ Error inserting chart image: {e}")
            import traceback
            traceback.print_exc()
            
        except Exception as e:
            print(f"Error creating and inserting chart: {e}")
            return None
    
    def _create_matplotlib_chart_from_sheet_data(self, sheet, category_name, data_row=5):
        """Create matplotlib chart from data already in the Visual sheet"""
        try:
            import pandas as pd
            
            # Extract data from the sheet (month columns starting from E)
            monthly_data = {}
            
            # Scan for month columns in row 3, starting from column E (5)
            for col_idx in range(5, min(sheet.max_column + 1, 200)):
                column_letter = self._get_column_letter(col_idx)
                header_cell = sheet[f'{column_letter}3']
                value_cell = sheet[f'{column_letter}{data_row}']  # Use the specified data row
                
                if header_cell.value and '/' in str(header_cell.value):
                    month_str = str(header_cell.value)
                    amount = value_cell.value
                    
                    if amount is not None:
                        try:
                            amount = float(amount) if not isinstance(amount, (int, float)) else amount
                            monthly_data[month_str] = amount
                        except (ValueError, TypeError):
                            continue
            
            if not monthly_data:
                print(f"No monthly data found in Visual sheet for chart creation (data row: {data_row})")
                return None
            
            # Convert to pandas Series for chart creation
            monthly_series = pd.Series(monthly_data)
            monthly_series.index = pd.to_datetime(monthly_series.index, format='%m/%Y')
            monthly_series = monthly_series.sort_index()
            
            # Use existing chart creation method
            return self._create_matplotlib_chart(monthly_series, category_name)
            
        except Exception as e:
            print(f"Error creating chart from sheet data: {e}")
            return None

    def _create_category_data_sheet(self, workbook, category_data, category_name):
        """Create a sheet with raw transaction data for the category"""
        try:
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from datetime import datetime
            import pandas as pd
            
            # Sanitize sheet name (Excel sheet names have restrictions)
            safe_sheet_name = self._sanitize_sheet_name(category_name)
            sheet = workbook.create_sheet(safe_sheet_name)
            
            # Format data like the main table display
            formatted_data = self._format_data_for_display(category_data.copy())
            
            # Header
            sheet['A1'] = f'Transactions - {category_name}'
            sheet['A1'].font = Font(size=14, bold=True)
            sheet['A1'].fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
            sheet['A1'].font = Font(size=14, bold=True, color='FFFFFF')
            
            # Merge header across relevant columns
            num_cols = len(formatted_data.columns)
            if num_cols > 1:
                # Calculate column letter properly for larger numbers
                if num_cols <= 26:
                    end_col = chr(64 + num_cols)
                else:
                    # For columns beyond Z (AA, AB, etc.)
                    end_col = chr(64 + (num_cols - 1) // 26) + chr(65 + (num_cols - 1) % 26)
                sheet.merge_cells(f'A1:{end_col}1')
            
            # Add column headers in row 3
            for col_idx, column_name in enumerate(formatted_data.columns, 1):
                cell = sheet.cell(row=3, column=col_idx, value=column_name)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color='D9E1F2', end_color='D9E1F2', fill_type='solid')
                cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Add data rows
            for row_idx, (_, row) in enumerate(formatted_data.iterrows(), 4):
                for col_idx, value in enumerate(row, 1):
                    column_name = formatted_data.columns[col_idx-1]
                    
                    # Format the value appropriately for display, but keep numbers as numbers for charts
                    if pd.isna(value):
                        display_value = ""
                        cell_value = None
                    elif column_name == 'Date' and isinstance(value, str):
                        # For Date columns, convert back to datetime for chart compatibility
                        # The formatted_data has dates as strings (dd/mm/yyyy), convert back to datetime
                        try:
                            from datetime import datetime
                            cell_value = datetime.strptime(value, '%d/%m/%Y')
                            display_value = value  # Keep display as dd/mm/yyyy
                        except:
                            cell_value = value
                            display_value = value
                    elif column_name == 'Amount' and isinstance(value, (int, float)):
                        # For Amount columns, store the numeric value but format the display
                        display_value = f"£{value:,.2f}"
                        cell_value = float(value)  # Store as number for chart compatibility
                    elif isinstance(value, (int, float)):
                        display_value = str(value)
                        cell_value = value
                    else:
                        display_value = str(value)
                        cell_value = value
                    
                    cell = sheet.cell(row=row_idx, column=col_idx, value=cell_value)
                    
                    # Apply display formatting for different column types
                    if column_name == 'Date' and isinstance(cell_value, datetime):
                        # Set date format for proper chart display but show as dd/mm/yyyy in sheet
                        cell.number_format = 'dd/mm/yyyy'
                        cell.alignment = Alignment(horizontal='center', vertical='center')
                    elif column_name == 'Amount' and isinstance(value, (int, float)):
                        # Set number format to currency for display
                        cell.number_format = '"£"#,##0.00'
                        cell.alignment = Alignment(horizontal='right', vertical='center')
                    elif column_name == 'Amount':
                        cell.alignment = Alignment(horizontal='right', vertical='center')
            
            # Note: Individual column width adjustment will be handled by _apply_standard_and_visual_column_widths()
            # This ensures standard auto-width for data sheets and uniform width for Visual sheets
                
            print(f"✅ Created data sheet for category '{category_name}' with {len(formatted_data)} transactions")
            
        except Exception as e:
            print(f"Error creating category data sheet: {e}")
    
    def _format_data_for_display(self, df):
        """Format DataFrame data to match main table display formatting"""
        try:
            if df is None or df.empty:
                return df
            
            # Create a copy to avoid modifying the original
            display_df = df.copy()
            
            # Remove columns that are typically hidden in the main table
            columns_to_remove = ['ID']
            for col in columns_to_remove:
                if col in display_df.columns:
                    display_df = display_df.drop(col, axis=1)
            
            # Format Date column to match main table (dd/mm/yyyy)
            if 'Date' in display_df.columns:
                # Ensure Date column is datetime
                if not pd.api.types.is_datetime64_any_dtype(display_df['Date']):
                    display_df['Date'] = pd.to_datetime(display_df['Date'])
                
                # Format as dd/mm/yyyy (matching main table)
                display_df['Date'] = display_df['Date'].dt.strftime('%d/%m/%Y')
            
            # Convert bank_type_id to readable description (if it exists)
            if 'bank_type_id' in display_df.columns:
                # Simple mapping for common bank types
                bank_type_mapping = {
                    1: 'Monzo',
                    2: 'Starling', 
                    3: 'Lloyds',
                    4: 'Other'
                }
                display_df['Bank Type'] = display_df['bank_type_id'].map(bank_type_mapping).fillna('Unknown')
                display_df = display_df.drop('bank_type_id', axis=1)
            
            # Rename statement_nickname to Account Nickname for display
            if 'statement_nickname' in display_df.columns:
                display_df = display_df.rename(columns={'statement_nickname': 'Account Nickname'})
            
            # Reorder columns to match typical main table order
            preferred_order = ['Date', 'Description', 'Counter Party', 'Amount', 'My Cat', 'Bank Type', 'Account Nickname']
            existing_cols = [col for col in preferred_order if col in display_df.columns]
            other_cols = [col for col in display_df.columns if col not in preferred_order]
            final_order = existing_cols + other_cols
            
            display_df = display_df.reindex(columns=final_order)
            
            return display_df
            
        except Exception as e:
            print(f"Error formatting data for display: {e}")
            return df
    
    def _create_category_chart_sheet(self, workbook, category_data, category_name):
        """Create a sheet with Excel-native chart showing spending over time"""
        temp_files_to_cleanup = []
        try:
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.chart import BarChart, Reference
            import pandas as pd
            
            # Sanitize sheet name
            safe_sheet_name = self._sanitize_sheet_name(f"{category_name} Visual")
            sheet = workbook.create_sheet(safe_sheet_name)
            
            # Get the data sheet name (should be the category name without " Visual")
            data_sheet_name = self._sanitize_sheet_name(category_name)
            
            # Check if data sheet exists in workbook
            if data_sheet_name not in workbook.sheetnames:
                print(f"Data sheet '{data_sheet_name}' not found for chart creation")
                return
            
            data_sheet = workbook[data_sheet_name]
            
            # Clear any existing content and start fresh
            sheet.delete_rows(1, sheet.max_row)
            sheet.delete_cols(1, sheet.max_column)
            
            # Set category name in C7 (same row as data)
            sheet['C7'] = category_name
            sheet['C7'].font = Font(size=12, bold=True)
            sheet['C7'].alignment = Alignment(horizontal='center', vertical='center')
            
            # Find Date and Amount columns in the data sheet
            date_col = None
            amount_col = None
            
            # Check the header row (row 3) to find column positions
            print(f"🔍 Scanning headers in data sheet '{data_sheet_name}':")
            for col_idx in range(1, min(data_sheet.max_column + 1, 20)):  # Limit scan to first 20 columns
                header_cell = data_sheet.cell(row=3, column=col_idx)
                header_value = header_cell.value
                print(f"   Column {col_idx}: '{header_value}'")
                
                if header_value == 'Date':
                    date_col = col_idx
                    print(f"   ✅ Found Date column at position {col_idx}")
                elif header_value == 'Amount':
                    amount_col = col_idx
                    print(f"   ✅ Found Amount column at position {col_idx}")
            
            if not date_col or not amount_col:
                print(f"❌ Could not find required columns in data sheet '{data_sheet_name}'")
                return
            
            # Get all data from the source sheet
            data_rows = []
            for row_idx in range(4, data_sheet.max_row + 1):
                date_value = data_sheet.cell(row=row_idx, column=date_col).value
                amount_value = data_sheet.cell(row=row_idx, column=amount_col).value
                
                if date_value and amount_value is not None:
                    try:
                        # Convert amount to float if it's a string
                        if isinstance(amount_value, str):
                            amount_value = float(amount_value.replace('£', '').replace(',', ''))
                        amount_value = float(amount_value)
                        data_rows.append({'date': date_value, 'amount': amount_value})
                    except (ValueError, TypeError):
                        continue
                else:
                    break
            
            if not data_rows:
                print(f"❌ No valid data found in sheet '{data_sheet_name}'")
                return
            
            # Create DataFrame and group by month/year
            df = pd.DataFrame(data_rows)
            df['date'] = pd.to_datetime(df['date'])
            df['month_year'] = df['date'].dt.to_period('M')
            
            # Calculate monthly totals
            monthly_totals = df.groupby('month_year')['amount'].sum().sort_index()
            total_amount = df['amount'].sum()
            
            # Set up headers starting from D3
            current_col = 4  # Column D
            
            # Total amount header and value
            sheet.cell(row=3, column=current_col, value="Total amount")
            sheet.cell(row=3, column=current_col).font = Font(bold=True)
            sheet.cell(row=3, column=current_col).alignment = Alignment(horizontal='center')
            
            sheet.cell(row=5, column=current_col, value=total_amount)
            sheet.cell(row=5, column=current_col).number_format = '[$£-809]#,##0.00'
            sheet.cell(row=5, column=current_col).alignment = Alignment(horizontal='center')
            
            current_col += 1
            
            # Monthly headers and values
            month_columns = []
            for month_period, amount in monthly_totals.items():
                # Format month as MM/YYYY
                month_str = month_period.strftime('%m/%Y')
                
                # Set header
                sheet.cell(row=3, column=current_col, value=month_str)
                sheet.cell(row=3, column=current_col).font = Font(bold=True)
                sheet.cell(row=3, column=current_col).alignment = Alignment(horizontal='center')
                
                # Set value
                sheet.cell(row=5, column=current_col, value=amount)
                sheet.cell(row=5, column=current_col).number_format = '[$£-809]#,##0.00'
                sheet.cell(row=5, column=current_col).alignment = Alignment(horizontal='center')
                
                month_columns.append(current_col)
                current_col += 1
            
            # DISABLED: Chart creation moved to dedicated _create_and_insert_chart_with_actual_widths method
            # This prevents duplicate chart insertion and uses the STRETCHED approach for perfect alignment
            print(f"✅ Created data sheet for category '{category_name}' with {len(monthly_totals)} months")
            
        except Exception as e:
            print(f"Error creating category chart sheet: {e}")
            import traceback
            traceback.print_exc()
        
        return temp_files_to_cleanup
    
    def _get_category_color(self, category_name):
        """Get the color for a specific category from the main window's category structure"""
        try:
            # print(f"🎨 DEBUG: Looking up color for category '{category_name}'")
            
            # If we have a reference to the main window, use its category color system
            if self.main_window and hasattr(self.main_window, 'get_subcategory_color'):
                color = self.main_window.get_subcategory_color(category_name)
                if color:
                    # Ensure color is a string, not a QColor object
                    if hasattr(color, 'name') and callable(getattr(color, 'name')):
                        # QColor object - convert to hex string
                        color_str = color.name()
                        # print(f"🎨 DEBUG: Converted QColor to string for '{category_name}' -> {color_str}")
                        return color_str
                    elif isinstance(color, str):
                        # print(f"🎨 DEBUG: Found color in main window for '{category_name}' -> {color}")
                        return color
                    else:
                        # Try to convert to string
                        color_str = str(color)
                        # print(f"🎨 DEBUG: Converted color to string for '{category_name}' -> {color_str}")
                        return color_str
                else:
                    print(f"🎨 DEBUG: No color found in main window for '{category_name}'")
            
            # If we have a reference to the main window's cat_color_map, try that
            if self.main_window and hasattr(self.main_window, 'cat_color_map'):
                if category_name in self.main_window.cat_color_map:
                    color = self.main_window.cat_color_map[category_name]
                    # Ensure this is also a string
                    if hasattr(color, 'name') and callable(getattr(color, 'name')):
                        color_str = color.name()
                        print(f"🎨 DEBUG: Found and converted QColor in cat_color_map for '{category_name}' -> {color_str}")
                        return color_str
                    else:
                        print(f"🎨 DEBUG: Found color in cat_color_map for '{category_name}' -> {color}")
                        return color
                else:
                    print(f"🎨 DEBUG: Category '{category_name}' not found in cat_color_map")
            
            # Fallback to a professional blue color
            fallback_color = '#366092'
            print(f"🎨 DEBUG: Using fallback color for '{category_name}' -> {fallback_color}")
            return fallback_color
            
        except Exception as e:
            print(f"⚠️ Error getting category color for '{category_name}': {e}")
            # Fallback to a professional blue color
            fallback_color = '#366092'
            print(f"🎨 DEBUG: Using fallback color for '{category_name}' -> {fallback_color}")
            return fallback_color

    def _create_matplotlib_chart(self, monthly_totals, category_name, negative_gravity=False, unified_scale_min=None, unified_scale_max=None):
        """Create a matplotlib chart and save as temporary image file
        
        Args:
            monthly_totals: Series with monthly data
            category_name: Name of the category
            negative_gravity: If True, chart grows downward from zero (for negative charts)
            unified_scale_min: Optional minimum value for unified scaling between positive/negative charts
            unified_scale_max: Optional maximum value for unified scaling between positive/negative charts
        """
        if not MATPLOTLIB_AVAILABLE:
            print(f"⚠️ matplotlib not available - using fallback chart for {category_name}")
            return self._create_fallback_chart(monthly_totals, category_name)
            
        try:
            import matplotlib
            matplotlib.use('Agg')  # Use non-interactive backend
            import matplotlib.pyplot as plt
            import matplotlib.dates as mdates
            import tempfile
            import numpy as np
            
            # Get category-specific color
            category_color = self._get_category_color(category_name)
            
            # Set background color based on chart type (define early for use in figure creation)
            bg_color = '#f0f0f0' if negative_gravity else 'white'  # Even lighter grey for lower charts, white for upper charts
            
            # Create figure with dynamic width based on data points
            num_months = len(monthly_totals)
            # 🐛 DEBUG: Use more reasonable figure size
            # Calculate width: minimum 4 inches, scale with data but cap at reasonable size
            figure_width = max(4, min(12, num_months * 0.8))  # More reasonable scaling
            fig, ax = plt.subplots(figsize=(figure_width, 2.5))  # Slightly smaller height
            
            # Set BOTH figure background (outside) AND axes background (inside chart area)
            fig.patch.set_facecolor(bg_color)  # Outside the chart area  
            ax.set_facecolor(bg_color)         # Inside the chart area (main fix!)
            
            print(f"🔍 DEBUG - Chart figure dimensions:")
            print(f"   📊 Data points: {num_months} months")
            print(f"   📐 Figure size: {figure_width} x 2.5 inches")
            print(f"   ⬇️ Negative gravity: {negative_gravity}")
            
            # Prepare data
            months = list(monthly_totals.index)
            amounts = list(monthly_totals.values)
            
            # Convert period objects to strings for x-axis labels
            month_labels = [month.strftime('%m/%Y') for month in months]
            x_positions = np.arange(len(months))
            
            # Handle negative gravity - invert the chart orientation
            if negative_gravity:
                # For negative gravity, we want bars to grow downward from zero
                # Invert the y-axis so zero is at top and negative values go down
                amounts = [-abs(amount) for amount in amounts]  # Ensure all values are negative for downward growth
                
                # Create bars - they will extend downward from zero
                bars = ax.bar(x_positions, amounts, color=category_color, width=0.7, edgecolor='none')
                
                # Invert y-axis so zero is at top
                ax.invert_yaxis()
                
                # Set y-axis limits with unified scale if provided, otherwise use automatic scaling
                if unified_scale_min is not None and unified_scale_max is not None:
                    # Use unified scale for consistent proportions
                    # Calculate the maximum absolute value from the unified scale to ensure both charts use same scale range
                    max_abs_value = max(abs(unified_scale_min), abs(unified_scale_max))
                    scale_bottom = -max_abs_value * 1.1
                    ax.set_ylim(top=0, bottom=scale_bottom)
                    # print(f"   📏 Using unified scale for negative chart: top=0, bottom={scale_bottom} (max_abs={max_abs_value})")
                else:
                    # Default automatic scaling
                    min_amount = min(amounts) if amounts else 0
                    ax.set_ylim(top=0, bottom=min_amount * 1.1)  # Add 10% padding at bottom
                
            else:
                # Standard positive gravity - bars grow upward from zero
                bars = ax.bar(x_positions, amounts, color=category_color, width=0.7, edgecolor='none')
                
                # Set y-axis limits with unified scale if provided, otherwise use automatic scaling
                if unified_scale_min is not None and unified_scale_max is not None:
                    # Use unified scale for consistent proportions
                    # Calculate the maximum absolute value from the unified scale to ensure both charts use same scale range
                    max_abs_value = max(abs(unified_scale_min), abs(unified_scale_max))
                    scale_top = max_abs_value * 1.1
                    ax.set_ylim(bottom=0, top=scale_top)
                    print(f"   📏 Using unified scale for positive chart: bottom=0, top={scale_top} (max_abs={max_abs_value})")
                else:
                    # Default automatic scaling - set y-axis to start from 0
                    ax.set_ylim(bottom=0)
            
            # Set x-axis limits to eliminate side margins completely
            ax.set_xlim(-0.5, len(months) - 0.5)
            
            # Remove ALL chart elements for clean appearance
            ax.set_xticks([])  # Remove x-axis ticks
            ax.set_yticks([])  # Remove y-axis ticks
            ax.set_xlabel('')  # Remove x-axis label
            ax.set_ylabel('')  # Remove y-axis label
            ax.set_title('')   # Remove title
            
            # Remove spines (axis lines)
            for spine in ax.spines.values():
                spine.set_visible(False)
            
            # Remove grid
            ax.grid(False)
            
            # Remove all padding and margins - more aggressive approach
            fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
            plt.subplots_adjust(left=0, right=1, top=1, bottom=0, hspace=0, wspace=0)
            
            # Remove any axis margins
            ax.margins(0)
            
            # Set tight layout with zero padding
            plt.tight_layout(pad=0)
            
            # Create temporary files - use high-res PNG (EPS requires Ghostscript which isn't available)
            temp_png_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
            temp_png_path = temp_png_file.name
            temp_png_file.close()
            
            # Create high-resolution PNG chart (since EPS/Ghostscript isn't available)
            png_success = False
            try:
                # � HIGH-RES: Use 300 DPI for ultra-sharp, crystal-clear charts
                chart_dpi = 300  # High resolution for crisp, professional-quality charts
                print(f"🔍 DEBUG - Chart creation settings:")
                print(f"   📊 Figure size: {figure_width} x 3 inches")
                print(f"   📐 DPI: {chart_dpi} (ultra-sharp resolution)")
                print(f"   📏 Expected pixel size: {int(figure_width * chart_dpi)} x {int(3 * chart_dpi)} pixels")
                print(f"   🎨 Background color: {bg_color} ({'darker grey for lower chart' if negative_gravity else 'white for upper chart'})")
                
                # Save as high-resolution PNG for crisp, professional quality
                plt.savefig(temp_png_path, 
                           format='png',
                           dpi=chart_dpi,  # High-resolution for crystal-clear charts
                           bbox_inches='tight', 
                           pad_inches=0,
                           facecolor=bg_color,
                           edgecolor='none',
                           transparent=False)
                png_success = True
                
                # 🐛 DEBUG: Check actual file size
                import os
                if os.path.exists(temp_png_path):
                    file_size = os.path.getsize(temp_png_path)
                    print(f"   📁 Actual file size: {file_size:,} bytes ({file_size/1024:.1f} KB)")
                
                print("✅ Reasonable-resolution PNG chart created successfully")
            except Exception as png_error:
                print(f"⚠️ PNG creation failed: {png_error}")
                png_success = False
            
            # Always create PNG as fallback
            plt.savefig(temp_png_path, 
                       dpi=300,  # Consistent high-resolution DPI for ultra-crisp PNG
                       bbox_inches='tight', 
                       pad_inches=0,
                       facecolor=bg_color,
                       edgecolor='none',
                       transparent=False,
                       format='png',
                       pil_kwargs={'optimize': False})
            
            # Close the figure to free memory
            plt.close(fig)
            
            # Try to use EPS first (vector graphics for perfect quality)
            try:
                # Test if the EPS file was created successfully
                if png_success and os.path.exists(temp_png_path) and os.path.getsize(temp_png_path) > 0:
                    print(f"✅ Created matplotlib PNG chart: {temp_png_path}")
                    print(f"   📊 Chart data: {len(amounts)} bars")
                    print(f"   🎨 Color: {category_color} (category-specific)")
                    print(f"   � Format: SVG (vector graphics - crisp at any size)")
                    print(f"   �📏 Bar spacing: 0.7 width for better readability")
                    # Keep PNG file - don't remove it since we're returning it!
                    return temp_png_path
            except Exception as svg_error:
                print(f"⚠️ SVG usage issue: {svg_error}")
            
            # Fallback to PNG if SVG didn't work
            if os.path.exists(temp_png_path) and os.path.getsize(temp_png_path) > 0:
                print(f"✅ Created matplotlib PNG chart: {temp_png_path}")
                print(f"   📊 Chart data: {len(amounts)} bars") 
                print(f"   🎨 Color: {category_color} (category-specific)")
                print(f"   📐 Format: PNG (400 DPI for ultra-sharp raster graphics)")
                print(f"   📏 Bar spacing: 0.7 width for better readability")
                # Clean up EPS file since we're using PNG
                try:
                    # No need to remove EPS file since we're not creating it
                    pass
                except:
                    pass
                return temp_png_path
            
            # If both failed, clean up and return None
            # Clean up PNG file if creation failed
            try:
                if os.path.exists(temp_png_path):
                    os.remove(temp_png_path)
            except:
                pass
            return None
            
        except ImportError as e:
            print(f"❌ matplotlib not available: {e}")
            print("💡 Consider running: pip install matplotlib")
            return self._create_fallback_chart(monthly_totals, category_name)
        except Exception as e:
            print(f"❌ Error creating matplotlib chart: {e}")
            import traceback
            traceback.print_exc()
            return self._create_fallback_chart(monthly_totals, category_name)
    
    def _create_matplotlib_chart_png_only(self, monthly_totals, category_name):
        """Create a matplotlib chart as PNG only (fallback when SVG fails)"""
        if not MATPLOTLIB_AVAILABLE:
            print(f"⚠️ matplotlib not available - using fallback chart for {category_name}")
            return self._create_fallback_chart(monthly_totals, category_name)
            
        try:
            import matplotlib
            matplotlib.use('Agg')  # Use non-interactive backend
            import matplotlib.pyplot as plt
            import tempfile
            import numpy as np
            
            # Create figure with dynamic width based on data points
            num_months = len(monthly_totals)
            figure_width = max(6, min(20, num_months * 0.3))
            fig, ax = plt.subplots(figsize=(figure_width, 3))
            
            # Prepare data
            months = list(monthly_totals.index)
            amounts = list(monthly_totals.values)
            
            # Convert period objects to strings for x-axis labels
            month_labels = [month.strftime('%m/%Y') for month in months]
            x_positions = np.arange(len(months))
            
            # Create bars with spacing between them for better readability
            bars = ax.bar(x_positions, amounts, color='#366092', width=0.7, edgecolor='none')
            
            # Set x-axis limits to eliminate side margins completely
            ax.set_xlim(-0.5, len(months) - 0.5)
            
            # Remove ALL chart elements for clean appearance
            ax.set_xticks([])  # Remove x-axis ticks
            ax.set_yticks([])  # Remove y-axis ticks
            ax.set_xlabel('')  # Remove x-axis label
            ax.set_ylabel('')  # Remove y-axis label
            ax.set_title('')   # Remove title
            
            # Remove spines (borders)
            for spine in ax.spines.values():
                spine.set_visible(False)
            
            # Remove grid
            ax.grid(False)
            
            # Set y-axis to start from 0
            ax.set_ylim(bottom=0)
            
            # Remove all padding and margins
            fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
            plt.subplots_adjust(left=0, right=1, top=1, bottom=0, hspace=0, wspace=0)
            ax.margins(0)
            plt.tight_layout(pad=0)
            
            # Create temporary PNG file
            temp_png_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
            temp_png_path = temp_png_file.name
            temp_png_file.close()
            
            # Save as high-resolution PNG
            plt.savefig(temp_png_path, 
                       dpi=300,
                       bbox_inches='tight', 
                       pad_inches=0,
                       facecolor='white',
                       edgecolor='none',
                       transparent=False,
                       format='png')
            
            # Close the figure to free memory
            plt.close(fig)
            
            if os.path.exists(temp_png_path) and os.path.getsize(temp_png_path) > 0:
                print(f"✅ Created PNG-only fallback chart: {temp_png_path}")
                return temp_png_path
            else:
                return None
                
        except Exception as e:
            print(f"❌ PNG-only chart creation failed: {e}")
            return None
    
    def _create_fallback_chart(self, monthly_totals, category_name):
        """Create a simple text-based chart as fallback when matplotlib isn't available"""
        try:
            import tempfile
            
            print("📊 Creating fallback text chart since matplotlib is not available")
            
            # Create a simple text representation
            temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
            temp_file_path = temp_file.name
            
            # Write chart data as text
            temp_file.write(f"Chart for {category_name}\n")
            temp_file.write("=" * 50 + "\n\n")
            
            for month, amount in monthly_totals.items():
                month_str = month.strftime('%m/%Y')
                bar_length = int(amount / max(monthly_totals.values) * 40) if monthly_totals.values else 0
                bar = "█" * bar_length
                temp_file.write(f"{month_str}: {bar} £{amount:,.2f}\n")
            
            temp_file.close()
            
            print(f"📝 Created fallback text chart: {temp_file_path}")
            return None  # Return None to indicate no image was created
            
        except Exception as e:
            print(f"❌ Error creating fallback chart: {e}")
            return None
            
            print(f"✅ Created clean chart sheet for category '{category_name}' with {len(monthly_totals)} months")
            
        except Exception as e:
            print(f"Error creating category chart sheet: {e}")
            import traceback
            traceback.print_exc()
    
    def _sanitize_sheet_name(self, name):
        """Sanitize sheet name for Excel compatibility"""
        try:
            if not name:
                return "Sheet"
            
            # Excel sheet name restrictions:
            # - Max 31 characters
            # - Cannot contain: \ / ? * [ ]
            # - Cannot be empty
            # - Cannot start or end with single quote
            
            sanitized = str(name)
            invalid_chars = ['\\', '/', '?', '*', '[', ']']
            for char in invalid_chars:
                sanitized = sanitized.replace(char, '_')
            
            # Remove leading/trailing single quotes
            sanitized = sanitized.strip("'")
            
            # Limit to 31 characters
            if len(sanitized) > 31:
                sanitized = sanitized[:28] + "..."
            
            # Ensure not empty
            if not sanitized:
                sanitized = "Sheet"
                
            return sanitized
            
        except Exception as e:
            print(f"Error sanitizing sheet name '{name}': {e}")
            return "Sheet"
    
    def _get_column_letter(self, col_num):
        """Convert column number to Excel letter (1=A, 2=B, etc.)"""
        try:
            if col_num <= 0:
                print(f"⚠️ Invalid column number: {col_num} (returning A)")
                return "A"
            
            result = ""
            while col_num > 0:
                col_num -= 1  # Adjust for 0-based indexing
                result = chr(65 + (col_num % 26)) + result
                col_num //= 26
            
            return result
            
        except Exception as e:
            print(f"Error converting column number {col_num} to letter: {e}")
            return "A"
    
    def _calculate_chart_width_pixels(self, sheet_or_num_cols, start_col_or_uniform_width=None, end_col=None, uniform_width=None):
        """Calculate exact chart width in pixels - supports both new and old calling patterns"""
        try:
            # New calling pattern: _calculate_chart_width_pixels(sheet, start_col, end_col, uniform_width)
            if hasattr(sheet_or_num_cols, 'column_dimensions'):  # It's a sheet object
                sheet = sheet_or_num_cols
                start_col = start_col_or_uniform_width
                
                # NEW APPROACH: Query Excel directly for actual pixel widths
                total_width_pixels = 0
                
                print(f"📐 Calculating exact chart width from Excel columns {start_col} to {end_col}:")
                
                for col_idx in range(start_col, end_col + 1):
                    col_letter = self._get_column_letter(col_idx)
                    
                    # Get the column width from Excel (in Excel units)
                    excel_column_width = sheet.column_dimensions[col_letter].width
                    
                    # If width not set, use the uniform_width or Excel default
                    if excel_column_width is None:
                        if uniform_width:
                            excel_column_width = uniform_width
                        else:
                            excel_column_width = 8.43  # Excel default column width
                    
                    # Convert Excel column width to pixels using Excel's own formula
                    # Excel formula: pixels = Truncate(((256 * width + Truncate(128/7))/256)*7)
                    # Simplified: pixels ≈ width * 7 + 5 (for most cases)
                    # More accurate conversion based on Excel documentation
                    if excel_column_width < 1:
                        column_width_pixels = int(excel_column_width * 12)  # For very narrow columns
                    else:
                        # Excel's actual formula for column width to pixels
                        column_width_pixels = int(((256 * excel_column_width + int(128/7))/256) * 7)
                    
                    total_width_pixels += column_width_pixels
                    
                    print(f"   Column {col_letter}: {excel_column_width:.2f} Excel units = {column_width_pixels}px")
                
                print(f"   📏 Total calculated width: {total_width_pixels}px across {end_col - start_col + 1} columns")
                
                # Only enforce minimum width - let Excel determine maximum based on actual needs
                min_width = 200
                original_width = total_width_pixels
                
                if total_width_pixels < min_width:
                    total_width_pixels = min_width
                    print(f"   ⚠️  Width increased from {original_width}px to minimum {total_width_pixels}px")
                else:
                    print(f"   ✅ Using Excel's exact width calculation: {total_width_pixels}px (no artificial limits)")
                
                return total_width_pixels
            
            else:
                # Old calling pattern: _calculate_chart_width_pixels(num_columns, uniform_width)
                num_columns = sheet_or_num_cols
                uniform_width = start_col_or_uniform_width
                
                print(f"⚠️  Using legacy width calculation method (consider updating to new method)")
                
                # If uniform width is provided, use accurate conversion
                if uniform_width:
                    # Excel column width to pixels conversion:
                    # Excel width units * 8.43 pixels per unit (more accurate conversion)
                    pixels_per_excel_unit = 8.43
                    chart_width_pixels = int(num_columns * uniform_width * pixels_per_excel_unit)
                    
                    print(f"📐 Legacy width calculation details:")
                    print(f"   Columns: {num_columns}")
                    print(f"   Uniform width: {uniform_width} Excel units")
                    print(f"   Pixels per unit: {pixels_per_excel_unit}")
                    print(f"   Calculated width: {chart_width_pixels}px")
                else:
                    # Fallback to previous method (80 pixels per column)
                    chart_width_pixels = num_columns * 80
                    print(f"📐 Legacy fallback width calculation: {num_columns} columns × 80px = {chart_width_pixels}px")
                
                # Only enforce minimum width for legacy method too
                min_width = 300
                original_width = chart_width_pixels
                
                if chart_width_pixels < min_width:
                    chart_width_pixels = min_width
                    print(f"   ⚠️  Legacy width increased from {original_width}px to minimum {chart_width_pixels}px")
                else:
                    print(f"   ✅ Using legacy calculated width: {chart_width_pixels}px (no artificial maximum)")
                
                return chart_width_pixels
            
        except Exception as e:
            print(f"Error calculating chart width: {e}")
            # Fallback calculation
            if hasattr(sheet_or_num_cols, 'column_dimensions'):
                num_columns = end_col - start_col_or_uniform_width + 1 if end_col and start_col_or_uniform_width else 5
            else:
                num_columns = sheet_or_num_cols if isinstance(sheet_or_num_cols, int) else 5
            
            fallback_width = num_columns * 80
            print(f"   Using fallback: {num_columns} columns × 80px = {fallback_width}px")
            return fallback_width
    
    def _get_merged_cell_pixel_width(self, sheet, start_col, end_col):
        """Get exact pixel width of merged cells including borders and spacing"""
        try:
            print(f"🔍 Getting exact merged cell pixel width for columns {start_col} to {end_col}...")
            
            # Method 1: Try to use openpyxl's built-in cell coordinate methods
            try:
                from openpyxl.utils import get_column_letter
                from openpyxl.utils.cell import coordinate_to_tuple, column_index_from_string
                
                # Get the actual worksheet dimensions
                start_col_letter = get_column_letter(start_col)
                end_col_letter = get_column_letter(end_col)
                
                print(f"   📏 Measuring merged area: {start_col_letter} to {end_col_letter}")
                
                # Calculate total width including borders
                total_width = 0
                border_width_per_cell = 1  # Excel typically uses 1px borders
                
                for col_idx in range(start_col, end_col + 1):
                    col_letter = get_column_letter(col_idx)
                    
                    # Get column width in Excel units
                    col_dimension = sheet.column_dimensions[col_letter]
                    excel_width = col_dimension.width if col_dimension.width else 8.43
                    
                    # Convert to pixels using Excel's formula
                    if excel_width < 1:
                        pixels = int(excel_width * 12)
                    else:
                        pixels = int(((256 * excel_width + int(128/7))/256) * 7)
                    
                    total_width += pixels
                    print(f"      Column {col_letter}: {excel_width:.2f} units = {pixels}px")
                
                # Add border space between columns (n-1 borders for n columns)
                num_borders = end_col - start_col  # Number of internal borders
                border_space = num_borders * border_width_per_cell
                total_width += border_space
                
                print(f"   📐 Content width: {total_width - border_space}px")
                print(f"   🔲 Border space: {border_space}px ({num_borders} borders × {border_width_per_cell}px)")
                print(f"   📏 Total merged cell width: {total_width}px")
                
                return total_width
                
            except Exception as e:
                print(f"   ⚠️  Method 1 failed: {e}")
                return None
                
        except Exception as e:
            print(f"❌ Error getting merged cell width: {e}")
            return None
    
    def _calculate_chart_height_pixels(self, sheet, start_row, end_row):
        """Calculate chart height in pixels based on Excel row heights"""
        try:
            total_height_points = 0
            
            # Get the height of each row in the range
            for row_num in range(start_row, end_row + 1):
                row_height = sheet.row_dimensions[row_num].height
                
                # If height is None, use Excel's default row height (15 points)
                if row_height is None:
                    row_height = 15  # Default Excel row height in points
                
                total_height_points += row_height
                print(f"      📏 Row {row_num} height: {row_height} points")
            
            # Convert points to pixels (1 point = 1.33 pixels approximately)
            points_to_pixels = 1.33
            chart_height_pixels = int(total_height_points * points_to_pixels)
            
            # Ensure reasonable minimum and maximum
            chart_height_pixels = max(150, min(chart_height_pixels, 800))
            
            print(f"      📊 Total height: {total_height_points} points = {chart_height_pixels} pixels")
            return chart_height_pixels
            
        except Exception as e:
            print(f"Error calculating chart height: {e}")
            # Fallback: use reasonable default based on number of rows
            num_rows = end_row - start_row + 1
            return num_rows * 20  # 20 pixels per row as fallback

    def _calculate_uniform_width_for_visual_sheet(self, sheet, month_columns):
        """Pre-calculate the uniform width that will be applied to Visual sheet month columns"""
        try:
            month_column_widths = []
            
            # Scan the month columns and calculate width needed (same logic as in _apply_standard_and_visual_column_widths)
            for col_idx in month_columns:
                column_letter = self._get_column_letter(col_idx)
                header_cell = sheet[f'{column_letter}3']
                value_cell = sheet[f'{column_letter}5']
                
                if header_cell.value:
                    # Calculate width needed for this column (header vs value)
                    header_width = len(str(header_cell.value))
                    value_width = 0
                    
                    if value_cell.value is not None:
                        if isinstance(value_cell.value, (int, float)):
                            # Format as currency for width calculation
                            value_text = f"£{value_cell.value:,.2f}"
                            value_width = len(value_text)
                        else:
                            value_width = len(str(value_cell.value))
                    
                    column_width_needed = max(header_width, value_width)
                    month_column_widths.append(column_width_needed)
            
            # Calculate uniform width (same logic as _apply_standard_and_visual_column_widths)
            if month_column_widths:
                uniform_width = max(month_column_widths) + 2  # Add padding
                uniform_width = min(max(uniform_width, 10), 20)  # Reasonable limits for month columns
                print(f"      📏 Pre-calculated uniform width for chart sizing: {uniform_width}")
                return uniform_width
            else:
                # Fallback to reasonable default
                return 12
                
        except Exception as e:
            print(f"Error pre-calculating uniform width: {e}")
            return 12  # Fallback default

    def _apply_standard_and_visual_column_widths(self, workbook):
        """Apply standard auto-width to all sheets, with special uniform width for Visual sheet month columns"""
        try:
            print("📏 Applying column width optimization...")
            
            # Step 1: Apply standard auto-width to ALL columns in ALL sheets
            print("   📊 Applying standard auto-width to all sheets...")
            total_columns_updated = 0
            
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                sheet_columns_updated = 0
                
                # Apply standard auto-width to all columns with content
                for col_idx, column in enumerate(sheet.columns, 1):
                    column_letter = self._get_column_letter(col_idx)
                    max_length = 0
                    
                    # Find the longest content in this column
                    for cell in column:
                        try:
                            if hasattr(cell, 'value') and cell.value is not None:
                                # Handle different cell value types
                                if hasattr(cell.value, 'strftime'):  # DateTime
                                    cell_content = cell.value.strftime('%d/%m/%Y')
                                elif isinstance(cell.value, (int, float)):
                                    # For numbers, consider the formatted display width
                                    if cell.number_format and '£' in cell.number_format:
                                        # Currency format - account for £ symbol and commas
                                        cell_content = f"£{cell.value:,.2f}"
                                    else:
                                        cell_content = str(cell.value)
                                else:
                                    cell_content = str(cell.value)
                                
                                content_length = len(cell_content)
                                if content_length > max_length:
                                    max_length = content_length
                        except:
                            pass
                    
                    # Apply standard auto-width with reasonable limits
                    if max_length > 0:
                        adjusted_width = min(max(max_length + 2, 8), 50)  # Min 8, Max 50, +2 padding
                        sheet.column_dimensions[column_letter].width = adjusted_width
                        sheet_columns_updated += 1
                        total_columns_updated += 1
                
                print(f"      ✅ Applied auto-width to {sheet_columns_updated} columns in '{sheet_name}'")
            
            # Step 2: Find Visual sheets and apply uniform width to month/year columns
            visual_sheets_processed = 0
            uniform_width_for_charts = None
            
            for sheet_name in workbook.sheetnames:
                if ' Visual' in sheet_name:
                    print(f"   🎯 Processing Visual sheet: '{sheet_name}'")
                    sheet = workbook[sheet_name]
                    
                    # Find month/year columns (starting from C3, D3, etc. with new layout)
                    month_columns = []
                    month_column_widths = []
                    
                    # Scan from column C (3) onwards for month/year headers in row 3
                    for col_idx in range(3, min(sheet.max_column + 1, 200)):  # Start from column C with new layout
                        column_letter = self._get_column_letter(col_idx)
                        header_cell = sheet[f'{column_letter}3']
                        value_cell = sheet[f'{column_letter}5']
                        
                        if header_cell.value:
                            # Check if this looks like a month/year header (MM/YYYY format)
                            # Skip "Avg/Month" column
                            header_text = str(header_cell.value)
                            if '/' in header_text and len(header_text) <= 7 and header_text != "Avg/Month":  # MM/YYYY format only
                                month_columns.append(col_idx)
                                
                                # Calculate width needed for this column (header vs value)
                                header_width = len(header_text)
                                value_width = 0
                                value_text = "N/A"
                                
                                if value_cell.value is not None:
                                    if isinstance(value_cell.value, (int, float)):
                                        # Format as currency for width calculation
                                        value_text = f"£{value_cell.value:,.2f}"
                                        value_width = len(value_text)
                                    else:
                                        value_text = str(value_cell.value)
                                        value_width = len(value_text)
                                
                                column_width_needed = max(header_width, value_width)
                                month_column_widths.append(column_width_needed)
                                
                                # print(f"      📅 Found month column {column_letter}: '{header_text}' (header: {header_width}, value: '{value_text}' ({value_width}), needed: {column_width_needed})")
                    
                    # Calculate uniform width for month columns
                    if month_columns and month_column_widths:
                        uniform_width = max(month_column_widths) + 2  # Add padding
                        uniform_width = min(max(uniform_width, 10), 20)  # Reasonable limits for month columns
                        
                        # Apply uniform width to all month columns
                        for col_idx in month_columns:
                            column_letter = self._get_column_letter(col_idx)
                            sheet.column_dimensions[column_letter].width = uniform_width
                        
                        # Store for chart width calculation
                        if uniform_width_for_charts is None:
                            uniform_width_for_charts = uniform_width
                            self._uniform_column_width = uniform_width
                        
                        print(f"      ✅ Applied uniform width ({uniform_width}) to {len(month_columns)} month columns")
                        visual_sheets_processed += 1
                    else:
                        print(f"      ⚠️ No month columns found in '{sheet_name}'")
            
            print(f"✅ Column width optimization completed!")
            print(f"   📊 Total columns with standard auto-width: {total_columns_updated}")
            print(f"   🎯 Visual sheets processed: {visual_sheets_processed}")
            if uniform_width_for_charts:
                print(f"   📏 Uniform width for month columns: {uniform_width_for_charts}")
                print(f"   � Charts will align perfectly with month data columns")
            
            return uniform_width_for_charts
            
        except Exception as e:
            print(f"❌ Error applying column widths: {e}")
            import traceback
            traceback.print_exc()
            return 15  # Return default width
    
    def _create_monthly_pivot_sheet(self, worksheet, pivot_data):
        """Create formatted monthly pivot sheet in Excel"""
        try:
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils.dataframe import dataframe_to_rows
            
            # Header
            worksheet['A1'] = 'Monthly Category Breakdown'
            worksheet['A1'].font = Font(size=16, bold=True)
            worksheet['A1'].fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
            worksheet['A1'].font = Font(size=16, bold=True, color='FFFFFF')
            
            # Format the pivot data for display
            formatted_pivot = self._format_monthly_pivot_for_export(pivot_data)
            
            # Merge header across all columns
            max_col = len(formatted_pivot.columns)
            
            # Calculate the column letter for the max column
            if max_col <= 26:
                max_col_letter = chr(64 + max_col)  # A=65, so 64+1=A
            else:
                # For columns beyond Z, we need double letters (AA, AB, etc.)
                first_letter = chr(64 + (max_col - 1) // 26)
                second_letter = chr(65 + (max_col - 1) % 26)
                max_col_letter = first_letter + second_letter
            
            merge_range = f'A1:{max_col_letter}1'
            worksheet.merge_cells(merge_range)
            
            # Add description
            worksheet['A2'] = 'Monthly breakdown showing Amount, Count, and Average for each category'
            worksheet['A2'].font = Font(italic=True)
            worksheet.merge_cells(f'A2:{max_col_letter}2')
            
            # Headers
            for col_idx, header in enumerate(formatted_pivot.columns, 1):
                cell = worksheet.cell(row=4, column=col_idx, value=header)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color='D9E1F2', end_color='D9E1F2', fill_type='solid')
                cell.alignment = Alignment(horizontal='center', vertical='center')
                
                # Set different background colors for different column types
                if 'Amount' in header:
                    cell.fill = PatternFill(start_color='E2EFDA', end_color='E2EFDA', fill_type='solid')  # Light green
                elif 'Count' in header:
                    cell.fill = PatternFill(start_color='DEEBF7', end_color='DEEBF7', fill_type='solid')  # Light blue
                elif 'Average' in header:
                    cell.fill = PatternFill(start_color='FFF2CC', end_color='FFF2CC', fill_type='solid')  # Light yellow
            
            # Data rows
            for row_idx, (_, row) in enumerate(formatted_pivot.iterrows(), 5):
                for col_idx, value in enumerate(row, 1):
                    # Ensure value is a string and not a list or other type
                    if isinstance(value, (list, tuple)):
                        value = str(value) if value else ""
                    elif value is None:
                        value = ""
                    else:
                        value = str(value)
                    
                    cell = worksheet.cell(row=row_idx, column=col_idx, value=value)
                    
                    # Align month column to left, others to center
                    if col_idx == 1:  # Month column
                        cell.alignment = Alignment(horizontal='left', vertical='center')
                    else:
                        cell.alignment = Alignment(horizontal='center', vertical='center')
                    
                    # Add subtle alternating row colors
                    if row_idx % 2 == 0:
                        cell.fill = PatternFill(start_color='F2F2F2', end_color='F2F2F2', fill_type='solid')
            
            # Adjust column widths
            worksheet.column_dimensions['A'].width = 12  # Month column
            for col_idx in range(2, max_col + 1):
                if col_idx <= 26:
                    col_letter = chr(64 + col_idx)
                else:
                    # Handle columns beyond Z
                    first_letter = chr(64 + (col_idx - 1) // 26)
                    second_letter = chr(65 + (col_idx - 1) % 26)
                    col_letter = first_letter + second_letter
                
                worksheet.column_dimensions[col_letter].width = 15
            
            # Add borders to the data area
            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            
            for row in range(4, len(formatted_pivot) + 5):
                for col in range(1, max_col + 1):
                    worksheet.cell(row=row, column=col).border = thin_border
            
        except Exception as e:
            print(f"Error creating monthly pivot sheet: {e}")

        except Exception as e:
            print(f"Error creating summary sheet: {e}")


class ReportExporter:
    """Handle export functionality for reports"""
    
    def __init__(self):
        self.supported_formats = ['xlsx', 'csv']
    
    def get_export_filepath(self, parent=None, default_name="financial_report"):
        """
        Get filepath for export using file dialog
        
        Returns:
            tuple: (filepath, format) or (None, None) if cancelled
        """
        from PyQt5.QtWidgets import QFileDialog
        
        filter_string = "Excel files (*.xlsx);;CSV files (*.csv)"
        filepath, selected_filter = QFileDialog.getSaveFileName(
            parent,
            "Export Report",
            f"{default_name}_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
            filter_string
        )
        
        if filepath:
            # Determine format from selected filter
            if 'xlsx' in selected_filter:
                format_type = 'xlsx'
                if not filepath.endswith('.xlsx'):
                    filepath += '.xlsx'
            else:
                format_type = 'csv'
                if not filepath.endswith('.csv'):
                    filepath += '.csv'
            
            return filepath, format_type
        
        return None, None
    
    def export_csv(self, summary_data, filepath):
        """Export summary data to CSV"""
        try:
            df = summary_data['summary_table']
            df.to_csv(filepath)
            return True
        except Exception as e:
            print(f"Error exporting CSV: {e}")
            return False

    def _create_all_transactions_sheet(self, workbook, source_data, ui_filter_start_date=None, ui_filter_end_date=None):
        """Create a single sheet with ALL categorized transactions using the current display/format logic"""
        temp_files_to_cleanup = []
        try:
            if source_data is None or source_data.empty:
                print("No source data available for all transactions sheet")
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
            
            print(f"📊 Creating 'All Transactions' sheet with {len(categorized_data)} transactions from {categorized_data['My Cat'].nunique()} categories")
            
            # Create the sheet using the same logic as individual category data sheets
            self._create_all_transactions_data_sheet(workbook, categorized_data)
            
        except Exception as e:
            print(f"Error creating all transactions sheet: {e}")
            import traceback
            traceback.print_exc()
        
        return temp_files_to_cleanup
    
    def _create_all_transactions_data_sheet(self, workbook, categorized_data):
        """Create a sheet with ALL categorized transaction data using the same formatting as individual category sheets"""
        try:
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from datetime import datetime
            import pandas as pd
            
            # Create the sheet
            sheet = workbook.create_sheet("All Transactions")
            
            # Format data like the main table display (using the same logic as individual category sheets)
            formatted_data = self._format_data_for_display(categorized_data.copy())
            
            # Header
            sheet['A1'] = f'All Categorized Transactions'
            sheet['A1'].font = Font(size=14, bold=True)
            sheet['A1'].fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
            sheet['A1'].font = Font(size=14, bold=True, color='FFFFFF')
            
            # Merge header across relevant columns
            num_cols = len(formatted_data.columns)
            if num_cols > 1:
                # Calculate column letter properly for larger numbers
                if num_cols <= 26:
                    end_col = chr(64 + num_cols)
                else:
                    # For columns beyond Z (AA, AB, etc.)
                    end_col = chr(64 + (num_cols - 1) // 26) + chr(65 + (num_cols - 1) % 26)
                sheet.merge_cells(f'A1:{end_col}1')
            
            # Add column headers in row 3
            for col_idx, column_name in enumerate(formatted_data.columns, 1):
                cell = sheet.cell(row=3, column=col_idx, value=column_name)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color='D9E1F2', end_color='D9E1F2', fill_type='solid')
                cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Add data rows
            for row_idx, (_, row) in enumerate(formatted_data.iterrows(), 4):
                for col_idx, value in enumerate(row, 1):
                    column_name = formatted_data.columns[col_idx-1]
                    
                    # Format the value appropriately for display, but keep numbers as numbers for potential sorting
                    if pd.isna(value):
                        display_value = ""
                        cell_value = None
                    elif column_name in ['Amount', 'Debit', 'Credit'] and pd.api.types.is_numeric_dtype(type(value)):
                        # For numeric amounts, keep as number
                        cell_value = float(value) if not pd.isna(value) else 0.0
                        display_value = cell_value
                    else:
                        # For other columns, convert to string but keep original format
                        display_value = str(value) if value is not None else ""
                        cell_value = display_value
                    
                    cell = sheet.cell(row=row_idx, column=col_idx, value=cell_value)
                    
                    # Apply formatting based on column type
                    if column_name in ['Amount', 'Debit', 'Credit']:
                        # Right-align monetary values
                        cell.alignment = Alignment(horizontal='right', vertical='center')
                        # Apply number format if it's a number
                        if isinstance(cell_value, (int, float)):
                            cell.number_format = '#,##0.00'
                    elif column_name == 'Date':
                        # Center-align dates
                        cell.alignment = Alignment(horizontal='center', vertical='center')
                    elif column_name == 'My Cat':
                        # Center-align categories for better readability
                        cell.alignment = Alignment(horizontal='center', vertical='center')
                        # Add light background to category column for visual distinction
                        cell.fill = PatternFill(start_color='F0F8FF', end_color='F0F8FF', fill_type='solid')
                    else:
                        # Left-align text
                        cell.alignment = Alignment(horizontal='left', vertical='center')
                    
                    # Add border to all data cells
                    thin_border = Border(
                        left=Side(style='thin'),
                        right=Side(style='thin'),
                        top=Side(style='thin'),
                        bottom=Side(style='thin')
                    )
                    cell.border = thin_border
                    
                    # Alternate row shading for better readability
                    if row_idx % 2 == 0:
                        # Only apply row shading to non-category columns to preserve category highlighting
                        if column_name != 'My Cat':
                            cell.fill = PatternFill(start_color='F2F2F2', end_color='F2F2F2', fill_type='solid')
            
            # Auto-adjust column widths for better readability - AFTER all data and formatting is applied
            from openpyxl.utils import get_column_letter
            for col_idx, column_name in enumerate(formatted_data.columns, 1):
                column_letter = get_column_letter(col_idx)
                
                # Calculate max width needed for this column based on ACTUAL cell content (not DataFrame)
                max_length = len(str(column_name))  # Header length
                
                # Check actual cell values from the Excel sheet (after formatting is applied)
                for row_idx in range(3, sheet.max_row + 1):  # Start from row 3 (data rows)
                    cell = sheet.cell(row=row_idx, column=col_idx)
                    if cell.value is not None:
                        # Use the actual cell display value
                        if column_name == 'Date':
                            # For dates, use a representative format width instead of variable cell content
                            cell_display_length = len('01/01/2024')  # Representative dd/mm/yyyy format
                        else:
                            # For other columns, use actual cell content length
                            cell_display_length = len(str(cell.value))
                        
                        if cell_display_length > max_length:
                            max_length = cell_display_length
                
                # Set a reasonable width (with some padding)
                adjusted_width = min(max_length + 2, 50)  # Cap at 50 characters
                sheet.column_dimensions[column_letter].width = adjusted_width
                
                if column_name == 'Date':
                    print(f"   📅 Date column width set to {adjusted_width} (based on 'dd/mm/yyyy' format)")
                else:
                    print(f"   📏 Column '{column_name}' width set to {adjusted_width}")
            
            print(f"✅ Successfully created 'All Transactions' sheet with {len(formatted_data)} transactions")
            
        except Exception as e:
            print(f"Error creating all transactions data sheet: {e}")
            import traceback
            traceback.print_exc()
        
        return []
