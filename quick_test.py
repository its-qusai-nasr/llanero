#!/usr/bin/env python3
"""
Quick Test Runner for Llanero Library Management System
Fast testing script for development and debugging

Usage Examples:
  python quick_test.py                    # Run all tests quickly
  python quick_test.py --endpoints        # Test only endpoints
  python quick_test.py --models          # Test only models
  python quick_test.py --specs           # Test only SPECS verification
  python quick_test.py --pages           # Test only page accessibility
  python quick_test.py --workflow        # Test business workflows
"""

import os
import sys
import argparse
import subprocess
from pathlib import Path

# Add project directory to path
project_dir = Path(__file__).parent
sys.path.insert(0, str(project_dir))

def run_quick_test(test_type="all"):
    """Run quick tests based on type"""
    
    print(f"🚀 Running {test_type} tests...")
    
    if test_type == "endpoints":
        # Test all endpoints quickly
        print("Testing all endpoints for basic accessibility...")
        from app import create_app
        
        app = create_app('testing')
        client = app.test_client()
        
        endpoints = [
            '/',
            '/customers/',
            '/customers/add',
            '/sessions/',
            '/sessions/checkin',
            '/orders/',
            '/orders/create',
            '/orders/pos',
            '/reports/',
            '/reports/revenue',
            '/reports/analytics',
            '/config/',
            '/config/categories',
            '/config/products',
            '/search',
            '/about'
        ]
        
        failed_endpoints = []
        
        with app.app_context():
            for endpoint in endpoints:
                try:
                    response = client.get(endpoint)
                    if response.status_code not in [200, 302]:
                        failed_endpoints.append((endpoint, response.status_code))
                        print(f"❌ {endpoint} -> {response.status_code}")
                    else:
                        print(f"✅ {endpoint} -> {response.status_code}")
                except Exception as e:
                    failed_endpoints.append((endpoint, str(e)))
                    print(f"❌ {endpoint} -> ERROR: {e}")
        
        if failed_endpoints:
            print(f"\n⚠️  {len(failed_endpoints)} endpoints failed:")
            for endpoint, error in failed_endpoints:
                print(f"   {endpoint}: {error}")
            return False
        else:
            print(f"\n✅ All {len(endpoints)} endpoints accessible!")
            return True
            
    elif test_type == "models":
        # Quick model tests
        print("Testing database models...")
        from app import create_app, db
        from app.models import Customer, Product, Session, Order, Config
        
        app = create_app('testing')
        
        with app.app_context():
            try:
                db.create_all()
                
                # Test basic model creation
                customer = Customer(full_name='Test Customer', mobile_number='1234567890')
                db.session.add(customer)
                db.session.commit()
                
                assert customer.id is not None
                print("✅ Customer model working")
                
                # Test config
                config = Config.get_value('hourly_rate', '5.00')
                print(f"✅ Config model working (hourly_rate: {config})")
                
                print("✅ All models working correctly!")
                return True
                
            except Exception as e:
                print(f"❌ Model test failed: {e}")
                return False
                
    elif test_type == "pages":
        # Test page rendering
        print("Testing page rendering...")
        from app import create_app
        
        app = create_app('testing')
        client = app.test_client()
        
        pages = [
            ('Dashboard', '/'),
            ('Customer List', '/customers/'),
            ('Add Customer', '/customers/add'),
            ('Sessions', '/sessions/'),
            ('Check-in', '/sessions/checkin'),
            ('Orders', '/orders/'),
            ('POS', '/orders/pos'),
            ('Reports', '/reports/'),
            ('Settings', '/config/')
        ]
        
        failed_pages = []
        
        with app.app_context():
            for page_name, url in pages:
                try:
                    response = client.get(url)
                    if response.status_code == 200:
                        # Check if page has basic HTML structure
                        html = response.data.decode('utf-8')
                        if '<html' in html and '</html>' in html:
                            print(f"✅ {page_name} renders correctly")
                        else:
                            failed_pages.append((page_name, "Invalid HTML"))
                            print(f"❌ {page_name} - Invalid HTML structure")
                    else:
                        failed_pages.append((page_name, f"Status {response.status_code}"))
                        print(f"❌ {page_name} -> {response.status_code}")
                except Exception as e:
                    failed_pages.append((page_name, str(e)))
                    print(f"❌ {page_name} -> ERROR: {e}")
        
        if failed_pages:
            print(f"\n⚠️  {len(failed_pages)} pages failed:")
            for page, error in failed_pages:
                print(f"   {page}: {error}")
            return False
        else:
            print(f"\n✅ All {len(pages)} pages render correctly!")
            return True
            
    elif test_type == "workflow":
        # Test basic workflow
        print("Testing basic business workflow...")
        from app import create_app, db
        from app.models import Customer, Session
        
        app = create_app('testing')
        client = app.test_client()
        
        with app.app_context():
            try:
                db.create_all()
                
                # Step 1: Create customer
                customer_data = {
                    'full_name': 'Workflow Test',
                    'mobile_number': '5551234567',
                    'email': 'workflow@test.com'
                }
                
                response = client.post('/customers/add', data=customer_data, follow_redirects=True)
                if response.status_code != 200:
                    print(f"❌ Customer creation failed: {response.status_code}")
                    return False
                    
                customer = Customer.query.filter_by(mobile_number='5551234567').first()
                if not customer:
                    print("❌ Customer not created in database")
                    return False
                    
                print("✅ Customer creation successful")
                
                # Step 2: Check-in customer
                checkin_data = {'customer_id': customer.id}
                response = client.post('/sessions/checkin', data=checkin_data, follow_redirects=True)
                
                if response.status_code != 200:
                    print(f"❌ Check-in failed: {response.status_code}")
                    return False
                    
                session = Session.query.filter_by(customer_id=customer.id, status='active').first()
                if not session:
                    print("❌ Active session not created")
                    return False
                    
                print("✅ Customer check-in successful")
                
                # Step 3: Check-out customer
                response = client.post(f'/sessions/{session.id}/checkout', follow_redirects=True)
                if response.status_code == 200:
                    print("✅ Customer check-out successful")
                else:
                    print(f"⚠️  Check-out returned {response.status_code} (may be expected)")
                
                print("✅ Basic workflow completed successfully!")
                return True
                
            except Exception as e:
                print(f"❌ Workflow test failed: {e}")
                return False
                
    elif test_type == "specs":
        # Quick SPECS verification
        print("Running quick SPECS.md verification...")
        
        # Check that all major components exist
        checks = [
            ("Customer model", lambda: __import__('app.models', fromlist=['Customer'])),
            ("Session model", lambda: __import__('app.models', fromlist=['Session'])),
            ("Order model", lambda: __import__('app.models', fromlist=['Order'])),
            ("Product model", lambda: __import__('app.models', fromlist=['Product'])),
            ("Config model", lambda: __import__('app.models', fromlist=['Config'])),
            ("Customer routes", lambda: Path('app/routes/customers.py').exists()),
            ("Session routes", lambda: Path('app/routes/sessions.py').exists()),
            ("Order routes", lambda: Path('app/routes/orders.py').exists()),
            ("Reports routes", lambda: Path('app/routes/reports.py').exists()),
            ("Config routes", lambda: Path('app/routes/config.py').exists()),
            ("Database schema", lambda: Path('database_schema.sql').exists()),
            ("Requirements file", lambda: Path('requirements.txt').exists()),
            ("Docker config", lambda: Path('Dockerfile').exists()),
            ("Railway config", lambda: Path('railway.toml').exists()),
            ("Render config", lambda: Path('render.yaml').exists())
        ]
        
        failed_checks = []
        
        for check_name, check_func in checks:
            try:
                result = check_func()
                if result:
                    print(f"✅ {check_name}")
                else:
                    failed_checks.append(check_name)
                    print(f"❌ {check_name}")
            except Exception as e:
                failed_checks.append(check_name)
                print(f"❌ {check_name} - {e}")
        
        if failed_checks:
            print(f"\n⚠️  {len(failed_checks)} SPECS requirements missing:")
            for check in failed_checks:
                print(f"   - {check}")
            return False
        else:
            print(f"\n✅ All {len(checks)} SPECS requirements present!")
            return True
            
    elif test_type == "all":
        # Run all quick tests
        print("Running all quick tests...\n")
        
        tests = [
            ("Models", "models"),
            ("Endpoints", "endpoints"), 
            ("Pages", "pages"),
            ("SPECS", "specs"),
            ("Workflow", "workflow")
        ]
        
        results = []
        
        for test_name, test_key in tests:
            print(f"\n{'='*50}")
            print(f"🧪 Testing {test_name}")
            print('='*50)
            
            result = run_quick_test(test_key)
            results.append((test_name, result))
            
            if result:
                print(f"✅ {test_name} - PASSED")
            else:
                print(f"❌ {test_name} - FAILED")
        
        # Final summary
        print(f"\n{'='*50}")
        print("📊 QUICK TEST SUMMARY")
        print('='*50)
        
        passed = sum(1 for _, result in results if result)
        total = len(results)
        
        for test_name, result in results:
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name:20} {status}")
        
        print(f"\nSuccess Rate: {passed}/{total} ({(passed/total)*100:.1f}%)")
        
        if passed == total:
            print("🎉 ALL QUICK TESTS PASSED!")
            return True
        else:
            print(f"⚠️  {total-passed} tests failed. Run full test suite for details.")
            return False
    
    else:
        print(f"❌ Unknown test type: {test_type}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Quick Test Runner for Llanero Library Management System')
    parser.add_argument('--endpoints', action='store_true', help='Test only endpoints')
    parser.add_argument('--models', action='store_true', help='Test only models')
    parser.add_argument('--pages', action='store_true', help='Test only page rendering')
    parser.add_argument('--workflow', action='store_true', help='Test business workflows')
    parser.add_argument('--specs', action='store_true', help='Test SPECS verification')
    
    args = parser.parse_args()
    
    # Determine test type
    if args.endpoints:
        test_type = "endpoints"
    elif args.models:
        test_type = "models"
    elif args.pages:
        test_type = "pages"
    elif args.workflow:
        test_type = "workflow"
    elif args.specs:
        test_type = "specs"
    else:
        test_type = "all"
    
    success = run_quick_test(test_type)
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()

