"""
Dashboard Load Testing for Dalgo

Load test to determine maximum concurrent users for dashboard APIs
Testing limits of warehouse/data source performance
"""

import os
import subprocess
import sys
import argparse
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def run_dashboard_load_test(users, spawn_rate, duration, host):
    """Run API load test - login, fetch dashboards, and repeatedly hit dashboard/chart APIs"""
    
    print(f"Starting Dashboard API Load Test")
    print(f"Target: {host}")
    print(f"Users: {users}")
    print(f"User Flow: Login -> Fetch Dashboards -> Pick One -> Repeatedly Hit Dashboard/Chart APIs")
    print(f"Spawn Rate: {spawn_rate} users/second")
    print(f"Duration: {duration}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 50)
    
    # Generate HTML report filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    html_report = f"dashboard_load_test_{timestamp}.html"
    csv_report = f"dashboard_load_test_{timestamp}"
    
    cmd = [
        "uv", "run", "locust",
        "-f", "dashboard_locustfile.py",
        "--host", host,
        "--users", str(users),
        "--spawn-rate", str(spawn_rate),
        "--run-time", duration,
        "--headless",
        "--html", html_report,
        "--csv", csv_report
    ]
    
    try:
        print(f"Running command: {' '.join(cmd)}")
        result = subprocess.run(cmd, check=True)
        print(f"\nLoad test completed successfully!")
        print(f"Reports generated:")
        print(f"  - HTML Report: {html_report}")
        print(f"  - CSV Reports: {csv_report}_*.csv")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"Load test failed with exit code {e.returncode}")
        return False
    except KeyboardInterrupt:
        print("\nLoad test interrupted by user")
        return False
    except Exception as e:
        print(f"Error running load test: {e}")
        return False


def main():
    """Dashboard API load testing with CLI arguments"""
    
    # Set up argument parser
    parser = argparse.ArgumentParser(
        description="Dashboard API Load Testing for Dalgo",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                           # Use default settings from .env
  python main.py -u 50 -s 5 -t 10m        # 50 users, 5/sec spawn, 10 minutes
  python main.py --users 100 --time 30m   # 100 users for 30 minutes
  python main.py --host https://api.dalgo.in --users 20  # Custom host

Duration formats:
  5s (5 seconds), 10m (10 minutes), 2h (2 hours)
        """
    )
    
    # Load defaults from environment
    default_users = int(os.getenv('DEFAULT_USERS', 10))
    default_spawn_rate = int(os.getenv('DEFAULT_SPAWN_RATE', 2))
    default_duration = os.getenv('DEFAULT_DURATION', '5m')
    default_host = os.getenv('DALGO_HOST', 'http://localhost:8002')
    
    parser.add_argument(
        '-u', '--users',
        type=int,
        default=default_users,
        help=f'Number of concurrent users (default: {default_users})'
    )
    
    parser.add_argument(
        '-s', '--spawn-rate',
        type=int,
        default=default_spawn_rate,
        help=f'Rate to spawn users per second (default: {default_spawn_rate})'
    )
    
    parser.add_argument(
        '-t', '--time',
        type=str,
        default=default_duration,
        help=f'Test duration (e.g., 5m, 30s, 1h) (default: {default_duration})'
    )
    
    parser.add_argument(
        '--host',
        type=str,
        default=default_host,
        help=f'Backend host URL (default: {default_host})'
    )
    
    parser.add_argument(
        '--headless',
        action='store_true',
        default=True,
        help='Run in headless mode (default: True)'
    )
    
    parser.add_argument(
        '--web-ui',
        action='store_true',
        help='Run with web UI instead of headless mode'
    )
    
    args = parser.parse_args()
    
    print("Dashboard API Load Testing")
    print("=" * 40)
    print(f"Configuration:")
    print(f"  Users: {args.users}")
    print(f"  Spawn Rate: {args.spawn_rate} users/second")
    print(f"  Duration: {args.time}")
    print(f"  Host: {args.host}")
    print(f"  Mode: {'Web UI' if args.web_ui else 'Headless'}")
    
    # Check environment variables
    username = os.getenv('DALGO_USERNAME')
    password = os.getenv('DALGO_PASSWORD')
    org_slug = os.getenv('DALGO_ORG_SLUG')
    
    if not all([username, password, org_slug]):
        print("\n❌ Missing required environment variables!")
        print("Please set in .env file:")
        if not username:
            print("  DALGO_USERNAME=your-email@domain.com")
        if not password:
            print("  DALGO_PASSWORD=your-password")
        if not org_slug:
            print("  DALGO_ORG_SLUG=your-org-slug")
        sys.exit(1)
    
    print(f"\nAuthentication:")
    print(f"  Username: {username}")
    print(f"  Org Slug: {org_slug}")
    print(f"  Password: {'*' * len(password)}")
    print()
    
    # Run the load test
    run_dashboard_load_test(
        users=args.users,
        spawn_rate=args.spawn_rate,
        duration=args.time,
        host=args.host
    )


if __name__ == "__main__":
    main()
