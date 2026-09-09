# AI-CodeQualifier
CodeQualifier Multi-Agent System with MLOps to guard a gerrit commit before sent for expert review.

# CodeQualifier Platform Architecture (Kiro-CLI Native Design)
* This document details the system design for **CodeQualifier**, an automated code-integrity platform operating on top of the **Kiro CLI 2.0 Agentic Framework**. 
* It establishes a specialized four-agent mesh linked together by deterministic tool hooks and structured MLOps validation loops.

---

## 1. System Repository Structure

The CodeQualifier ecosystem separates configurations, prompt-steering modules, validation scripts, and automated evaluation trackers into a clean, scannable layout:

```text
codequalifier-kiro-root/
├── .kiro/
│   ├── agents/
│   │   ├── style-agent.json        # Rules for Coding Style & Syntax Violations
│   │   ├── logic-agent.json        # Rules for Wrong Logical Checks, Memory Leaks, & Dead Code
│   │   ├── coder-agent.json        # Rules for Writing, Fixing, & Updating Product Code
│   │   └── QA-agent.json           # Rules for Writing Uncovered Test Logic
│   └── steering/
│       ├── tenets.md               # CodeQualifier non-negotiable guidelines
│       ├── coding_standards.md     # Linting, formatting, & structural style maps
│       └── architectural_map.md    # Design updates & system blueprint patterns
├── tools/
│   ├── ast_parser.py               # Local code parser exposed to Kiro via tool execution
│   └── dynamic_tracer.py           # Evaluates runtime execution loops for memory leaks
├── mlops/
│   ├── metrics_evaluator.py        # Validates code compilation, test passing, & LLM safety
│   ├── trace_logger.py             # Captures high-confidence traces for future model training
│   └── train_dataset_schema.json   # Output schema formatting data for fine-tuning loops
├── requirements.txt                # Tool execution and tracing dependencies
└── README.md                       # Developer setup & Kiro CLI execution entry point
```

---

## 2. Kiro Agent Manifest Configurations (`.kiro/agents/`)

Kiro uses declarative JSON manifests to instantiate agents, grant sandbox permissions, lock foundational model allocations, and configure runtime hyperparameters.

### A. `style-agent.json` (Coding Style & Violations)
```json
{
  "name": "codequalifier-style-agent",
  "version": "1.0.0",
  "description": "Enforces formatting, syntax rules, and checks for explicit code style violations.",
  "model": "fine-tuned-llama3-8b-style-v1.2",
  "inference_parameters": {
    "temperature": 0.1,
    "max_tokens": 1024
  },
  "resources": [
    ".kiro/steering/tenets.md",
    ".kiro/steering/coding_standards.md"
  ],
  "tools": {
    "allowed": [
      "read_file",
      "write_file",
      "shell_execute"
    ],
    "pre_approved": [
      "read_file"
    ]
  }
}
```

### B. `logic-agent.json` (Wrong Logical Checks, Memory Leaks, & Dead Code)
```json
{
  "name": "codequalifier-logic-agent",
  "version": "1.0.0",
  "description": "Scans AST patterns to identify logical gaps, potential memory leaks, and dead execution tracks.",
  "model": "deepseek-coder-instruct-v2-prod",
  "inference_parameters": {
    "temperature": 0.0,
    "max_tokens": 4096
  },
  "resources": [
    ".kiro/steering/tenets.md",
    ".kiro/steering/architectural_map.md"
  ],
  "tools": {
    "allowed": [
      "shell_execute",
      "read_file",
      "write_file"
    ],
    "pre_approved": [
      "read_file"
    ]
  },
  "env": {
    "TRACER_PATH": "tools/dynamic_tracer.py"
  }
}
```

### C. `coder-agent.json` (Writing, Fixing, & Updating Product Code)
```json
{
  "name": "codequalifier-coder-agent",
  "version": "1.0.0",
  "description": "Automates structural generation, design pattern updates, and precise product code enhancements.",
  "model": "gpt-4o-2024-05-13",
  "inference_parameters": {
    "temperature": 0.3,
    "max_tokens": 4096
  },
  "resources": [
    ".kiro/steering/tenets.md",
    ".kiro/steering/coding_standards.md",
    ".kiro/steering/architectural_map.md"
  ],
  "tools": {
    "allowed": [
      "read_file",
      "write_file",
      "shell_execute"
    ]
  }
}
```

