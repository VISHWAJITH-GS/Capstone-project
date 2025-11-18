import logging
import re
from datetime import datetime
from typing import Dict, Any

from tools.csv_tools import write_sleep_log
from memory.memory_bank import MemoryBank, InMemorySessionService

logger = logging.getLogger(__name__)


class SleepDataIntakeAgent:
    def __init__(self, memory_bank: MemoryBank, session: InMemorySessionService):
        self.memory_bank = memory_bank
        self.session = session

    def _normalize_time_value(self, value: Any) -> str:
        """Accepts variants like '09.00', '9:00', '9', '9am', '6.30pm', '06:00' and returns 'HH:MM'."""
        if value is None:
            raise ValueError("Time value is required")
        s = str(value).strip().lower()
        if not s:
            raise ValueError("Time value is empty")

        # Replace common separators
        s = s.replace('.', ':')
        s = re.sub(r"\s+", "", s)  # remove spaces like '6 pm'

        ampm = None
        if s.endswith('am'):
            ampm = 'am'
            s = s[:-2]
        elif s.endswith('pm'):
            ampm = 'pm'
            s = s[:-2]

        # If only hour provided, assume :00
        if ':' not in s:
            if s.isdigit():
                h = int(s)
                m = 0
            else:
                raise ValueError(f"Unrecognized time format: {value}")
        else:
            parts = s.split(':')
            if len(parts) != 2 or not parts[0] or not parts[1].isdigit() or not parts[0].isdigit():
                # tolerate '6:0' style
                try:
                    h = int(parts[0])
                    m = int(parts[1])
                except Exception:
                    raise ValueError(f"Unrecognized time format: {value}")
            else:
                h = int(parts[0])
                m = int(parts[1])

        # Apply am/pm if present
        if ampm == 'am':
            if h == 12:
                h = 0
        elif ampm == 'pm':
            if h < 12:
                h += 12

        if not (0 <= h <= 23 and 0 <= m <= 59):
            raise ValueError(f"Time out of range: {value}")
        return f"{h:02d}:{m:02d}"

    def _normalize(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        # Normalize and validate
        record = {
            'date': payload.get('date') or datetime.now().strftime('%Y-%m-%d'),
            'sleep_hours': payload.get('sleep_hours'),
            'bed_time': self._normalize_time_value(payload.get('bed_time')),
            'wake_time': self._normalize_time_value(payload.get('wake_time')),
            'mood': (payload.get('mood') or '').strip().lower(),
            'caffeine': payload.get('caffeine') or '',
            'device_usage': payload.get('device_usage') or '',
            'notes': payload.get('notes') or ''
        }
        return record

    def intake(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        logger.info('IntakeAgent: received payload: %s', payload)
        record = self._normalize(payload)
        # Persist to CSV
        write_sleep_log(record)
        logger.info('IntakeAgent: record saved to CSV.')

        # Update memory bank (simple bedtime habit)
        self.memory_bank.record_bedtime_pattern(record['bed_time'])
        self.session.set('last_intake', record)

        # Update example insight from this entry
        try:
            sh = float(record['sleep_hours'])
            if sh < 6.0:
                self.memory_bank.increment_stat('short_sleep_days', 1)
        except Exception:
            pass

        logger.debug('IntakeAgent: memory updated.')
        return record
