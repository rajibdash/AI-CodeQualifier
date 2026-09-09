# AI-CodeQualifier

AI-CodeQualifier is a small, extensible Python service that evaluates whether a Gerrit
change is ready for expert review.

## Project tree

```text
AI-CodeQualifier/
├── LICENSE
├── README.md
├── pyproject.toml
├── src/
│   └── ai_codequalifier/
│       ├── __init__.py
│       ├── __main__.py
│       ├── checks.py
│       ├── cli.py
│       ├── engine.py
│       └── models.py
└── tests/
    └── test_engine.py
```

## What the project does

The current implementation validates a change against four qualification rules:

1. automated tests must pass
2. policy score must meet a configurable threshold
3. security findings must be zero
4. required reviewer approvals must be satisfied

The design is intentionally small but scalable:

- `models.py` owns validated request and response models
- `checks.py` contains independent rule functions
- `engine.py` orchestrates checks and can accept new checks later
- `cli.py` exposes a command line interface with debug/error logging

## Run the project

From the repository root:

```bash
python -m compileall src tests
python -m unittest discover -s tests
PYTHONPATH=src python -m ai_codequalifier \
  --change-id I123456 \
  --tests-passed \
  --policy-score 85 \
  --security-findings 0 \
  --required-reviewers 2 \
  --approvals 2
```

To print debug traces while evaluating a change:

```bash
PYTHONPATH=src python -m ai_codequalifier \
  --debug \
  --change-id I123456 \
  --tests-passed \
  --policy-score 85 \
  --security-findings 0 \
  --required-reviewers 2 \
  --approvals 2
```

## Example output

```json
{
  "approved": true,
  "change_id": "I123456",
  "failed_checks": [],
  "results": [
    {
      "message": "Automated tests passed.",
      "name": "automated_tests",
      "passed": true
    }
  ]
}
```

## Validation notes

- All command syntax above has been verified in this repository.
- The test suite covers every pass/fail combination of the supported rules plus input validation.
- `python -m compileall src tests` confirms the project has no Python compilation issues.
