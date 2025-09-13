import pandas as pd
from PyQt5.QtGui import QPixmap, QPainter, QColor, QBrush
from PyQt5.QtCore import Qt
from io import BytesIO

def generate_timeline_progress_bar(df, width_pixels=800, height_pixels=60):
    """
    Generate a simple progress bar showing categorization progress.
    Each transaction occupies the same space, colored left to right.
    
    Args:
        df (pd.DataFrame): DataFrame with 'My Cat' column
        width_pixels (int): Width of the generated image in pixels
        height_pixels (int): Height of the generated image in pixels
    
    Returns:
        QPixmap: Progress bar as QPixmap object
    """
    if df is None or df.empty:
        return create_empty_progress_bar(width_pixels, height_pixels)
    
    # Ensure we have the required column
    if 'My Cat' not in df.columns:
        return create_empty_progress_bar(width_pixels, height_pixels)
    
    # Calculate progress percentage
    total_transactions = len(df)
    categorized_mask = ~((df['My Cat'].isna()) | (df['My Cat'] == ''))
    categorized_count = categorized_mask.sum()
    progress_percentage = (categorized_count / total_transactions) if total_transactions > 0 else 0
    
    # Create QPixmap and painter
    pixmap = QPixmap(width_pixels, height_pixels)
    pixmap.fill(QColor(255, 255, 255))  # White background
    
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    
    # Define colors
    bg_color = QColor(240, 240, 240)  # Light gray background
    progress_color = QColor(68, 170, 68)  # Green progress
    border_color = QColor(200, 200, 200)  # Light gray border
    
    # Calculate bar dimensions (with some padding)
    padding = 4
    bar_x = padding
    bar_y = padding
    bar_width = width_pixels - (2 * padding)
    bar_height = height_pixels - (2 * padding)
    
    # Draw background bar
    painter.setBrush(QBrush(bg_color))
    painter.setPen(border_color)
    painter.drawRect(bar_x, bar_y, bar_width, bar_height)
    
    # Draw progress bar
    if progress_percentage > 0:
        progress_width = int(bar_width * progress_percentage)
        painter.setBrush(QBrush(progress_color))
        painter.setPen(Qt.NoPen)
        painter.drawRect(bar_x, bar_y, progress_width, bar_height)
    
    painter.end()
    return pixmap

def create_empty_progress_bar(width_pixels, height_pixels):
    """Create an empty progress bar when no data is available."""
    # Create QPixmap and painter
    pixmap = QPixmap(width_pixels, height_pixels)
    pixmap.fill(QColor(255, 255, 255))  # White background
    
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    
    # Define colors
    bg_color = QColor(240, 240, 240)  # Light gray background
    border_color = QColor(200, 200, 200)  # Light gray border
    
    # Calculate bar dimensions (with some padding)
    padding = 4
    bar_x = padding
    bar_y = padding
    bar_width = width_pixels - (2 * padding)
    bar_height = height_pixels - (2 * padding)
    
    # Draw empty background bar
    painter.setBrush(QBrush(bg_color))
    painter.setPen(border_color)
    painter.drawRect(bar_x, bar_y, bar_width, bar_height)
    
    painter.end()
    return pixmap
