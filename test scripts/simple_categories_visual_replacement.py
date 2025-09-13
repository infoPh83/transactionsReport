"""
COMPLETELY FRESH Categories Visual Creation - Simple and Clean

This replaces all the complex logic with the straightforward approach:
- Sequential row allocation 
- Clear separation of data rows and chart rows
- No overlaps, no complex positioning logic
"""

def create_simple_categories_visual(self, workbook, categorized_data, all_categories, complete_date_range):
    """
    Create Categories Visual sheet with SIMPLE SEQUENTIAL LOGIC
    """
    try:
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        import pandas as pd
        
        print(f"🎯 Creating Categories Visual with SIMPLE LOGIC for {len(all_categories)} categories")
        
        # Create the sheet
        if "Categories Visual" in workbook.sheetnames:
            workbook.remove(workbook["Categories Visual"])
        sheet = workbook.create_sheet("Categories Visual")
        
        # Header (row 1)
        sheet['A1'] = 'Categories Visual Overview'
        sheet['A1'].font = Font(size=14, bold=True, color='FFFFFF')
        sheet['A1'].fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        
        # Create month headers
        month_headers = []
        if complete_date_range:
            for period in complete_date_range:
                month_str = period.strftime('%m/%Y')
                month_headers.append(month_str)
        
        # Column headers (row 3)
        sheet['A3'] = 'Category'
        sheet['B3'] = 'Avg/Month'
        
        # Add month headers starting from column C
        for col_idx, month_header in enumerate(month_headers, start=3):
            col_letter = get_column_letter(col_idx)
            sheet[f'{col_letter}3'] = month_header
        
        # Apply header formatting
        for col_idx in range(1, len(month_headers) + 3):
            col_letter = get_column_letter(col_idx)
            cell = sheet[f'{col_letter}3']
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color='D9E1F2', end_color='D9E1F2', fill_type='solid')
            cell.alignment = Alignment(horizontal='center')
        
        # Merge header across all columns
        if month_headers:
            end_col_letter = get_column_letter(len(month_headers) + 2)
            sheet.merge_cells(f'A1:{end_col_letter}1')
        
        # SIMPLE SEQUENTIAL PROCESSING
        current_row = 5  # Start after headers
        
        for category_name in all_categories:
            # Filter data for this category
            category_data = categorized_data[categorized_data['My Cat'] == category_name].copy()
            
            if category_data.empty:
                print(f"⚠️ No data for category '{category_name}' - skipping")
                continue
            
            # Calculate monthly totals
            category_data_copy = category_data.copy()
            try:
                category_data_copy['date'] = pd.to_datetime(category_data_copy['Date'], format='%d/%m/%Y')
            except ValueError:
                try:
                    category_data_copy['date'] = pd.to_datetime(category_data_copy['Date'])
                except:
                    print(f"⚠️ Could not parse dates for {category_name}")
                    continue
                    
            category_data_copy['month'] = category_data_copy['date'].dt.to_period('M')
            monthly_totals = category_data_copy.groupby('month')['Amount'].sum()
            
            # SIMPLE CHART NEED DETERMINATION
            has_positive = any(amount > 0 for amount in monthly_totals.values if not pd.isna(amount))
            has_negative = any(amount < 0 for amount in monthly_totals.values if not pd.isna(amount))
            
            # SIMPLE ROW ALLOCATION
            if has_positive and has_negative:
                # 2 charts: 6 rows
                data_row = current_row + 2
                upper_chart_row = current_row  
                lower_chart_row = current_row + 4
                next_row = current_row + 6
                chart_info = f"2 charts (rows {upper_chart_row}, {data_row}, {lower_chart_row})"
                
            elif has_positive:
                # 1 positive chart: 4 rows
                data_row = current_row + 2
                upper_chart_row = current_row
                lower_chart_row = None
                next_row = current_row + 4
                chart_info = f"1 positive chart (rows {upper_chart_row}, {data_row})"
                
            elif has_negative:
                # 1 negative chart: 4 rows
                data_row = current_row
                upper_chart_row = None
                lower_chart_row = current_row + 2
                next_row = current_row + 4
                chart_info = f"1 negative chart (rows {data_row}, {lower_chart_row})"
                
            else:
                # No charts: 2 rows
                data_row = current_row
                upper_chart_row = None
                lower_chart_row = None
                next_row = current_row + 2
                chart_info = "no charts"
            
            print(f"   📊 {category_name}: {chart_info}")
            
            # CREATE DATA ROW
            sheet[f'A{data_row}'] = category_name
            sheet[f'A{data_row}'].font = Font(bold=True)
            
            # Calculate and add average
            total_amount = monthly_totals.sum() if not monthly_totals.empty else 0
            num_months = len(month_headers) if month_headers else 1
            average_monthly = total_amount / num_months
            
            sheet[f'B{data_row}'] = average_monthly
            sheet[f'B{data_row}'].number_format = '[$£-809]#,##0.00'
            sheet[f'B{data_row}'].alignment = Alignment(horizontal='center')
            
            # Add monthly data
            for col_idx, month_header in enumerate(month_headers, start=3):
                col_letter = get_column_letter(col_idx)
                
                try:
                    month_period = pd.Period(month_header, freq='M')
                    value = monthly_totals.get(month_period, 0)
                    sheet[f'{col_letter}{data_row}'] = value
                except:
                    sheet[f'{col_letter}{data_row}'] = 0
                
                # Formatting
                sheet[f'{col_letter}{data_row}'].alignment = Alignment(horizontal='center')
                sheet[f'{col_letter}{data_row}'].number_format = '[$£-809]#,##0.00'
                
                # Borders
                thin_border = Border(
                    left=Side(style='thin'), right=Side(style='thin'),
                    top=Side(style='thin'), bottom=Side(style='thin')
                )
                sheet[f'{col_letter}{data_row}'].border = thin_border
            
            # Add border to columns A and B
            thin_border = Border(
                left=Side(style='thin'), right=Side(style='thin'),
                top=Side(style='thin'), bottom=Side(style='thin')
            )
            sheet[f'A{data_row}'].border = thin_border
            sheet[f'B{data_row}'].border = thin_border
            
            # CREATE CHART LABELS (no actual charts for now - just labels to verify positioning)
            if upper_chart_row:
                sheet[f'A{upper_chart_row}'] = f"{category_name} - OUT"
                sheet[f'A{upper_chart_row}'].font = Font(italic=True, color='666666')
            
            if lower_chart_row:
                sheet[f'A{lower_chart_row}'] = f"{category_name} - IN"
                sheet[f'A{lower_chart_row}'].font = Font(italic=True, color='666666')
            
            # MOVE TO NEXT CATEGORY
            current_row = next_row
        
        # AUTO-WIDTH FOR COLUMNS A AND B
        # Column A width
        max_a_width = len('Category')
        for row_num in range(1, sheet.max_row + 1):
            cell_value = sheet[f'A{row_num}'].value
            if cell_value:
                max_a_width = max(max_a_width, len(str(cell_value)))
        sheet.column_dimensions['A'].width = min(max_a_width + 2, 30)
        
        # Column B width  
        max_b_width = len('Avg/Month')
        for row_num in range(1, sheet.max_row + 1):
            cell_value = sheet[f'B{row_num}'].value
            if cell_value and isinstance(cell_value, (int, float)):
                formatted_value = f"£{cell_value:,.2f}"
                max_b_width = max(max_b_width, len(formatted_value))
        sheet.column_dimensions['B'].width = min(max_b_width + 2, 15)
        
        print(f"✅ SIMPLE Categories Visual created with {len(all_categories)} categories")
        print(f"   Auto-width: Column A = {sheet.column_dimensions['A'].width}, Column B = {sheet.column_dimensions['B'].width}")
        
    except Exception as e:
        print(f"❌ Error in simple Categories Visual creation: {e}")
        import traceback
        traceback.print_exc()


# This function would replace the complex _create_categories_visual_direct_from_source
# To use it, you would call it instead of the existing function
