import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from agents.intake_agent import SleepDataIntakeAgent
from memory.memory_bank import MemoryBank, InMemorySessionService

agent = SleepDataIntakeAgent(MemoryBank(), InMemorySessionService())
rec = agent.intake({
    'date': '2025-11-18',
    'sleep_hours': 7.8,
    'bed_time': '09.00',
    'wake_time': '6.00',
    'mood': 'okay',
    'caffeine': '0',
    'device_usage': '50',
    'notes': 'nothing'
})
print(rec['bed_time'], rec['wake_time'])
