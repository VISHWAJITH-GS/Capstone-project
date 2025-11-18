import logging
from typing import Dict

from tools.analysis_tools import compute_metrics, calculate_confidence

logger = logging.getLogger(__name__)


class SleepPatternAnalyzerAgent:
    def __init__(self, min_confidence: float = 0.75, max_iters: int = 5) -> None:
        self.min_confidence = min_confidence
        self.max_iters = max_iters

    def analyze(self, days: int = 7) -> Dict:
        logger.info('AnalyzerAgent: starting analysis for last %d days', days)
        last_metrics: Dict = {}
        for i in range(self.max_iters):
            metrics = compute_metrics(days)
            conf = calculate_confidence(metrics)
            logger.info('AnalyzerAgent: iteration %d, confidence=%.2f', i + 1, conf)
            if conf >= self.min_confidence:
                last_metrics = metrics
                break
            # Try expanding the window to gain confidence
            days = min(30, days + 3)
            last_metrics = metrics
        # Attach confidence
        last_metrics = dict(last_metrics)
        last_metrics['confidence'] = round(calculate_confidence(last_metrics), 2)
        logger.info('AnalyzerAgent: final confidence=%.2f', last_metrics['confidence'])
        # Format output schema
        out = {
            'analysis': {
                'avg_sleep': last_metrics.get('avg_sleep', 0.0),
                'avg_bed_time': last_metrics.get('avg_bed_time', '00:00'),
                'variance_bed_time': last_metrics.get('variance_bed_time', 0.0),
                'sleep_debt': last_metrics.get('sleep_debt', 0.0),
                'pattern': last_metrics.get('pattern', ''),
                'mood_correlation': last_metrics.get('mood_correlation', 'unknown'),
                'avg_caffeine_cups': last_metrics.get('avg_caffeine_cups', 0.0),
                'avg_device_minutes': last_metrics.get('avg_device_minutes', 0.0),
                'caffeine_issue': last_metrics.get('caffeine_issue', False),
                'device_issue': last_metrics.get('device_issue', False),
            },
            'confidence': last_metrics.get('confidence', 0.0)
        }
        logger.debug('AnalyzerAgent: output=%s', out)
        return out
