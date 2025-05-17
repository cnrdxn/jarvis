from skills.CalendarSkill import Calendar
import json

bleh = Calendar()
schedule = json.loads(bleh.get_events_for_n_days(14))
print(json.dumps(schedule, indent=2))