# Sleep Quality Tracker Agent

A multi-agent AI system that collects daily sleep data, analyzes patterns, generates recommendations, and produces summaries with scores and trend graphs.

## Features
- 4 Agents: Intake, Analyzer (looping to target confidence), Recommendations (with web search), Summary (score + chart)
- Tools: Custom CSV IO, analysis/plotting (code execution), optional web search
- Memory: In-memory session + persistent JSON memory bank (long-term habits)
- Observability: Rotating logs to `logs/sleep_agent.log`
- Deterministic, reproducible pipeline with a demo mode

## Architecture
```
User -> Intake Agent -> CSV Tool -> Memory Bank
                           |                
Analyzer Agent (loop until confidence>=0.75)
        | metrics -------------------------->
Recommendations Agent (web search + curated tips)
        | suggestions
Summary Agent -> Score + Text + Trend Plot (.png)
```

An architecture diagram can be generated later; `architecture.png` is a placeholder.

## Project Structure
```
sleep-quality-agent/
  agents/
    intake_agent.py
    analyzer_agent.py
    recommendation_agent.py
    summary_agent.py
  tools/
    csv_tools.py
    analysis_tools.py
  memory/
    memory_bank.py
  data/                 # CSV + memory JSON here
  logs/                 # rotating logs
  sample_output/
    weekly_trend.png    # generated at runtime
    summary_example.txt # generated at runtime
  main.py
  requirements.txt
  README.md
  architecture.png      # placeholder
```

## Quickstart

1) Create/activate a Python 3.10+ environment.

2) Install dependencies:
```powershell
pip install -r requirements.txt
```

3) Run demo (seeds data, runs full pipeline, produces outputs):
```powershell
python main.py --demo
```

Outputs:
- Sleep score printed in console
- Trend chart at `sample_output/weekly_trend.png`
- Full text summary at `sample_output/summary_example.txt`
- Logs in `logs/sleep_agent.log`

4) Interactive daily intake (prompts for fields) and analysis:
```powershell
python main.py
```

## Agents
- Intake Agent
  - Validates & normalizes inputs
  - Persists to CSV, updates MemoryBank (e.g., late bedtime habit)
- Analyzer Agent
  - Computes averages, bedtime variance, sleep debt, mood correlation
  - Loops analysis expanding window until confidence >= 0.75 (max 5 iters)
- Recommendations Agent
  - Detects key issues; queries open web via DuckDuckGo (optional) with fallback curated references
- Summary Agent
  - Composes daily/weekly message, computes score, generates trend plot

## Notes
- Web search requires internet and `duckduckgo-search`. If unavailable, curated references are used.
- The chart is generated using matplotlib (Agg backend; no GUI required).
- MemoryBank stores long-term insights in `data/memory_bank.json`.

## Optional Deployment
- Package via Docker or run as a scheduled job (e.g., Task Scheduler) that prompts daily.
- Expose a simple FastAPI endpoint to accept JSON intake and return results (future work).

## License
MIT
