import math
import os
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    HAVE_MPL = True
except Exception:
    HAVE_MPL = False

from .csv_tools import read_sleep_log


MOOD_MAP = {
    'great': 1.0,
    'good': 0.5,
    'okay': 0.0,
    'neutral': 0.0,
    'tired': -0.5,
    'bad': -1.0,
    'exhausted': -1.0
}


def parse_time(hm: str) -> datetime:
    return datetime.strptime(hm, '%H:%M')


def _parse_caffeine(s: str) -> float:
    # Extract leading number, default 0
    if not s:
        return 0.0
    num = ''
    for ch in s:
        if ch.isdigit() or ch == '.':
            num += ch
        elif num:
            break
    try:
        return float(num) if num else 0.0
    except:
        return 0.0


def _parse_device_minutes(s: str) -> float:
    if not s:
        return 0.0
    s = s.lower().strip()
    # e.g., "45 min", "1 hour", "90 minutes"
    num = ''
    for ch in s:
        if ch.isdigit() or ch == '.':
            num += ch
        elif num:
            break
    val = float(num) if num else 0.0
    if 'hour' in s:
        return val * 60.0
    return val


def _variance(values: List[float]) -> float:
    if not values:
        return 0.0
    m = sum(values) / len(values)
    return sum((x - m) ** 2 for x in values) / len(values)


