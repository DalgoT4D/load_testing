"""
Dashboard API Load Testing - Locust File

Simulates realistic user behavior:
1. User logs in via API
2. Fetches all dashboards 
3. Picks one dashboard
4. Repeatedly hits dashboard and chart APIs
"""

import random
import json
import os
from locust import HttpUser, task, between, events
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class DashboardAPIUser(HttpUser):
    """
    User that simulates realistic dashboard API usage flow
    """
    
    wait_time = between(2, 5)  # Wait 2-5 seconds between requests
    
    def on_start(self):
        """Called when user starts - handle login and setup"""
        self.token = None
        self.dashboards = []
        self.selected_dashboard = None
        self.dashboard_charts = []
        self.user_id = random.randint(1000, 9999)
        
        print(f"User {self.user_id} starting - will login and fetch dashboards")
        
        # Step 1: Login
        if self.login():
            # Step 2: Fetch all dashboards
            if self.fetch_dashboards():
                # Step 3: Pick one dashboard and get its charts
                self.select_dashboard()
    
    def login(self):
        """Step 1: Login via API"""
        login_data = {
            "username": os.getenv('DALGO_USERNAME', 'ishan@projecttech4dev.org'),
            "password": os.getenv('DALGO_PASSWORD', 'password')
        }
        
        with self.client.post(
            "/api/login/",
            json=login_data,
            name="Login API",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    self.token = data.get('token') or data.get('access_token')
                    if self.token:
                        # Set authorization header for future requests
                        org_slug = os.getenv('DALGO_ORG_SLUG', 'test_auto')
                        self.client.headers.update({
                            'Authorization': f'Bearer {self.token}',
                            'Content-Type': 'application/json',
                            'X-Dalgo-Org': org_slug
                        })
                        response.success()
                        print(f"User {self.user_id} logged in successfully")
                        return True
                    else:
                        response.failure("No token in login response")
                        return False
                except json.JSONDecodeError:
                    response.failure("Invalid JSON in login response")
                    return False
            else:
                response.failure(f"Login failed: HTTP {response.status_code}")
                return False
    
    def fetch_dashboards(self):
        """Step 2: Fetch all available dashboards"""
        with self.client.get(
            "/api/dashboards/",
            name="Fetch Dashboards API",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    # Response is a list of dashboard objects
                    if isinstance(data, list):
                        self.dashboards = data
                    else:
                        self.dashboards = []
                    
                    response.success()
                    print(f"User {self.user_id} fetched {len(self.dashboards)} dashboards")
                    return True
                except json.JSONDecodeError:
                    response.failure("Invalid JSON in dashboards response")
                    return False
            else:
                response.failure(f"Fetch dashboards failed: HTTP {response.status_code}")
                return False
    
    def select_dashboard(self):
        """Step 3: Pick one dashboard and extract its charts from components"""
        if not self.dashboards:
            print(f"User {self.user_id} has no dashboards to select")
            return
        
        # Pick a random dashboard
        self.selected_dashboard = random.choice(self.dashboards)
        dashboard_id = self.selected_dashboard.get('id')
        
        if not dashboard_id:
            print(f"User {self.user_id} selected dashboard has no ID")
            return
        
        print(f"User {self.user_id} selected dashboard {dashboard_id}: '{self.selected_dashboard.get('title')}'")
        
        # Extract charts from the components in the dashboard data
        components = self.selected_dashboard.get('components', {})
        self.dashboard_charts = []
        
        for component_id, component in components.items():
            if component.get('type') == 'chart':
                config = component.get('config', {})
                chart_data = {
                    'component_id': component_id,
                    'chart_id': config.get('chartId'),
                    'title': config.get('title'),
                    'chart_type': config.get('chartType'),
                    'computation_type': config.get('computation_type')
                }
                self.dashboard_charts.append(chart_data)
        
        print(f"User {self.user_id} extracted {len(self.dashboard_charts)} charts from dashboard")
        if self.dashboard_charts:
            chart_titles = [chart['title'] for chart in self.dashboard_charts]
            print(f"Charts: {chart_titles}")
        
        return True
    
    @task(10)
    def refresh_dashboard_data(self):
        """Main task: Refresh dashboard data (highest weight)"""
        if not self.selected_dashboard:
            return
        
        dashboard_id = self.selected_dashboard.get('id')
        if not dashboard_id:
            return
        
        # Refresh dashboard data
        self.client.get(
            f"/api/dashboards/{dashboard_id}/",
            name="Refresh Dashboard Data API"
        )
    
    @task(8)
    def refresh_chart_data(self):
        """Refresh individual chart data"""
        if not self.dashboard_charts:
            return
        
        # Pick a random chart and refresh its data
        chart = random.choice(self.dashboard_charts)
        chart_id = chart.get('chart_id')
        
        if chart_id:
            self.client.get(
                f"/api/charts/{chart_id}/data/",
                name="Refresh Chart Data API"
            )


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Print test start information"""
    print(f"Starting Dashboard API Load Test")
    print(f"Target: {environment.host}")
    print(f"User Flow: Login -> Fetch Dashboards -> Select One -> Repeatedly Hit APIs")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Print test completion information"""
    print(f"\nAPI Load test completed")
    if hasattr(environment.stats, 'total'):
        stats = environment.stats.total
        print(f"Total API requests: {stats.num_requests}")
        print(f"Failed requests: {stats.num_failures}")
        print(f"Average response time: {stats.avg_response_time:.2f}ms")
        print(f"Max response time: {stats.max_response_time:.2f}ms")
        
        # Calculate key metrics
        failure_rate = (stats.num_failures / stats.num_requests * 100) if stats.num_requests > 0 else 0
        print(f"Failure rate: {failure_rate:.2f}%")
        
        # Show top slowest endpoints
        print(f"\nTop API endpoints by avg response time:")
        sorted_stats = sorted(
            environment.stats.entries.items(), 
            key=lambda x: x[1].avg_response_time, 
            reverse=True
        )[:5]
        
        for (method, name), stat in sorted_stats:
            print(f"  {method} {name}: {stat.avg_response_time:.2f}ms avg ({stat.num_requests} requests)")
        
        if failure_rate > 10:
            print("⚠️  High API failure rate - backend may be overloaded")
        elif stats.avg_response_time > 2000:
            print("⚠️  High API response times - database/warehouse may be stressed")
        else:
            print("✅ Dashboard APIs handled the load well")
