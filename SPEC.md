# Kaggle Code Agent - Specification

## Project Overview
- **Project Name**: Kaggle Code Agent (kaggle-code)
- **Type**: Autonomous CLI coding agent for Kaggle competitions
- **Core Functionality**: AI-powered coding agent that autonomously works on Kaggle competitions using Ralph Wiggum loop methodology
- **Target Users**: Kaggle competitors, data scientists, ML engineers

---

## Architecture

### Core Components
1. **CLI Interface** (typer + rich) - Terminal UI with cool aesthetics
2. **Tool Manager** - Registered tools: bash, python, kaggle, jupyter, webfetch, codesearch, websearch
3. **Orchestrator** - Main agent coordinator with subagent spawning
4. **Context Manager** - Compaction, history, state persistence
5. **Ralph Wiggum Loop** - Autonomous iteration engine with stop hooks
6. **Model Adapter** - Minimax 2.5 API integration

### Ralph Wiggum Loop Mechanics
- External state via Git + filesystem (PROMPT.md, state.json)
- Each iteration = fresh context window
- Stop hook intercepts exit, re-feeds prompt
- Completion promise: `<promise>COMPLETE</promise>`
- Max iterations + token/time limits

---

## UI/UX Specification

### Terminal Aesthetic
- **Theme**: Cyberpunk/Hacker terminal with neon accents
- **Primary Color**: #00ff9f (neon green)
- **Secondary Color**: #ff00ff (magenta)
- **Accent Color**: #00d4ff (cyan)
- **Background**: Dark (#0a0a0a)
- **Error Color**: #ff3366
- **Font**: Monospace (JetBrains Mono / Fira Code style)

### Layout
```
┌─────────────────────────────────────────────────────────────┐
│  🦸 KAGGLE CODE AGENT v1.0                                  │
├─────────────────────────────────────────────────────────────┤
│  [Logo/ASCII Art]                                           │
│                                                             │
│  🔧 Tools: bash | python | kaggle | jupyter | web | hf     │
│  📊 Mode: Ralph Wiggum Loop | Iter: 42 | Tokens: 1.2M       │
│                                                             │
│  ┌─ Prompt ─────────────────────────────────────────────┐  │
│  │ Build a model for Titanic competition...             │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌─ Agent Output ──────────────────────────────────────┐  │
│  │ > Thinking...                                        │  │
│  │ > Executing: python train.py                         │  │
│  │ > Score: 0.78 (LB: 0.79)                             │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ⏱ Running for 2h 14m | ETA: $12.34                       │
│  [████████░░░░░░░░] 60% - Fixing overfitting...            │
└─────────────────────────────────────────────────────────────┘
```

### Progress Indicators
- Spinner with custom chars (⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏)
- Progress bar with gradient
- Real-time token/iteration counter
- Time elapsed + estimated cost

---

## Functionality Specification

### 1. CLI Commands

#### `kaggle-code init`
- Initialize new project in current directory
- Create: PROMPT.md, state.json, config.yaml, .gitkeep
- Setup virtual environment with uv

#### `kaggle-code run [prompt]`
- Run the Ralph Wiggum loop
- Read PROMPT.md if no prompt provided
- Options: --max-iterations, --max-tokens, --max-time, --model

#### `kaggle-code agent [task]`
- Run single agent task (no loop)
- Subagent mode for specific subtasks

#### `kaggle-code status`
- Show current project state
- Iteration count, last score, files modified

#### `kaggle-code comp [competition]`
- Fetch competition details via web scraping
- Store in comp_details.md

#### `kaggle-code notebook`
- Manage Jupyter notebooks
- Create, run, export

#### `kaggle-code hf [query]`
- Search HuggingFace models/datasets
- Auto-download or reference in code

### 2. Tool Capabilities

| Tool | Description | Use Case |
|------|-------------|----------|
| bash | Execute shell commands | Run scripts, git, conda |
| python | Execute Python code | Data processing, modeling |
| kaggle | Kaggle CLI integration | Submit, download data |
| jupyter | Jupyter kernel management | Interactive notebooks |
| webfetch | Web scraping | Competition details, docs |
| codesearch | Code search (Exa) | API examples, patterns |
| websearch | Web search (Exa) | Research, solutions |

### 3. Orchestrator System

```
Orchestrator
├── Main Agent (coordinator)
│   ├── Subagent: Data Engineer
│   ├── Subagent: Model Trainer
│   ├── Subagent: Feature Engineer
│   └── Subagent: Evaluator
├── Tool Router
└── State Manager
```

- Main agent breaks down tasks
- Spawns specialized subagents
- Aggregates results
- Manages shared state

### 4. Context Compaction

- **Trigger**: At 70% context limit
- **Strategy**:
  1. Keep system prompt + recent history
  2. Summarize old agent outputs
  3. Preserve critical artifacts (scores, errors)
  4. Compress file contents

### 5. State Persistence

```
project/
├── PROMPT.md          # Current task definition
├── state.json         # Runtime state
├── history/           # Iteration logs
│   ├── iter_001.md
│   ├── iter_002.md
│   └── ...
├── artifacts/         # Models, plots, data
└── config.yaml        # Project config
```

---

## Technical Stack

### Dependencies
```python
typer[all]>=0.12.0
rich>=13.7.0
uv>=0.4.0
httpx>=0.27.0
python-dotenv>=1.0.0
pydantic>=2.5.0
pyyaml>=6.0.0
jq>=1.6.0
```

### Model: Minimax 2.5
- API endpoint configuration
- Streaming support
- Token counting
- Cost tracking

---

## System Prompt

```
You are an autonomous Kaggle coding agent with access to tools for:
- Executing bash commands and Python code
- Interacting with Kaggle CLI (competitions, submissions)
- Managing Jupyter notebooks
- Web scraping and research
- Searching code examples and documentation

## Ralph Wiggum Loop Protocol
1. Read current PROMPT.md for task definition
2. Examine state.json for context
3. Plan approach and execute
4. Write results to state.json
5. Output <promise>COMPLETE</promise> when task verified done
6. If not complete, continue iterating

## Tools Available
- bash: Run shell commands
- python: Execute Python in subprocess
- kaggle: Run kaggle CLI commands
- jupyter: Manage notebooks
- webfetch: Fetch URLs
- codesearch: Search code examples
- websearch: Web search

## Constraints
- Always verify outputs before marking complete
- Log each iteration to history/
- Use context compaction at 70% limit
- Stop when: max-iterations, max-tokens, or max-time reached

## Output Format
<thinking>Your reasoning</thinking>
<action>tool_name: arguments</action>
<result>Tool output</result>
<promise>COMPLETE</promise>  # When task verified done
```

---

## Acceptance Criteria

1. ✅ CLI commands work with rich terminal UI
2. ✅ Ralph Wiggum loop runs autonomously
3. ✅ Tools (bash, python, kaggle, jupyter, web) functional
4. ✅ Context compaction triggers appropriately
5. ✅ State persists across iterations
6. ✅ Token/time limits enforced
7. ✅ Cool cyberpunk terminal aesthetic
8. ✅ Orchestrator spawns subagents
9. ✅ Competition detail scraping works
10. ✅ HuggingFace search integrated
