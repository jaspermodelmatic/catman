import unittest
import sys
import os

# Ensure project root is on path when running from test/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_game import TestCatPacman

def run_tests():
    # Create a test suite
    suite = unittest.TestSuite()
    
    # Add test cases
    suite.addTests(unittest.TestLoader().loadTestsFromTestCase(TestCatPacman))
    
    # Create a test runner that outputs detailed results
    runner = unittest.TextTestRunner(verbosity=2)
    
    print("\nStarting Cat Pacman Game Tests...")
    print("-" * 50)
    
    # Run the unit tests
    result = runner.run(suite)
    
    print("\nUnit Test Summary:")
    print("-" * 50)
    print(f"Tests Run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    
    # Print any failures in detail
    if result.failures:
        print("\nTest Failures:")
        print("-" * 50)
        for failure in result.failures:
            print(f"\nTest: {failure[0]}")
            print(f"Error: {failure[1]}")
    
    # Print any errors in detail
    if result.errors:
        print("\nTest Errors:")
        print("-" * 50)
        for error in result.errors:
            print(f"\nTest: {error[0]}")
            print(f"Error: {error[1]}")
    
    # Return 0 if all tests passed, 1 otherwise
    return 0 if result.wasSuccessful() else 1

if __name__ == "__main__":
    sys.exit(run_tests())