### D. `QA-agent.json` (Writing Uncovered Test Logic)
```json
{
  "name": "codequalifier-qa-agent",
  "version": "1.0.0",
  "description": "Identifies gaps between application runtime paths and current coverage logs to construct tests.",
  "model": "fine-tuned-codellama-13b-tests-v4.0",
  "inference_parameters": {
    "temperature": 0.2,
    "max_tokens": 2048
  },
  "resources": [
    ".kiro/steering/tenets.md",
    ".kiro/steering/architectural_map.md"
  ],
  "tools": {
    "allowed": [
      "read_file",
      "write_file",
      "shell_execute"
    ]
  }
}
```

---

## 3. Kiro Context Steering Layer (`.kiro/steering/`)

Steering markdown configurations establish the strict guardrails, coding expectations, and runtime constraints mixed into model prompt windows during dynamic generation cycles.

### `tenets.md` (System Constraints & MLOps Safeguards)
```markdown
# CodeQualifier System Tenets

1. **Defensive Modification:** The `coder-agent` must never rewrite functional application blocks unless directly requested or required to fix a structural violation.
2. **Compilation Fence:** Any code written or modified must compile and pass integrated syntax verifications successfully before the agent marks its task as complete.
3. **Trace Collection Standard:** Code changes that clear all validation, safety, and testing sweeps must have their prompt-response strings recorded by `mlops/trace_logger.py` to continuously expand fine-tuning datasets.
```

### `coding_standards.md` (Formatting Rules)
```markdown
# Formatting & Coding Standards
* All written or updated Python code must obey strict PEP8 parameters checked explicitly via local `ruff` loops.
* JavaScript / TypeScript must pass project-scoped ESLint parameters.
* Avoid using nested ternary configurations or magic variables. Clear semantic names are strictly required for functional elements.
```

### `architectural_map.md` (Design Updates & Optimization Rules)
```markdown
# Design and Pattern Guidelines

* **Resource Scopes:** When checking or writing code handling heavy operations (like I/O, database sessions, or multi-threading), look for explicit resource cleanup or modern context manager blocks to prevent **Memory Leaks**.
* **Tree Aggregation:** The `logic-agent` must parse file changes through `tools/ast_parser.py` to explicitly locate dead code branches, isolated parameters, or unreachable loops before generating a critique.
```

---

## 4. MLOps Continuums & Automated Verification Loop

The **Kiro CLI Headless API** bridges local tool outputs directly into continuous integration (CI) environments, letting agents function autonomously during code reviews.

```yaml
# CI Pipeline Blueprint: .github/workflows/codequalifier-agent.yml
name: CodeQualifier Automated Agent Run

on:
  pull_request:
    branches: [ main, develop ]

jobs:
  qualify:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Codebase
        uses: actions/checkout@v4

      - name: Install Kiro Engine
        run: curl -fsSL https://cli.kiro.dev/install | bash

      - name: Execute CodeQualifier Agents
        env:
          KIRO_API_KEY: ${{ secrets.KIRO_API_KEY }}
        run: |
          # 1. Check for formatting errors and violations
          kiro-cli chat --agent codequalifier-style-agent --non-interactive "Check formatting violations in this PR branch."
          
          # 2. Check for bugs, memory traps, and dead paths
          kiro-cli chat --agent codequalifier-logic-agent --non-interactive "Inspect the code changes in this PR for wrong logical expressions or leaks."
          
          # 3. Automatically generate missing test blocks for code updates
          kiro-cli chat --agent codequalifier-QA-agent --non-interactive "Identify uncovered code logic and update corresponding unit tests."
```

### ⚙️ How to Provision and Execute Locally

1. Validate your configurations:
   ```bash
   kiro-cli agent validate .kiro/agents/logic-agent.json
   ```
2. Initiate a chat session directly with an agent to analyze your code live:
   ```bash
   kiro-cli chat --agent codequalifier-coder-agent
   ```
