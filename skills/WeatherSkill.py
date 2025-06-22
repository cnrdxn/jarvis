from caldav import DAVClient
import datetime
import json
import requests

from classes.Config import Config

# non class member functions
def format_datetime(dt):
    if isinstance(dt, datetime):
        return dt.strftime("%A, %B %d at %I:%M %p")
    else:
        return str(dt) 
    
def get_daily_high(lat_long, date_str):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat_long[0],
        "longitude": lat_long[1],
        "daily": "temperature_2m_max",
        "start_date": date_str,
        "end_date": date_str,
        "temperature_unit": "fahrenheit",
        "timezone": "auto"
    }
    
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        max_temp = data["daily"]["temperature_2m_max"][0]
        return max_temp
    except (requests.RequestException, KeyError, IndexError) as e:
        print(f"Error fetching data: {e}")
        return None
    
class Weather:
    def __init__(self) -> None:
        # calendar stuff
        self.home_coordinates = (39.422567, -104.880859)
        self.work_coordinates = (39.601768, -104.890635)

        today = datetime.date.today().strftime("%Y-%m-%d")

        self.home_high = get_daily_high(self.home_coordinates, today)
        self.work_high = get_daily_high(self.work_coordinates, today)

    def build_weather_input_today(self, client_name):
        # build the prompt to feed
        today_str = datetime.datetime.now().strftime("%A, %B %d")
        prompt_location = "prompts/weather_prompt.txt"
        sub_prompt = (
            ''.join(open(prompt_location).readlines())
            .replace("__HOME_TEMP__", str(self.home_high))
            .replace("__WORK_TEMP__", str(self.work_high))
            .replace("°F", "")
        )
        if not sub_prompt or len(sub_prompt) == 0:
            raise ValueError(f"{prompt_location} not found or malformatted")

        final_prompt = sub_prompt
        print(f"[CLIENT \"{client_name}\"]'s weather prompt: {final_prompt}")

        return final_prompt

    def execute(self, payload):
        """
        Standardized entry point for all WeatherSkill actions
        Expected payload format:
        {
            "skill": "WeatherSkill",
            "action": "build_weather_input_today",
            "params": {
                "client_name": "user"
            }
        }
        """
        try:
            action = payload.get("action")
            params = payload.get("params", {})
            
            # Validate action exists
            if not hasattr(self, action):
                return {
                    "success": False,
                    "error": f"Action '{action}' not supported",
                    "available_actions": ["build_weather_input_today"]
                }
            
            # Execute the method
            method = getattr(self, action)
            
            # For build_weather_input_today, extract client_name
            if action == "build_weather_input_today":
                client_name = params.get("client_name", "default")
                result = method(client_name)
            else:
                # Future actions can be handled here
                result = method()
            
            # Return standardized response
            return {
                "success": True,
                "action": action,
                "result": result
            }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }


