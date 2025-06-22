from caldav import DAVClient
import datetime
import json

from classes.Config import Config

# non class member functions
def format_datetime(dt):
    if isinstance(dt, datetime):
        return dt.strftime("%A, %B %d at %I:%M %p")
    else:
        return str(dt) 
    
class Calendar:
    def __init__(self) -> None:
        # calendar stuff
        self.client = DAVClient(
            url="https://caldav.icloud.com/", 
            username=Config().get_key("CALENDAR_CONFIG", "username"), 
            password=Config().get_key("CALENDAR_CONFIG", "pass")
        )

        # principal is basically the session
        self.principal = self.client.principal()
        self.calendars = self.principal.calendars()

    def get_events_for_n_days(self, num_days):
        now = datetime.datetime.now()
        days_later = now + datetime.timedelta(days=num_days)

        data = {
            "range_start": now.strftime("%Y-%m-%dT%H:%M:%S"),
            "range_end": days_later.strftime("%Y-%m-%dT%H:%M:%S"),
            "events": []
        }

        for calendar in self.calendars:
            events = calendar.date_search(start=now, end=days_later)
            if not events:
                continue

            # iterate over these calendars and get all the events
            for event in events:
                # calendar nonsense
                vobj = event.vobject_instance
                vevent = vobj.vevent

                # gotta establish these outside so they can be evaluated in the json a bunch of times
                start_dt = vevent.dtstart.value
                end_dt = vevent.dtend.value if hasattr(vevent, "dtend") else None

                event_data = {
                    "title": vevent.summary.value,
                    "date": start_dt.strftime("%A, %B %d") if isinstance(start_dt, datetime.datetime) else str(start_dt),
                    "start": start_dt.strftime("%I:%M %p") if isinstance(start_dt, datetime.datetime) else str(start_dt),
                    "end": end_dt.strftime("%I:%M %p") if isinstance(end_dt, datetime.datetime) else str(end_dt) if end_dt else None,
                    "location": vevent.location.value if hasattr(vevent, "location") else None,
                    "all_day": not hasattr(start_dt, "hour"),
                    "notes": vevent.description.value if hasattr(vevent, "description") else None
                }

                data["events"].append(event_data)

        return json.dumps(data, indent=2)

    def build_calendar_input_n_days(self, num_days, client_name):
        outlook = self.get_events_for_n_days(num_days)

        # build the prompt to feed
        today_str = datetime.datetime.now().strftime("%A, %B %d")
        prompt_location = "prompts/calendar_summarizer_n_days_more_casual.txt"
        sub_prompt = (
            ''.join(open(prompt_location).readlines())
            .replace("__TODAY__", today_str)
            .replace("__NUMBER_OF_DAYS__", str(num_days))
        )
        if not sub_prompt or len(sub_prompt) == 0:
            raise ValueError(f"{prompt_location} not found or malformatted")

        final_prompt = sub_prompt + "\n" + outlook
        final_prompt = final_prompt.replace(":00", "")
        print(f"[CLIENT \"{client_name}\"]'s calendar prompt: {final_prompt}")

        return final_prompt

    def execute(self, payload):
        """
        Standardized entry point for all CalendarSkill actions
        Expected payload format:
        {
            "skill": "CalendarSkill",
            "action": "get_events_for_n_days",
            "params": {
                "num_days": 7
            }
        }
        or
        {
            "skill": "CalendarSkill",
            "action": "build_calendar_input_n_days",
            "params": {
                "num_days": 7,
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
                    "available_actions": ["get_events_for_n_days", "build_calendar_input_n_days"]
                }
            
            # Execute the method
            method = getattr(self, action)
            
            # Handle different action types
            if action == "get_events_for_n_days":
                num_days = params.get("num_days", 7)
                result = method(num_days)
            elif action == "build_calendar_input_n_days":
                num_days = params.get("num_days", 7)
                client_name = params.get("client_name", "default")
                result = method(num_days, client_name)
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