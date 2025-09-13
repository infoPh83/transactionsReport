import openpyxl
from utils.reports import ReportExporter

# Test coordinate access
wb = openpyxl.Workbook()
ws = wb.active
ws['A2'] = 'Test'
ws['B2'] = '01/2024'

exporter = ReportExporter()

try:
    print('Testing coordinate access...')
    col_letter = exporter._get_column_letter(2)
    print(f'Column 2 -> {col_letter}')
    
    cell_ref = f'{col_letter}2'
    print(f'Cell reference: {cell_ref}')
    
    value = ws[cell_ref].value
    print(f'Cell value: {value}')
    print('No coordinate error!')
    
except Exception as e:
    print(f'Error: {e}')
    print(f'Error type: {type(e).__name__}')
