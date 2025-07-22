import json
import logging
import re
from typing import Dict, Any, Optional

from skills.GoveeSkill import GoveeSkill
from skills.CalendarSkill import CalendarSkill
from skills.WeatherSkill import WeatherSkill

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Handler:
    def __init__(self):
        self.calendar_skill = CalendarSkill()
        self.weather_skill = WeatherSkill()
        
        print("[HANDLER] Handler initialized with all skills")
    
    def extract_and_execute_json(self, output_text: str) -> bool:
        json_pattern = r'```json\s*(\{.*?\})\s*```'
        matches = re.findall(json_pattern, output_text, re.DOTALL)
        
        if not matches:
            json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
            matches = re.findall(json_pattern, output_text, re.DOTALL)
        
        if not matches:
            return False
        
        for match in matches:
            try:
                command_data = json.loads(match)
                if self._is_valid_command(command_data):
                    self._execute_command(command_data)
                    return True
            except json.JSONDecodeError as e:
                print(f"[HANDLER] JSON decode error: {e}")
                continue
        
        return False
