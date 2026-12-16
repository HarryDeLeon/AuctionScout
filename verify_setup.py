#!/usr/bin/env python3
"""
Verification script to ensure all project components are properly set up
"""

import os
import sys
from pathlib import Path

def check_directory_structure():
    """Check that all required directories exist"""
    
    required_dirs = [
        'backend',
        'backend/app',
        'backend/app/adapters',
        'backend/app/api',
        'backend/app/imports',
        'backend/app/research',
        'backend/app/research/sources',
        'backend/app/services',
        'backend/tests',
        'backend/tests/fixtures',
        'backend/tests/fixtures/html',
        'frontend',
        'frontend/src',
        'frontend/src/components',
        'factory',
        'factory/bin',
        'factory/jobs',
        'factory/utils',
        'factory/tests',
        'docs'
    ]
    
    print("Checking directory structure...")
    all_good = True
    
    for dir_path in required_dirs:
        full_path = Path(dir_path)
        if not full_path.exists():
            print(f"❌ Missing directory: {dir_path}")
            all_good = False
        else:
            print(f"✅ Directory exists: {dir_path}")
    
    return all_good

def check_required_files():
    """Check that required files exist"""
    
    required_files = [
        'backend/main.py',
        'backend/app/api/router.py',
        'backend/app/api/endpoints.py',
        'backend/app/models/auction.py',
        'backend/requirements.txt',
        'backend/setup.py',
        'factory/main.py',
        'factory/config.py',
        'factory/requirements.txt',
        'docs/project_structure.md'
    ]
    
    print("\nChecking required files...")
    all_good = True
    
    for file_path in required_files:
        full_path = Path(file_path)
        if not full_path.exists():
            print(f"❌ Missing file: {file_path}")
            all_good = False
        else:
            print(f"✅ File exists: {file_path}")
    
    return all_good

def check_file_content():
    """Check that key files have expected content"""
    
    print("\nChecking key file contents...")
    
    # Check main.py has basic structure
    try:
        with open('backend/main.py', 'r') as f:
            content = f.read()
            if 'FastAPI' not in content or 'app.include_router' not in content:
                print("❌ Backend main.py doesn't have expected content")
                return False
            else:
                print("✅ Backend main.py has expected content")
    except Exception as e:
        print(f"❌ Error reading backend main.py: {e}")
        return False
    
    # Check factory config
    try:
        with open('factory/config.py', 'r') as f:
            content = f.read()
            if 'FactoryConfig' not in content or 'DATABASE_URL' not in content:
                print("❌ Factory config doesn't have expected content")
                return False
            else:
                print("✅ Factory config has expected content")
    except Exception as e:
        print(f"❌ Error reading factory config: {e}")
        return False
    
    return True

def main():
    """Run all verification checks"""
    
    print("=== Auction Scout Project Verification ===\n")
    
    success = True
    success &= check_directory_structure()
    success &= check_required_files()
    success &= check_file_content()
    
    print("\n" + "="*50)
    if success:
        print("🎉 All verifications passed! Project structure is complete.")
        print("The Auction Scout project is ready for development.")
    else:
        print("❌ Some verification checks failed. Please review the errors above.")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())