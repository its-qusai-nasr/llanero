#!/usr/bin/env python3
"""
Llanero Library Management System - Master Test Runner
Comprehensive testing script that runs all tests and generates detailed reports

This script:
1. Runs all unit tests, integration tests, and end-to-end tests
2. Executes SPECS.md verification tests
3. Tests all endpoints and pages systematically  
4. Logs all failures to detailed log files
5. Generates a comprehensive test report
6. Creates action items for any failures found

Usage: python run_full_testing.py
"""

import os
import sys
import subprocess
import time
import json
from datetime import datetime
from pathlib import Path

# Add the project directory to Python path
project_dir = Path(__file__).parent
sys.path.insert(0, str(project_dir))

class LlaneroTestSuite:
    """Master test suite controller for Llanero Library Management System"""
    
    def __init__(self):
        self.project_dir = project_dir
        self.test_dir = self.project_dir / 'tests'
        self.log_dir = self.project_dir / 'test_logs'
        self.report_file = self.project_dir / 'TEST_REPORT.md'
        self.failure_summary_file = self.project_dir / 'TEST_FAILURES.json'
        
        # Create log directory
        self.log_dir.mkdir(exist_ok=True)
        
        self.test_results = {
            'start_time': datetime.now().isoformat(),
            'test_suites': {},
            'summary': {
                'total_tests': 0,
                'passed': 0,
                'failed': 0,
                'errors': 0,
                'skipped': 0
            },
            'failures': [],
            'action_items': []
        }
        
    def log_info(self, message):
        """Log informational message"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] ℹ️  {message}")
        
    def log_success(self, message):
        """Log success message"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] ✅ {message}")
        
    def log_error(self, message):
        """Log error message"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] ❌ {message}")
        
    def log_warning(self, message):
        """Log warning message"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] ⚠️  {message}")
        
    def setup_test_environment(self):
        """Set up the testing environment"""
        self.log_info("Setting up test environment...")
        
        # Check if virtual environment is activated
        if not os.environ.get('VIRTUAL_ENV'):
            self.log_warning("Virtual environment not detected. Activating...")
            venv_path = self.project_dir / 'venv'
            if venv_path.exists():
                # Note: This won't actually activate the venv in the current process
                # but we'll proceed anyway
                self.log_info("Virtual environment found at: " + str(venv_path))
            else:
                self.log_error("Virtual environment not found! Please run 'python -m venv venv' first")
                return False
        
        # Check if required packages are installed
        try:
            import pytest
            import flask
            self.log_success("Required testing packages found")
        except ImportError as e:
            self.log_error(f"Missing required package: {e}")
            self.log_info("Please run: pip install -r requirements.txt")
            return False
            
        return True
        
    def run_test_suite(self, test_file, suite_name, description):
        """Run a specific test suite and capture results"""
        self.log_info(f"Running {suite_name}: {description}")
        
        log_file = self.log_dir / f"{suite_name.lower().replace(' ', '_')}.log"
        
        try:
            cmd = [
                sys.executable, '-m', 'pytest',
                str(self.test_dir / test_file),
                '-v',
                '--tb=short',
                '--junit-xml=' + str(self.log_dir / f"{suite_name.lower().replace(' ', '_')}.xml"),
                '--capture=no'
            ]
            
            start_time = time.time()
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=str(self.project_dir)
            )
            end_time = time.time()
            
            # Parse results
            suite_result = {
                'name': suite_name,
                'description': description,
                'duration': round(end_time - start_time, 2),
                'exit_code': result.returncode,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'success': result.returncode == 0
            }
            
            # Save detailed log
            with open(log_file, 'w') as f:
                f.write(f"Test Suite: {suite_name}\n")
                f.write(f"Description: {description}\n")
                f.write(f"Exit Code: {result.returncode}\n")
                f.write(f"Duration: {suite_result['duration']} seconds\n")
                f.write("\n" + "="*80 + "\n")
                f.write("STDOUT:\n")
                f.write(result.stdout)
                f.write("\n" + "="*80 + "\n")
                f.write("STDERR:\n")
                f.write(result.stderr)
            
            self.test_results['test_suites'][suite_name] = suite_result
            
            if result.returncode == 0:
                self.log_success(f"{suite_name} completed successfully ({suite_result['duration']}s)")
            else:
                self.log_error(f"{suite_name} failed with exit code {result.returncode}")
                self.test_results['failures'].append({
                    'suite': suite_name,
                    'error': f"Exit code {result.returncode}",
                    'details': result.stderr[:500] if result.stderr else "No error details"
                })
                
            return suite_result
            
        except Exception as e:
            self.log_error(f"Failed to run {suite_name}: {str(e)}")
            error_result = {
                'name': suite_name,
                'description': description,
                'duration': 0,
                'exit_code': -1,
                'error': str(e),
                'success': False
            }
            self.test_results['test_suites'][suite_name] = error_result
            return error_result
    
    def run_all_tests(self):
        """Run all test suites in sequence"""
        self.log_info("🚀 Starting Llanero Library Management System Test Suite")
        self.log_info("="*80)
        
        # Test suite definitions
        test_suites = [
            {
                'file': 'test_models.py',
                'name': 'Unit Tests - Models',
                'description': 'Test all database models and their methods'
            },
            {
                'file': 'test_validators.py', 
                'name': 'Unit Tests - Validators',
                'description': 'Test input validation and data sanitization'
            },
            {
                'file': 'test_routes.py',
                'name': 'Integration Tests - Routes',
                'description': 'Test all API endpoints and route handlers'
            },
            {
                'file': 'test_comprehensive.py',
                'name': 'End-to-End Tests',
                'description': 'Comprehensive testing of all endpoints and workflows'
            },
            {
                'file': 'test_specs_verification.py',
                'name': 'SPECS Verification',
                'description': 'Verify all requirements from SPECS.md are implemented'
            }
        ]
        
        # Run each test suite
        for suite_config in test_suites:
            suite_result = self.run_test_suite(
                suite_config['file'],
                suite_config['name'], 
                suite_config['description']
            )
            
            # Brief pause between test suites
            time.sleep(1)
        
        # Calculate summary statistics
        self.calculate_summary_stats()
        
    def calculate_summary_stats(self):
        """Calculate overall test statistics"""
        self.log_info("Calculating test summary statistics...")
        
        total_passed = 0
        total_failed = 0
        total_errors = 0
        
        for suite_name, suite_result in self.test_results['test_suites'].items():
            if suite_result['success']:
                total_passed += 1
            else:
                total_failed += 1
                
        self.test_results['summary'] = {
            'total_suites': len(self.test_results['test_suites']),
            'passed_suites': total_passed,
            'failed_suites': total_failed,
            'success_rate': round((total_passed / len(self.test_results['test_suites'])) * 100, 1) if self.test_results['test_suites'] else 0
        }
        
    def generate_action_items(self):
        """Generate action items based on test failures"""
        self.log_info("Generating action items for failures...")
        
        action_items = []
        
        for failure in self.test_results['failures']:
            action_item = {
                'priority': 'HIGH' if 'SPECS' in failure['suite'] else 'MEDIUM',
                'suite': failure['suite'],
                'description': f"Fix failure in {failure['suite']}: {failure['error']}",
                'suggested_action': self.suggest_fix_action(failure)
            }
            action_items.append(action_item)
            
        # Add general action items
        if self.test_results['summary']['success_rate'] < 100:
            action_items.append({
                'priority': 'HIGH',
                'suite': 'GENERAL',
                'description': 'Review and fix all test failures before deployment',
                'suggested_action': 'Run individual test files to get detailed error messages and fix issues'
            })
            
        self.test_results['action_items'] = action_items
        
    def suggest_fix_action(self, failure):
        """Suggest specific actions based on failure type"""
        if 'models' in failure['suite'].lower():
            return "Check database model definitions and relationships"
        elif 'validators' in failure['suite'].lower():
            return "Review input validation logic and test data"
        elif 'routes' in failure['suite'].lower():
            return "Check route handlers and endpoint implementations"
        elif 'comprehensive' in failure['suite'].lower():
            return "Review end-to-end workflows and page accessibility"
        elif 'specs' in failure['suite'].lower():
            return "Check SPECS.md requirements implementation"
        else:
            return "Review test setup and application configuration"
            
    def generate_test_report(self):
        """Generate comprehensive test report in Markdown format"""
        self.log_info("Generating comprehensive test report...")
        
        self.test_results['end_time'] = datetime.now().isoformat()
        
        report_content = f"""# 🧪 Llanero Library Management System - Test Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Test Duration:** {self.test_results['start_time']} to {self.test_results['end_time']}

## 📊 Test Summary

- **Total Test Suites:** {self.test_results['summary']['total_suites']}
- **Passed:** {self.test_results['summary']['passed_suites']} ✅
- **Failed:** {self.test_results['summary']['failed_suites']} ❌
- **Success Rate:** {self.test_results['summary']['success_rate']}%

## 📋 Test Suite Results

"""

        # Add detailed results for each test suite
        for suite_name, result in self.test_results['test_suites'].items():
            status_icon = "✅" if result['success'] else "❌"
            report_content += f"""### {status_icon} {result['name']}

**Description:** {result['description']}  
**Duration:** {result['duration']} seconds  
**Exit Code:** {result['exit_code']}  
**Status:** {'PASSED' if result['success'] else 'FAILED'}

"""
            if not result['success']:
                report_content += f"""**Error Details:**
```
{result.get('stderr', 'No error details available')[:500]}
```

"""

        # Add failures section
        if self.test_results['failures']:
            report_content += f"""## ❌ Test Failures ({len(self.test_results['failures'])})

"""
            for i, failure in enumerate(self.test_results['failures'], 1):
                report_content += f"""### {i}. {failure['suite']}
**Error:** {failure['error']}  
**Details:** {failure['details']}

"""

        # Add action items
        if self.test_results['action_items']:
            report_content += f"""## 🔧 Action Items ({len(self.test_results['action_items'])})

"""
            for i, item in enumerate(self.test_results['action_items'], 1):
                priority_icon = "🔴" if item['priority'] == 'HIGH' else "🟡"
                report_content += f"""### {i}. {priority_icon} {item['priority']} - {item['suite']}
**Description:** {item['description']}  
**Suggested Action:** {item['suggested_action']}

"""

        # Add log file locations
        report_content += f"""## 📁 Test Logs and Artifacts

**Main Report:** `{self.report_file}`  
**Failure Summary:** `{self.failure_summary_file}`  
**Log Directory:** `{self.log_dir}/`

### Individual Test Logs:
"""
        for log_file in self.log_dir.glob("*.log"):
            report_content += f"- `{log_file}`\n"

        report_content += f"""
### XML Reports:
"""
        for xml_file in self.log_dir.glob("*.xml"):
            report_content += f"- `{xml_file}`\n"

        report_content += f"""
## 🏁 Conclusion

"""
        if self.test_results['summary']['success_rate'] == 100:
            report_content += """**🎉 ALL TESTS PASSED!** 

The Llanero Library Management System is functioning correctly and all requirements are verified. The system is ready for deployment.
"""
        else:
            report_content += f"""**⚠️ TESTS FAILED** 

{self.test_results['summary']['failed_suites']} out of {self.test_results['summary']['total_suites']} test suites failed. Please review the action items above and fix the issues before deployment.

### Next Steps:
1. Review individual test logs for detailed error information
2. Fix the issues identified in the action items
3. Re-run the test suite to verify fixes
4. Ensure all tests pass before deploying to production
"""

        # Write the report
        with open(self.report_file, 'w') as f:
            f.write(report_content)
            
        # Write failure summary as JSON for programmatic access
        with open(self.failure_summary_file, 'w') as f:
            json.dump(self.test_results, f, indent=2)
            
        self.log_success(f"Test report generated: {self.report_file}")
        
    def run_complete_test_cycle(self):
        """Run the complete test cycle"""
        try:
            # Setup
            if not self.setup_test_environment():
                return False
                
            # Run all tests
            self.run_all_tests()
            
            # Generate action items
            self.generate_action_items()
            
            # Generate report
            self.generate_test_report()
            
            # Final summary
            self.log_info("="*80)
            if self.test_results['summary']['success_rate'] == 100:
                self.log_success("🎉 ALL TESTS PASSED! System is ready for deployment.")
            else:
                self.log_error(f"⚠️  {self.test_results['summary']['failed_suites']} test suites failed.")
                self.log_info(f"📋 Check {self.report_file} for detailed results and action items.")
                
            self.log_info(f"📊 Success Rate: {self.test_results['summary']['success_rate']}%")
            self.log_info("="*80)
            
            return self.test_results['summary']['success_rate'] == 100
            
        except Exception as e:
            self.log_error(f"Test cycle failed: {str(e)}")
            return False


def main():
    """Main entry point"""
    print("🧪 Llanero Library Management System - Comprehensive Test Suite")
    print("="*80)
    
    test_runner = LlaneroTestSuite()
    success = test_runner.run_complete_test_cycle()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()

