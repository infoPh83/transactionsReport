"""
Financial Reports Module - Cleaned Version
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
        """
        Create a bar chart showing category spending amounts
        
        Args:
            summary_data (dict): Output from generate_category_summary
            parent_widget: Qt parent widget for the canvas
            
        Returns:
            FigureCanvas: Qt widget containing the chart
        """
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
        colors = plt.cm.viridis(range(len(categories)))
        bars = ax.bar(categories, amounts, color=colors)
        
        # Add value labels on bars
        for bar, amount in zip(bars, amounts):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + abs(height) * 0.01,
                   f'£{amount:,.0f}', ha='center', va='bottom', fontsize=8)
        
        ax.set_title(f'Spending by Category\n({summary_data["date_range"]})', 
                    fontsize=12, fontweight='bold', pad=20)
        ax.set_ylabel('Amount (£)')
        ax.set_xlabel('Category')
        
        # Rotate x-axis labels for better readability
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
        
        # Format y-axis to show currency
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'£{x:,.0f}'))
        
        fig.tight_layout()
        return canvas
    
    def _create_empty_chart(self, message, parent_widget=None):
        """Create an empty chart with a message"""
        if not MATPLOTLIB_AVAILABLE:
            return None
            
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
        """
        Export report data to Excel file with basic functionality only
        
        Args:
            summary_data (dict): Output from generate_category_summary
            filepath (str): Path to save Excel file
            monthly_pivot_data (pd.DataFrame): Monthly pivot table data
            source_data (pd.DataFrame): Original transaction data
            ui_filter_start_date (pd.Timestamp): Start date from UI filter  
            ui_filter_end_date (pd.Timestamp): End date from UI filter
            
        Returns:
            bool: Success status
        """
        try:
            # Simple export using pandas to Excel
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                # Summary sheet
                if not summary_data['summary_table'].empty:
                    summary_data['summary_table'].to_excel(writer, sheet_name='Category Summary', index=True)
                
                # Monthly pivot sheet (if provided)
                if monthly_pivot_data is not None and not monthly_pivot_data.empty:
                    # Basic formatting for monthly data
                    formatted_pivot = monthly_pivot_data.copy()
                    
                    # Ensure numeric columns are properly formatted
                    for col in formatted_pivot.columns:
                        if formatted_pivot[col].dtype in ['float64', 'int64']:
                            formatted_pivot[col] = formatted_pivot[col].round(2)
                    
                    formatted_pivot.to_excel(writer, sheet_name='Monthly Breakdown', index=False)
                
                # Overview sheet
                overview_data = {
                    'Metric': [
                        'Generated',
                        'Date Range', 
                        '',
                        'Total Transactions',
                        'Categorized Transactions', 
                        'Uncategorized Transactions',
                        '',
                        'Total Amount',
                        'Categorized Amount',
                        '',
                        'Number of Categories'
                    ],
                    'Value': [
                        datetime.now().strftime('%d/%m/%Y %H:%M'),
                        summary_data['date_range'],
                        '',
                        summary_data['total_transactions'],
                        summary_data['categorized_transactions'],
                        summary_data['uncategorized_count'], 
                        '',
                        f"£{summary_data['total_amount']:,.2f}",
                        f"£{summary_data['categorized_amount']:,.2f}",
                        '',
                        summary_data['categories_count']
                    ]
                }
                overview_df = pd.DataFrame(overview_data)
                overview_df.to_excel(writer, sheet_name='Overview', index=False)
                
                print(f"✅ Basic report exported to: {filepath}")
                return True
                
        except Exception as e:
            print(f"❌ Error exporting to Excel: {e}")
            return False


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
