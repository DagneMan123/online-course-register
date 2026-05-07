#!/usr/bin/env python
"""
Install Export Dependencies for EduFlow
Installs openpyxl and reportlab for Excel and PDF export functionality
"""

import subprocess
import sys

def install_package(package_name):
    """Install a package using pip"""
    try:
        print(f"Installing {package_name}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package_name])
        print(f"✅ {package_name} installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install {package_name}: {e}")
        return False

def main():
    print("=" * 60)
    print("EduFlow Export Dependencies Installer")
    print("=" * 60)
    print()
    
    packages = [
        ("openpyxl>=3.1.0", "Excel export functionality"),
        ("reportlab>=4.0.0", "PDF export functionality")
    ]
    
    success_count = 0
    
    for package, description in packages:
        print(f"\n📦 Installing {package}")
        print(f"   Purpose: {description}")
        if install_package(package):
            success_count += 1
    
    print()
    print("=" * 60)
    if success_count == len(packages):
        print("✅ All dependencies installed successfully!")
        print()
        print("You can now use the PDF and Excel export buttons")
        print("on the instructor dashboard.")
    else:
        print(f"⚠️  {len(packages) - success_count} package(s) failed to install.")
        print()
        print("Try installing manually:")
        print("  pip install openpyxl reportlab")
    print("=" * 60)

if __name__ == "__main__":
    main()
