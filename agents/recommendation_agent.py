import logging
from typing import Dict, List

logger = logging.getLogger(__name__)

try:
    from duckduckgo_search import DDGS  # lightweight search option
    HAVE_SEARCH = True
except Exception:
    HAVE_SEARCH = False


EVIDENCE_BASED_TIPS = [
    {
        'tip': 'Maintain a consistent sleep schedule, even on weekends.',
        'ref': 'https://sleepfoundation.org/sleep-hygiene/'
    },
    {
        'tip': 'Avoid caffeine at least 6 hours before bedtime.',
        'ref': 'https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3805807/'
    },
    {
        'tip': 'Limit screen exposure 30–60 minutes before bed.',
        'ref': 'https://sleepfoundation.org/bedroom-environment/light-and-sleep/'
    },
]


class RecommendationsAgent:
    def __init__(self) -> None:
        pass

    def _search_references(self, query: str, max_results: int = 3) -> List[str]:
        if not HAVE_SEARCH:
            return [e['ref'] for e in EVIDENCE_BASED_TIPS][:max_results]
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
            links = []
            for r in results:
                url = r.get('href') or r.get('link') or r.get('url')
                if url:
                    links.append(url)
            return links[:max_results] if links else [e['ref'] for e in EVIDENCE_BASED_TIPS][:max_results]
        except Exception:
            return [e['ref'] for e in EVIDENCE_BASED_TIPS][:max_results]

    def recommend(self, analysis: Dict) -> Dict:
        logger.info('RecommendationAgent: generating recommendations')
        issues: List[str] = []
        avg_sleep = analysis['analysis'].get('avg_sleep', 0.0)
        pattern = (analysis['analysis'].get('pattern') or '').lower()
        caffeine_issue = bool(analysis['analysis'].get('caffeine_issue'))
        device_issue = bool(analysis['analysis'].get('device_issue'))

        if avg_sleep < 7.0:
            issues.append('insufficient sleep')
        if 'late sleeper' in pattern:
            issues.append('late bedtime')
        if 'high bedtime variance' in pattern:
            issues.append('inconsistent schedule')
        if analysis['analysis'].get('mood_correlation') == 'negative':
            issues.append('sleep-mood negative correlation')

        recs: List[str] = []
        if 'inconsistent schedule' in issues:
            recs.append('Keep a fixed bedtime window (e.g., 12:00–12:30 AM).')
        if 'insufficient sleep' in issues:
            recs.append('Extend time in bed to target 7–8 hours; consider moving bedtime earlier by 15 minutes each night for a week.')
        if 'late bedtime' in issues:
            recs.append('Start wind-down 60 minutes before target bedtime; dim lights and avoid stimulating activities.')
        if caffeine_issue:
            recs.append('Reduce caffeine to ≤2 cups/day and avoid caffeine after 4 PM (earlier if sensitive).')
        else:
            recs.append('Avoid caffeine after 4 PM.')
        if device_issue:
            recs.append('Avoid screens 60 minutes before bed; enable blue-light filters and place devices outside the bedroom.')
        else:
            recs.append('Avoid phone usage 45 minutes before bed.')

        # Add references via search tool
        refs = self._search_references('evidence-based sleep improvement tips site:.org OR site:.gov', max_results=3)

        return {
            'recommendations': recs[:5],
            'references': refs
        }
