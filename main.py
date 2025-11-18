import argparse
import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from datetime import datetime, timedelta

from agents.intake_agent import SleepDataIntakeAgent
from agents.analyzer_agent import SleepPatternAnalyzerAgent
from agents.recommendation_agent import RecommendationsAgent
from agents.summary_agent import SummaryGeneratorAgent
from memory.memory_bank import MemoryBank, InMemorySessionService
from tools.csv_tools import write_sleep_log

BASE_DIR = os.path.dirname(__file__)
LOG_DIR = os.path.join(BASE_DIR, 'logs')
OUTPUT_DIR = os.path.join(BASE_DIR, 'sample_output')
DATA_DIR = os.path.join(BASE_DIR, 'data')


def setup_logging() -> None:
    os.makedirs(LOG_DIR, exist_ok=True)
    log_path = os.path.join(LOG_DIR, 'sleep_agent.log')
    handler = RotatingFileHandler(log_path, maxBytes=512_000, backupCount=3, encoding='utf-8')
    fmt = logging.Formatter('[%(asctime)s] %(levelname)s %(name)s: %(message)s')
    handler.setFormatter(fmt)

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)

    # Also log warnings+ to console
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.WARNING)
    console.setFormatter(fmt)
    root.addHandler(console)


def interactive_intake() -> dict:
    print('Enter daily sleep details (leave blank to cancel).')
    try:
        date = input('Date (YYYY-MM-DD, default today): ').strip() or datetime.now().strftime('%Y-%m-%d')
        sleep_hours = float(input('Sleep hours (e.g., 6.5): ').strip())
        bed_time = input('Bed time (HH:MM 24h): ').strip()
        wake_time = input('Wake time (HH:MM 24h): ').strip()
        mood = input('Mood (great/good/okay/neutral/tired/bad/exhausted): ').strip()
        caffeine = input('Caffeine (e.g., 2 cups): ').strip()
        device_usage = input('Device usage before bed (e.g., 45 min): ').strip()
        notes = input('Notes: ').strip()
    except KeyboardInterrupt:
        print('\nCancelled.')
        sys.exit(0)

    return {
        'date': date,
        'sleep_hours': sleep_hours,
        'bed_time': bed_time,
        'wake_time': wake_time,
        'mood': mood,
        'caffeine': caffeine,
        'device_usage': device_usage,
        'notes': notes,
    }


def run_pipeline(intake_payload: dict) -> dict:
    memory_bank = MemoryBank()
    session = InMemorySessionService()

    intake_agent = SleepDataIntakeAgent(memory_bank, session)
    analyzer = SleepPatternAnalyzerAgent(min_confidence=0.75)
    recommender = RecommendationsAgent()
    summarizer = SummaryGeneratorAgent(OUTPUT_DIR)

    record = intake_agent.intake(intake_payload)
    analysis = analyzer.analyze(days=7)
    recs = recommender.recommend(analysis)
    summary = summarizer.summarize(analysis, recs)

    result = {
        'record': record,
        'analysis': analysis,
        'recommendations': recs,
        'summary': summary
    }
    return result


def seed_demo_data(days: int = 10) -> None:
    # Seed past N days of semi-realistic data
    today = datetime.now().date()
    for i in range(days, 0, -1):
        d = today - timedelta(days=i)
        # Simulate later bedtimes, variable hours
        bed_hour = 0 if i % 2 == 0 else 1
        bed_min = 15 * (i % 3)
        sleep_hours = 5.8 + (i % 3) * 0.6
        wake = datetime.combine(d, datetime.min.time()) + timedelta(hours=bed_hour + sleep_hours, minutes=bed_min)
        mood = ['tired', 'okay', 'good'][i % 3]
        caffeine = f"{(i % 3) + 1} cups"
        device = f"{30 + (i % 4) * 15} min"
        write_sleep_log({
            'date': d.strftime('%Y-%m-%d'),
            'sleep_hours': round(sleep_hours, 1),
            'bed_time': f"{bed_hour:02d}:{bed_min:02d}",
            'wake_time': wake.strftime('%H:%M'),
            'mood': mood,
            'caffeine': caffeine,
            'device_usage': device,
            'notes': 'demo'
        })


def main():
    parser = argparse.ArgumentParser(description='Sleep Quality Tracker Agent')
    parser.add_argument('--demo', action='store_true', help='Run with demo data and a synthetic intake for today')
    args = parser.parse_args()

    setup_logging()

    if args.demo:
        os.makedirs(DATA_DIR, exist_ok=True)
        # Seed if file empty
        seed_demo_data(days=10)
        intake_payload = {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'sleep_hours': 6.5,
            'bed_time': '01:00',
            'wake_time': '07:30',
            'mood': 'tired',
            'caffeine': '2 cups',
            'device_usage': '1 hour',
            'notes': 'woke up twice'
        }
    else:
        intake_payload = interactive_intake()

    result = run_pipeline(intake_payload)

    print('\nSleep Score:', result['summary']['score'])
    print('Summary:\n', result['summary']['summary'])
    print('Trend graph saved to:', result['summary']['trend_graph'])


if __name__ == '__main__':
    main()