def _hhmm_mean(times: List[str]) -> str:
    # convert to minutes after midnight considering wrap-around near midnight
    if not times:
        return '00:00'
    mins = []
    for t in times:
        dt = parse_time(t)
        mins.append(dt.hour * 60 + dt.minute)
    # smart wrap: if many after-midnight values, leave as-is
    avg = sum(mins) / len(mins)
    hh = int(avg // 60) % 24
    mm = int(round(avg % 60)) % 60
    return f"{hh:02d}:{mm:02d}"


def compute_metrics(days: int = 7) -> Dict:
    """Compute core sleep metrics for the last N days."""
    rows = read_sleep_log(limit=days)
    if not rows:
        return {
            'avg_sleep': 0.0,
            'avg_bed_time': '00:00',
            'variance_bed_time': 0.0,
            'sleep_debt': 0.0,
            'pattern': 'insufficient data',
            'mood_correlation': 'unknown',
            'raw': []
        }
    sleep_hours = [r['sleep_hours'] for r in rows]
    bed_times = [r['bed_time'] for r in rows]
    caffeine_vals = [_parse_caffeine(str(r.get('caffeine', ''))) for r in rows]
    device_minutes = [_parse_device_minutes(str(r.get('device_usage', ''))) for r in rows]

    avg_sleep = sum(sleep_hours) / len(sleep_hours)
    var_bed = _variance([parse_time(t).hour + parse_time(t).minute / 60.0 for t in bed_times])
    avg_bed_time = _hhmm_mean(bed_times)

    # sleep debt vs target 8h per night
    sleep_debt = max(0.0, 8.0 * len(rows) - sum(sleep_hours))

    # mood correlation: correlate mood score with sleep hours
    xs = sleep_hours
    ys = []
    for r in rows:
        mood = (r.get('mood') or '').lower().strip()
        ys.append(MOOD_MAP.get(mood, 0.0))

    mood_corr = 'unknown'
    if len(xs) >= 2 and any(y != 0.0 for y in ys):
        # Pearson-like correlation (no stdev zero handling gracefully)
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        denx = math.sqrt(sum((x - mx) ** 2 for x in xs))
        deny = math.sqrt(sum((y - my) ** 2 for y in ys))
        if denx > 1e-6 and deny > 1e-6:
            r = num / (denx * deny)
            if r > 0.2:
                mood_corr = 'positive'
            elif r < -0.2:
                mood_corr = 'negative'
            else:
                mood_corr = 'weak'

    pattern = []
    if avg_sleep < 7.0:
        pattern.append('short sleep')
    # late sleeper if average bed after 00:30
    h, m = [int(x) for x in avg_bed_time.split(':')]
    if h >= 0 and (h > 0 or m > 30):
        pattern.append('late sleeper')
    if var_bed > 1.0:  # hours^2 variance ~ high variance
        pattern.append('high bedtime variance')
    # Caffeine/device usage heuristics
    avg_caf = sum(caffeine_vals) / len(caffeine_vals) if caffeine_vals else 0.0
    avg_dev = sum(device_minutes) / len(device_minutes) if device_minutes else 0.0
    caffeine_issue = avg_caf > 2.0 or (len(caffeine_vals) and caffeine_vals[-1] > 2.0)
    device_issue = avg_dev > 45.0 or (len(device_minutes) and device_minutes[-1] > 45.0)
    if caffeine_issue:
        pattern.append('high caffeine intake')
    if device_issue:
        pattern.append('excess device use before bed')
    pattern_str = ', '.join(pattern) if pattern else 'stable sleeper'

    return {
        'avg_sleep': round(avg_sleep, 2),
        'avg_bed_time': avg_bed_time,
        'variance_bed_time': round(var_bed, 2),
        'sleep_debt': round(sleep_debt, 2),
        'pattern': pattern_str,
        'mood_correlation': mood_corr,
        'avg_caffeine_cups': round(avg_caf, 2),
        'avg_device_minutes': round(avg_dev, 1),
        'caffeine_issue': caffeine_issue,
        'device_issue': device_issue,
        'raw': rows,
    }


def calculate_confidence(metrics: Dict) -> float:
    rows = metrics.get('raw', [])
    n = len(rows)
    if n == 0:
        return 0.0
    base = min(1.0, n / 7.0)  # up to 1.0 with >=7 days
    # penalize high variance
    var = metrics.get('variance_bed_time', 0.0)
    variance_penalty = max(0.0, 1.0 - min(1.0, var / 2.0)) * 0.2
    return max(0.0, min(1.0, base * 0.8 + variance_penalty))


def compute_score(metrics: Dict) -> int:
    # Base on 100, deduct for debt, variance, late bedtime
    score = 100
    score -= int(min(30, metrics.get('sleep_debt', 0.0) * 2))
    score -= int(min(20, metrics.get('variance_bed_time', 0.0) * 5))
    # late bedtime penalty
    h, m = [int(x) for x in metrics.get('avg_bed_time', '00:00').split(':')]
    late = max(0, h * 60 + m - 24 * 60)  # always 0 but keep structure
    if h >= 0 and (h > 0 or m > 30):
        score -= 10
    # sleep amount component
    avg_sleep = metrics.get('avg_sleep', 0.0)
    if avg_sleep < 7.0:
        score -= int(min(20, (7.0 - avg_sleep) * 6))
    return max(0, min(100, score))


def plot_trend(output_path: str, days: int = 14) -> str:
    rows = read_sleep_log(limit=days)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    if not HAVE_MPL:
        # Fallback: create a text placeholder if matplotlib is unavailable
        with open(output_path.replace('.png', '.txt'), 'w', encoding='utf-8') as f:
            f.write('Matplotlib not available. Install dependencies to generate chart.\n')
        return output_path.replace('.png', '.txt')
    try:
        if not rows:
            # Make an empty plot placeholder
            plt.figure(figsize=(6, 3))
            plt.title('No data yet')
            plt.savefig(output_path, bbox_inches='tight')
            plt.close()
            return output_path

        dates = [datetime.strptime(r['date'], '%Y-%m-%d') for r in rows]
        hours = [r['sleep_hours'] for r in rows]

        plt.figure(figsize=(8, 4))
        plt.plot(dates, hours, marker='o')
        plt.axhline(8.0, color='green', linestyle='--', label='Target 8h')
        plt.title('Sleep Hours Trend')
        plt.xlabel('Date')
        plt.ylabel('Hours Slept')
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.tight_layout()

        plt.savefig(output_path, bbox_inches='tight')
        plt.close()
        return output_path
    except Exception:
        # Fallback to text file
        txt_path = os.path.splitext(output_path)[0] + '.txt'
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write('Trend plot unavailable. Ensure matplotlib is installed.\n')
        return txt_path
