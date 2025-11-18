import csv
import os
from datetime import datetime
from typing import Dict, List, Optional

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
CSV_PATH = os.path.join(DATA_DIR, 'sleep_log.csv')

SCHEMA_FIELDS = [
    'date',          # YYYY-MM-DD
    'sleep_hours',   # float hours
    'bed_time',      # HH:MM 24h
    'wake_time',     # HH:MM 24h
    'mood',          # string
    'caffeine',      # freeform e.g., "2 cups"
    'device_usage',  # freeform e.g., "1 hour"
    'notes'          # string
]


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _validate_record(record: Dict) -> Dict:
    """Validate and coerce a record to the canonical schema. Raises ValueError on error."""
    missing = [k for k in SCHEMA_FIELDS if k not in record]
    if missing:
        raise ValueError(f"Missing fields: {missing}")

    # Validate date
    try:
        if isinstance(record['date'], datetime):
            record['date'] = record['date'].strftime('%Y-%m-%d')
        else:
            datetime.strptime(str(record['date']), '%Y-%m-%d')
            record['date'] = str(record['date'])
    except Exception as e:
        raise ValueError(f"Invalid date format (YYYY-MM-DD) for 'date': {record['date']} - {e}")

    # Validate times
    for tfield in ['bed_time', 'wake_time']:
        try:
            datetime.strptime(str(record[tfield]), '%H:%M')
            record[tfield] = str(record[tfield])
        except Exception as e:
            raise ValueError(f"Invalid time format (HH:MM 24h) for '{tfield}': {record[tfield]} - {e}")

    # Sleep hours
    try:
        record['sleep_hours'] = float(record['sleep_hours'])
    except Exception:
        raise ValueError(f"'sleep_hours' must be a number, got: {record['sleep_hours']}")

    # Coerce strings for others
    for sfield in ['mood', 'caffeine', 'device_usage', 'notes']:
        record[sfield] = '' if record[sfield] is None else str(record[sfield])

    return {k: record[k] for k in SCHEMA_FIELDS}


def write_sleep_log(record: Dict) -> None:
    """Append a validated record to the CSV file. Creates file with header if needed."""
    ensure_data_dir()
    valid = _validate_record(record)

    file_exists = os.path.exists(CSV_PATH)
    with open(CSV_PATH, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=SCHEMA_FIELDS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(valid)


def read_sleep_log(limit: Optional[int] = None) -> List[Dict]:
    """Read records from CSV as list of dicts. If limit provided, returns the last N records."""
    ensure_data_dir()
    if not os.path.exists(CSV_PATH):
        return []

    with open(CSV_PATH, mode='r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows: List[Dict] = list(reader)

    # Coerce types consistent with schema
    for r in rows:
        try:
            r['sleep_hours'] = float(r['sleep_hours'])
        except Exception:
            r['sleep_hours'] = 0.0

    if limit is not None and limit > 0:
        rows = rows[-limit:]

    return rows


def get_csv_path() -> str:
    return CSV_PATH
