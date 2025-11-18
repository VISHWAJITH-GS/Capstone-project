import logging
import os
from datetime import datetime
from typing import Dict

from tools.analysis_tools import compute_score, plot_trend

logger = logging.getLogger(__name__)


class SummaryGeneratorAgent:
    def __init__(self, output_dir: str) -> None:
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def summarize(self, analysis: Dict, recommendations: Dict) -> Dict:
        logger.info('SummaryAgent: composing summary and score')
        score = compute_score({
            'avg_sleep': analysis['analysis'].get('avg_sleep', 0.0),
            'avg_bed_time': analysis['analysis'].get('avg_bed_time', '00:00'),
            'variance_bed_time': analysis['analysis'].get('variance_bed_time', 0.0),
            'sleep_debt': analysis['analysis'].get('sleep_debt', 0.0)
        })

        summary_text = (
            f"You slept {analysis['analysis'].get('avg_sleep', 0.0):.1f} hours on average recently. "
            f"Average bedtime: {analysis['analysis'].get('avg_bed_time', '00:00')}. "
            f"Pattern: {analysis['analysis'].get('pattern', 'unknown')}. "
            f"Mood correlation: {analysis['analysis'].get('mood_correlation', 'unknown')}.\n" 
            f"Top suggestions: \n- " + "\n- ".join(recommendations.get('recommendations', []))
        )

        # Trend graph
        trend_path = os.path.join(self.output_dir, 'weekly_trend.png')
        trend_path = plot_trend(trend_path, days=14)

        # Save summary text file
        summary_path = os.path.join(self.output_dir, 'summary_example.txt')
        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write(f"Date: {datetime.now().strftime('%Y-%m-%d')}\n")
            f.write(f"Sleep Score: {score}\n")
            f.write(summary_text)
            f.write("\nReferences:\n")
            for ref in recommendations.get('references', []):
                f.write(f"- {ref}\n")

        out = {
            'score': score,
            'summary': summary_text,
            'trend_graph': trend_path
        }
        logger.debug('SummaryAgent: output=%s', out)
        return out
