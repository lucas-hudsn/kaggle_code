# Kaggle Code Agent

Autonomous CLI coding agent for Kaggle competitions using the Ralph Wiggum loop methodology.

## Features

- **Ralph Wiggum Loop**: Autonomous iteration that persists until goals are met
- **Tool Integrations**: bash, python, kaggle, jupyter, web scraping, code search
- **Subagent System**: Specialized agents for data engineering, model training, feature engineering, evaluation
- **Context Compaction**: Automatic context management at 70% token limit
- **State Persistence**: Git/filesystem-based state across iterations
- **Cyberpunk UI**: Neon terminal aesthetic with rich

## Installation

```bash
# Clone and install
cd kaggle_code
uv sync
uv pip install -e .

# Activate virtual environment
source .venv/bin/activate

# Set API key
export MINIMAX_API_KEY=your_key  # or OPENAI_API_KEY
```

## Quick Start

```bash
# Activate virtual environment
source .venv/bin/activate

# Initialize project
kaggle-code init -c titanic -p "Build a competitive Titanic model"

# Run the agent (mock mode for testing)
kaggle-code run --mock --max-iterations 10

# Or run with real model
kaggle-code run --max-iterations 100
```

## Commands

| Command | Description |
|---------|-------------|
| `kaggle-code init` | Initialize new project |
| `kaggle-code run` | Run Ralph Wiggum loop |
| `kaggle-code agent` | Run single task |
| `kaggle-code status` | Show project state |
| `kaggle-code comp` | Fetch competition details |
| `kaggle-code hf` | Search HuggingFace models |
| `kaggle-code notebook` | Manage Jupyter notebooks |

## Options

- `--mock` - Use mock model (no API calls)
- `--max-iterations N` - Maximum iterations (default: 100)
- `--max-tokens N` - Maximum tokens (default: 1M)
- `--max-time N` - Maximum time in minutes (default: 120)
- `--max-cost N` - Maximum cost in USD (default: 100)

## Project Structure

```
project/
├── PROMPT.md      # Task definition
├── state.json     # Runtime state
├── history/       # Iteration logs
├── data/          # Competition data
├── output/        # Submissions
└── artifacts/     # Models, plots
```

## Ralph Wiggum Loop

The agent runs in successive loops:
1. Read PROMPT.md for task
2. Execute tools and actions
3. Log results to state
4. Output `<promise>COMPLETE</promise>` when done
5. Loop continues until limits reached

## Configuration

Edit `config.yaml` or use environment variables:
- `MINIMAX_API_KEY` - Model API key
- `KAGGLE_CODE_MODEL` - Model name
- `KAGGLE_CODE_MAX_ITERATIONS` - Default iterations

## License

MIT
