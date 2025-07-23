#!/usr/bin/env python3
"""
Comprehensive test runner for Jarvis Home Assistant test suite.

This script runs all tests with appropriate security and isolation measures.
"""

import sys
import os
import subprocess
import time
import tempfile
import shutil
from pathlib import Path
import json


class TestRunner:
    """Comprehensive test runner with security and validation."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.tests_dir = Path(__file__).parent
        self.results = {
            "total_tests": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "errors": [],
            "security_checks": []
        }
    
    def validate_environment(self):
        """Validate test environment before running tests."""
        print("🔍 Validating test environment...")
        
        # Check Python version
        if sys.version_info < (3, 8):
            raise RuntimeError("Python 3.8+ is required for tests")
        
        # Check required dependencies
        required_packages = [
            'pytest', 'pytest-asyncio', 'websockets', 'mock', 'unittest'
        ]
        
        missing_packages = []
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
            except ImportError:
                missing_packages.append(package)
        
        if missing_packages:
            print(f"❌ Missing required packages: {', '.join(missing_packages)}")
            print("Install with: pip install " + " ".join(missing_packages))
            return False
        
        # Check project structure
        required_dirs = ['classes', 'ecosystem', 'skills', 'tests']
        for dir_name in required_dirs:
            if not (self.project_root / dir_name).exists():
                print(f"❌ Missing required directory: {dir_name}")
                return False
        
        print("✅ Environment validation passed")
        return True
    
    def run_security_checks(self):
        """Run security compliance checks."""
        print("🔒 Running security compliance checks...")
        
        security_issues = []
        
        # Check for hardcoded secrets in test files
        for test_file in self.tests_dir.glob("test_*.py"):
            content = test_file.read_text()
            
            # Check for suspicious patterns
            suspicious_patterns = [
                (r'sk-[A-Za-z0-9]{20,}', "Potential OpenAI API key"),
                (r'xoxb-[A-Za-z0-9\-]{20,}', "Potential Slack token"),
                (r'AIza[A-Za-z0-9_\-]{35}', "Potential Google API key"),
                (r'[a-zA-Z0-9._%+-]+@(?!example\.com|test\.com)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', "Potential real email")
            ]
            
            for pattern, description in suspicious_patterns:
                import re
                matches = re.findall(pattern, content)
                for match in matches:
                    if not any(marker in match.lower() for marker in ['test', 'mock', 'fake', 'example']):
                        security_issues.append(f"{test_file.name}: {description} - {match[:20]}...")
        
        # Check test ports don't conflict with production
        test_files_content = ""
        for test_file in self.tests_dir.glob("*.py"):
            test_files_content += test_file.read_text()
        
        if "8001" in test_files_content and "TEST_PORT" not in test_files_content:
            security_issues.append("Production port 8001 may be used in tests")
        
        self.results["security_checks"] = security_issues
        
        if security_issues:
            print("❌ Security issues found:")
            for issue in security_issues:
                print(f"  - {issue}")
            return False
        else:
            print("✅ Security checks passed")
            return True
    
    def run_unit_tests(self):
        """Run unit tests for core classes."""
        print("🧪 Running unit tests...")
        
        unit_test_files = [
            "test_classes_config.py",
            "test_classes_memory.py", 
            "test_classes_models_openai.py",
            "test_classes_skills_registry.py"
        ]
        
        return self._run_pytest_files(unit_test_files, "Unit tests")
    
    def run_integration_tests(self):
        """Run integration tests."""
        print("🔗 Running integration tests...")
        
        integration_test_files = [
            "test_skills_integration.py",
            "test_ecosystem_integration.py",
            "test_memory_integration.py"
        ]
        
        return self._run_pytest_files(integration_test_files, "Integration tests")
    
    def run_security_tests(self):
        """Run security compliance tests."""
        print("🛡️ Running security compliance tests...")
        
        security_test_files = [
            "test_security_compliance.py"
        ]
        
        return self._run_pytest_files(security_test_files, "Security tests")
    
    def _run_pytest_files(self, test_files, test_type):
        """Run pytest on specific test files."""
        success = True
        
        for test_file in test_files:
            test_path = self.tests_dir / test_file
            
            if not test_path.exists():
                print(f"⚠️  Test file not found: {test_file}")
                continue
            
            print(f"  Running {test_file}...")
            
            # Run pytest with appropriate options
            cmd = [
                sys.executable, "-m", "pytest",
                str(test_path),
                "-v",  # Verbose output
                "--tb=short",  # Short traceback format
                "--disable-warnings",  # Suppress warnings for cleaner output
                "--no-header",  # No pytest header
                "-q"  # Quiet mode
            ]
            
            try:
                result = subprocess.run(
                    cmd,
                    cwd=self.project_root,
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minute timeout per test file
                )
                
                if result.returncode == 0:
                    print(f"    ✅ {test_file} passed")
                else:
                    print(f"    ❌ {test_file} failed")
                    print(f"    Error output: {result.stderr[:200]}...")
                    self.results["errors"].append({
                        "file": test_file,
                        "error": result.stderr,
                        "stdout": result.stdout
                    })
                    success = False
                
                # Parse pytest output for statistics
                if "passed" in result.stdout:
                    import re
                    passed_match = re.search(r'(\d+) passed', result.stdout)
                    if passed_match:
                        self.results["passed"] += int(passed_match.group(1))
                
                if "failed" in result.stdout:
                    failed_match = re.search(r'(\d+) failed', result.stdout)
                    if failed_match:
                        self.results["failed"] += int(failed_match.group(1))
                
            except subprocess.TimeoutExpired:
                print(f"    ⏰ {test_file} timed out")
                self.results["errors"].append({
                    "file": test_file,
                    "error": "Test timed out after 5 minutes",
                    "stdout": ""
                })
                success = False
            
            except Exception as e:
                print(f"    💥 {test_file} error: {e}")
                self.results["errors"].append({
                    "file": test_file,
                    "error": str(e),
                    "stdout": ""
                })
                success = False
        
        print(f"✅ {test_type} completed" if success else f"❌ {test_type} had failures")
        return success
    
    def generate_report(self):
        """Generate comprehensive test report."""
        print("\n📊 Test Results Summary")
        print("=" * 50)
        print(f"Total Passed: {self.results['passed']}")
        print(f"Total Failed: {self.results['failed']}")
        print(f"Total Skipped: {self.results['skipped']}")
        
        if self.results["security_checks"]:
            print(f"\n🔒 Security Issues: {len(self.results['security_checks'])}")
            for issue in self.results["security_checks"]:
                print(f"  - {issue}")
        
        if self.results["errors"]:
            print(f"\n❌ Test Failures: {len(self.results['errors'])}")
            for error in self.results["errors"]:
                print(f"  - {error['file']}: {error['error'][:100]}...")
        
        # Save detailed report
        report_path = self.tests_dir / "test_report.json"
        with open(report_path, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\n📄 Detailed report saved to: {report_path}")
        
        return len(self.results["errors"]) == 0 and len(self.results["security_checks"]) == 0
    
    def run_all_tests(self):
        """Run complete test suite."""
        print("🚀 Starting Jarvis Home Assistant Test Suite")
        print("=" * 60)
        
        start_time = time.time()
        
        # Validation phase
        if not self.validate_environment():
            print("❌ Environment validation failed")
            return False
        
        # Security phase
        if not self.run_security_checks():
            print("❌ Security checks failed")
            return False
        
        # Test phases
        success = True
        success &= self.run_unit_tests()
        success &= self.run_integration_tests()
        success &= self.run_security_tests()
        
        # Report generation
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"\n⏱️  Total test time: {duration:.2f} seconds")
        
        final_success = self.generate_report()
        
        if final_success:
            print("\n🎉 All tests passed successfully!")
            print("🔒 Security compliance verified")
            print("✅ Test suite completed without errors")
        else:
            print("\n❌ Test suite completed with failures")
            print("📋 Check the detailed report for more information")
        
        return final_success


def main():
    """Main entry point."""
    runner = TestRunner()
    
    # Support command line arguments
    if len(sys.argv) > 1:
        test_type = sys.argv[1].lower()
        
        if test_type == "unit":
            success = runner.run_unit_tests()
        elif test_type == "integration":
            success = runner.run_integration_tests()
        elif test_type == "security":
            success = runner.run_security_tests()
        elif test_type == "validate":
            success = runner.validate_environment() and runner.run_security_checks()
        else:
            print(f"Unknown test type: {test_type}")
            print("Usage: python run_tests.py [unit|integration|security|validate]")
            sys.exit(1)
    else:
        # Run all tests
        success = runner.run_all_tests()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()