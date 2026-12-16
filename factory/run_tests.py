#!/usr/bin/env python3
"""
Simple test runner for the factory
"""

import sys
import os
import subprocess

def run_factory_tests():
    """Run all factory tests"""
    print("Running factory tests...")
    
    try:
        # Run pytest on the factory tests
        result = subprocess.run([
            sys.executable, "-m", "pytest", 
            "tests/", 
            "-v",
            "--tb=short"
        ], cwd=os.path.dirname(os.path.abspath(__file__)))
        
        if result.returncode == 0:
            print("All factory tests passed!")
        else:
            print("Some factory tests failed!")
            return False
            
    except Exception as e:
        print(f"Error running tests: {e}")
        return False
    
    return True

if __name__ == "__main__":
    run_factory_tests()