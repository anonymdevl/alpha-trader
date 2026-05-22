import requests
import datetime

API_KEY = "d85l33pr01qitd92hi7gd85l33pr01qitd92hi80"
def is_news_safe():
    try:
        url = f"https://finnhub.io/api/v1/calendar/economic?token=YOUR_API_KEY"
        response = requests.get(url)
        
        # Check if the request actually worked (status code 200)
        if response.status_code != 200:
            print(f"News API Error: {response.status_code}. Defaulting to SAFE.")
            return True 
            
        data = response.json()
        # ... your existing logic to check the time ...
        def is_news_safe():
            # Fetching economic calendar
            url = f"https://finnhub.io/api/v1/calendar/economic?token={API_KEY}"
            response = requests.get(url).json()
            
            now = datetime.datetime.utcnow()
            safety_window = datetime.timedelta(minutes=30)
            
            for event in response.get('economicCalendar', []):
                if event['impact'] == 'high':
                    # Convert the string format to a datetime object
                    event_time = datetime.datetime.strptime(event['time'], '%Y-%m-%d %H:%M:%S')
                    # If high impact news is within 30 mins before or after
                    if abs(event_time - now) < safety_window:
                        print(f"CRITICAL NEWS: {event['event']} - Trading Paused!")
                        return False
            return True
        return True
    except Exception as e:
        print(f"Could not connect to News API: {e}. Bot continuing...")
        return True # Or False if you want to be extra cautious