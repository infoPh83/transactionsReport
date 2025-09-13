#!/usr/bin/env python3
"""
Test QColor handling fix
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtCore import QCoreApplication
from PyQt5.QtGui import QColor

def test_qcolor_conversion():
    """Test the QColor to string conversion logic"""
    print("🧪 Testing QColor Conversion")
    print("=" * 40)
    
    # Create a QColor object (simulating what might be stored)
    test_color = QColor("#FF5733")
    print(f"✅ Created QColor: {test_color}")
    print(f"🔍 QColor.name(): {test_color.name()}")
    print(f"🔍 hasattr(test_color, 'name'): {hasattr(test_color, 'name')}")
    print(f"🔍 callable(test_color.name): {callable(getattr(test_color, 'name'))}")
    
    # Test the conversion logic
    if hasattr(test_color, 'name') and callable(getattr(test_color, 'name')):
        color_str = test_color.name()
        print(f"✅ Converted to string: {color_str}")
        print(f"🔍 Type: {type(color_str)}")
        
        # Test if this would work in matplotlib
        print(f"✅ Ready for matplotlib: {isinstance(color_str, str)}")
        
        return True
    else:
        print("❌ Conversion failed")
        return False

if __name__ == "__main__":
    # Need QCoreApplication for QColor to work
    app = QCoreApplication([])
    
    success = test_qcolor_conversion()
    print(f"\n🎯 Test {'PASSED' if success else 'FAILED'}")
