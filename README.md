# AI-CodeQualifier

CodeQualifier Multi-Agent System with MLOps to guard code commits before expert review, with comprehensive support for modern C++ guidelines and industry-standard code review methodologies.

**NOTE**: Need to update the Agent CodeQualifuer with below taks as well, with score or value for gating while code in gerrit
*  AI-Code Review: -1(Nok), +1(Ok)
*  AI-Code Health: -2(Poor), -1(Bad), +1(Ok/good)
*  AI-Signature: -1(Nok), +1(Ok)
*  KPI Impact: -1(Yes), +1 (No)
*  CR: +2 (Ok) 
*  ER/RR: +2 (Ok)

## Current Implementation Status

This repository currently contains two runnable Python surfaces for local code qualification:

- `src/ai_codequalifier/` provides the packaged qualification engine, structured report models, and CLI for gating changes before expert review.
- `tools/ast_parser.py` parses Python via stdlib `ast` and extracts structural nodes for C/C++, JavaScript, TypeScript, and Go.
- `tools/cpp_static_analyzer.py`, `tools/memory_safety_checker.py`, and `tools/concurrency_tracer.py` provide heuristic C/C++ review signals without requiring Clang or Valgrind.
- `tools/dynamic_tracer.py` traces Python entry points with the stdlib `trace` module.
- `mlops/trace_logger.py`, `mlops/metrics_evaluator.py`, and `mlops/cpp_metrics_collector.py` provide local trace logging and report aggregation.
- Tests live under `tests/` and can be run with `PYTHONPATH=src python -m unittest discover -s tests -v`.

The Kiro-specific agents, steering files, and CI workflow shown later in this document remain design targets and are not yet committed in this branch.

## Packaged qualification engine

The packaged MVP validates a change against four qualification rules:

1. automated tests must pass
2. policy score must meet a configurable threshold
3. security findings must be zero
4. required reviewer approvals must be satisfied

The design is intentionally small but scalable:

- `models.py` owns validated request and response models
- `checks.py` contains independent rule functions
- `engine.py` orchestrates checks and can accept new checks later
- `cli.py` exposes a command line interface with debug/error logging

## Current repository tree

```text
AI-CodeQualifier/
├── LICENSE
├── IMPLEMENTATION_REVIEW.md
├── README.md
├── mlops/
│   ├── __init__.py
│   ├── cpp_metrics_collector.py
│   ├── metrics_evaluator.py
│   ├── trace_logger.py
│   └── train_dataset_schema.json
├── pyproject.toml
├── requirements.txt
├── src/
│   └── ai_codequalifier/
│       ├── __init__.py
│       ├── __main__.py
│       ├── checks.py
│       ├── cli.py
│       ├── engine.py
│       └── models.py
├── setup.sh
├── tests/
│   ├── __init__.py
│   ├── cpp_test_fixtures/
│   │   └── sample.cpp
│   ├── integration_tests/
│   │   └── __init__.py
│   ├── test_engine.py
│   └── unit_tests/
│       ├── __init__.py
│       ├── test_ast_parser.py
│       ├── test_cpp_tooling.py
│       └── test_trace_and_metrics.py
└── tools/
    ├── __init__.py
    ├── ast_parser.py
    ├── concurrency_tracer.py
    ├── cpp_static_analyzer.py
    ├── dynamic_tracer.py
    └── memory_safety_checker.py
```

## Run the project

From the repository root:

```bash
python -m compileall src tests
PYTHONPATH=src python -m unittest discover -s tests -v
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

# CodeQualifier Platform Architecture (Kiro-CLI Native Design)
* This document details the system design for **CodeQualifier**, an automated code-integrity platform operating on top of the **Kiro CLI 2.0 Agentic Framework**. 
* It establishes a specialized multi-agent mesh linked together by deterministic tool hooks and structured MLOps validation loops.
* Supports multi-language code review with deep C++ analysis capabilities aligned with Google C++ Style Guide, CppCoreGuidelines, and CERT C++ rules.

---

## 1. Repository Structure

### Current branch layout

```text
AI-CodeQualifier/
├── src/
│   └── ai_codequalifier/
│       ├── __init__.py
│       ├── __main__.py
│       ├── checks.py
│       ├── cli.py
│       ├── engine.py
│       └── models.py
├── tools/
│   ├── ast_parser.py
│   ├── cpp_static_analyzer.py
│   ├── memory_safety_checker.py
│   ├── concurrency_tracer.py
│   └── dynamic_tracer.py
├── mlops/
│   ├── metrics_evaluator.py
│   ├── trace_logger.py
│   ├── cpp_metrics_collector.py
│   └── train_dataset_schema.json
├── tests/
│   ├── unit_tests/
│   ├── integration_tests/
│   └── cpp_test_fixtures/
├── pyproject.toml
├── requirements.txt
├── setup.sh
└── README.md
```

### Target architecture

The CodeQualifier ecosystem separates configurations, prompt-steering modules, validation scripts, and automated evaluation trackers into a clean, scannable layout:

```text
codequalifier-kiro-root/
├── .kiro/
│   ├── agents/
│   │   ├── style-agent.json              # Coding Style & Syntax Violations
│   │   ├── logic-agent.json              # Logical Checks, Memory Safety, & Dead Code
│   │   ├── coder-agent.json              # Code Generation & Structural Updates
│   │   ├── qa-agent.json                 # Test Coverage & Quality Assurance
│   │   └── cpp-safety-agent.json         # C++-specific memory & concurrency analysis
│   └── steering/
│       ├── tenets.md                     # Core system constraints & safeguards
│       ├── coding_standards.md           # Language-specific formatting & style rules
│       ├── cpp_guidelines.md             # C++ style, memory, and design patterns
│       ├── concurrency_rules.md          # Thread-safety and async patterns
│       └── architectural_map.md          # Design patterns & optimization strategies
├── tools/
│   ├── ast_parser.py                     # Multi-language AST parser
│   ├── cpp_static_analyzer.py            # Clang-based static analysis integration
│   ├── memory_safety_checker.py          # Dynamic memory leak detection & valgrind hooks
│   ├── concurrency_tracer.py             # Thread safety & race condition analyzer
│   └── dynamic_tracer.py                 # Runtime execution profiler
├── mlops/
│   ├── metrics_evaluator.py              # Compilation, testing, & LLM safety validation
│   ├── trace_logger.py                   # High-confidence trace capture for model training
│   ├── cpp_metrics_collector.py          # C++-specific metrics (coverage, complexity)
│   └── train_dataset_schema.json         # Fine-tuning dataset schema
├── tests/
│   ├── unit_tests/                       # Agent output validation tests
│   ├── integration_tests/                # End-to-end workflow tests
│   └── cpp_test_fixtures/                # C++ code samples for validation
├── requirements.txt                      # Dependencies for tools & analyzers
├── setup.sh                              # Environment initialization script
└── README.md                             # Developer setup & execution guide
```

---

## 2. Kiro Agent Manifest Configurations (`.kiro/agents/`)

Kiro uses declarative JSON manifests to instantiate agents with sandbox permissions, model allocations, and runtime hyperparameters. Each agent targets specific code review dimensions.

### A. `style-agent.json` (Coding Style & Syntax Violations)
```json
{
  "name": "codequalifier-style-agent",
  "version": "1.0.0",
  "description": "Enforces formatting, syntax rules, and style violations across Python, JavaScript, C++, and Go.",
  "model": "fine-tuned-llama3-8b-style-v1.2",
  "inference_parameters": {
    "temperature": 0.1,
    "max_tokens": 1024,
    "top_p": 0.95
  },
  "resources": [
    ".kiro/steering/tenets.md",
    ".kiro/steering/coding_standards.md",
    ".kiro/steering/cpp_guidelines.md"
  ],
  "tools": {
    "allowed": [
      "read_file",
      "write_file",
      "shell_execute",
      "lint_cpp",
      "lint_python",
      "format_check"
    ],
    "pre_approved": [
      "read_file",
      "lint_cpp",
      "lint_python",
      "format_check"
    ]
  },
  "env": {
    "CLANG_FORMAT_CONFIG": ".clang-format",
    "CPPLINT_CHECKS": "build,readability,runtime",
    "PYTHON_LINTER": "ruff",
    "INCLUDE_WARNINGS": "true"
  }
}
```

### B. `logic-agent.json` (Logical Correctness & Code Safety)
```json
{
  "name": "codequalifier-logic-agent",
  "version": "1.0.0",
  "description": "Scans AST patterns to identify logical errors, potential issues, and dead code across all supported languages.",
  "model": "deepseek-coder-instruct-v2-prod",
  "inference_parameters": {
    "temperature": 0.0,
    "max_tokens": 4096,
    "top_p": 1.0
  },
  "resources": [
    ".kiro/steering/tenets.md",
    ".kiro/steering/architectural_map.md",
    ".kiro/steering/cpp_guidelines.md"
  ],
  "tools": {
    "allowed": [
      "shell_execute",
      "read_file",
      "write_file",
      "static_analyze_cpp",
      "run_clang_tidy",
      "check_deadcode"
    ],
    "pre_approved": [
      "read_file",
      "static_analyze_cpp",
      "run_clang_tidy",
      "check_deadcode"
    ]
  },
  "env": {
    "TRACER_PATH": "tools/dynamic_tracer.py",
    "STATIC_ANALYZER_PATH": "tools/cpp_static_analyzer.py",
    "CLANG_TIDY_CHECKS": "readability-*,performance-*,modernize-*",
    "MAX_COMPLEXITY": "10"
  }
}
```

### C. `cpp-safety-agent.json` (C++-Specific Memory & Concurrency Safety)
```json
{
  "name": "codequalifier-cpp-safety-agent",
  "version": "1.0.0",
  "description": "Specialized C++ agent for memory safety, resource management, concurrency issues, and RAII compliance.",
  "model": "fine-tuned-deepseek-cpp-specialist-v1.0",
  "inference_parameters": {
    "temperature": 0.0,
    "max_tokens": 6144,
    "top_p": 1.0
  },
  "resources": [
    ".kiro/steering/tenets.md",
    ".kiro/steering/cpp_guidelines.md",
    ".kiro/steering/concurrency_rules.md"
  ],
  "tools": {
    "allowed": [
      "read_file",
      "shell_execute",
      "memory_check",
      "thread_analyze",
      "lifetime_check",
      "valgrind_check",
      "sanitizer_run"
    ],
    "pre_approved": [
      "read_file",
      "memory_check",
      "thread_analyze",
      "lifetime_check"
    ]
  },
  "env": {
    "MEMORY_SAFETY_CHECKER": "tools/memory_safety_checker.py",
    "CONCURRENCY_TRACER": "tools/concurrency_tracer.py",
    "SANITIZERS": "address,memory,thread,undefined",
    "CHECK_SMART_POINTERS": "true",
    "CHECK_RAII": "true",
    "VALGRIND_ENABLED": "true"
  }
}
```

### D. `coder-agent.json` (Code Generation & Structural Updates)
```json
{
  "name": "codequalifier-coder-agent",
  "version": "1.0.0",
  "description": "Automates code generation, refactoring, and structural updates while maintaining safety standards.",
  "model": "gpt-4o-2024-05-13",
  "inference_parameters": {
    "temperature": 0.3,
    "max_tokens": 4096,
    "top_p": 0.95
  },
  "resources": [
    ".kiro/steering/tenets.md",
    ".kiro/steering/coding_standards.md",
    ".kiro/steering/cpp_guidelines.md",
    ".kiro/steering/architectural_map.md"
  ],
  "tools": {
    "allowed": [
      "read_file",
      "write_file",
      "shell_execute",
      "compile_check",
      "lint_check"
    ]
  },
  "safety_gates": {
    "requires_compilation": true,
    "requires_lint_pass": true,
    "max_changes_per_file": 100,
    "forbid_unsafe_patterns": true
  }
}
```

### E. `qa-agent.json` (Test Coverage & Quality Assurance)
```json
{
  "name": "codequalifier-qa-agent",
  "version": "1.0.0",
  "description": "Identifies coverage gaps and generates unit tests, integration tests, and edge-case scenarios.",
  "model": "fine-tuned-codellama-13b-tests-v4.0",
  "inference_parameters": {
    "temperature": 0.2,
    "max_tokens": 3000
  },
  "resources": [
    ".kiro/steering/tenets.md",
    ".kiro/steering/architectural_map.md",
    ".kiro/steering/cpp_guidelines.md"
  ],
  "tools": {
    "allowed": [
      "read_file",
      "write_file",
      "shell_execute",
      "run_tests",
      "measure_coverage"
    ]
  },
  "test_config": {
    "min_coverage": 85,
    "frameworks": ["gtest", "catch2", "pytest", "jest"],
    "include_edge_cases": true,
    "include_concurrency_tests": true
  }
}
```

---

## 3. Kiro Context Steering Layer (`.kiro/steering/`)

Steering configurations establish strict guardrails and coding expectations injected into model prompts during generation. Each file addresses specific review dimensions.

### `tenets.md` (System Constraints & MLOps Safeguards)
```markdown
# CodeQualifier System Tenets

## Core Safety Principles

1. **Defensive Modification:** The `coder-agent` must never rewrite functional application blocks unless directly requested or required to fix a violation.

2. **Compilation Fence:** All code written or modified must compile successfully and pass integrated syntax verifications before marking completion.

3. **Zero Unsafe Pointer Arithmetic:** C++ code must use smart pointers (unique_ptr, shared_ptr) or containers for memory management. Raw pointers only in documented legacy code.

4. **Explicit Resource Management:** All resources (memory, files, locks) must be explicitly cleaned up using RAII principles or context managers.

5. **Trace Collection Standard:** Code changes that clear all validation, safety, and testing sweeps must be recorded by `mlops/trace_logger.py` for continuous model improvement.

6. **Concurrency Safety:** Any multi-threaded code must use thread-safe primitives (atomic, mutex, lock_guard) and pass thread sanitizers without warnings.

7. **Compilation Warnings as Errors:** All compiler warnings must be eliminated. -Wall -Wextra -Wpedantic must pass clean for C++ code.

## Agent Behavioral Constraints

- **Style-Agent:** Limited to formatting and syntax checks. Cannot modify logic.
- **Logic-Agent:** Read-only analysis. Generates reports and recommendations only.
- **CPP-Safety-Agent:** May suggest but not implement fixes for memory/concurrency issues.
- **Coder-Agent:** Full write access after all safety gates pass.
- **QA-Agent:** Can write tests but must not modify application code.
```

### `coding_standards.md` (Language-Specific Formatting Rules)
```markdown
# Formatting & Coding Standards

## General Rules

- Maximum line length: 100 characters (120 for comments/URLs)
- Indentation: 2 spaces (configurable per-project)
- No trailing whitespace
- Use meaningful variable names (no single-letter except loop counters)
- Avoid magic numbers; define as named constants

## Python Code Standards

- PEP 8 compliance enforced via `ruff`
- Type hints required for function signatures
- Docstrings required for all public functions
- Use f-strings instead of % formatting
- Maximum function length: 50 lines

## C++ Code Standards

- Use clang-format with Google style
- 2-space indentation
- `CamelCase` for classes, `snake_case` for variables/functions
- Private members prefix: `_private_member_`
- const-correctness enforced
- Avoid C-style casts; use `static_cast`, `dynamic_cast`
- Modern C++17/20 features preferred

## JavaScript/TypeScript Standards

- ESLint configuration enforced
- Strict null checks enabled
- No `any` types (use `unknown` with type guards)
- Async/await preferred over promises
- JSDoc comments for public APIs

## Formatting Enforcement

```bash
# C++
clang-format -i <file>
clang-tidy <file> -- -checks='readability-*,modernize-*'

# Python
ruff format <file>
ruff check <file>

# TypeScript
eslint --fix <file>
```
```

### `cpp_guidelines.md` (C++ Style, Memory & Design Patterns)
```markdown
# Modern C++ Code Review Guidelines

## Core Language Principles

### Memory Management
- **Smart Pointers Only:** Use `std::unique_ptr` for exclusive ownership, `std::shared_ptr` for shared ownership
- **RAII Compliance:** All resources (files, sockets, locks) must be held by RAII objects
- **Zero Manual delete/new:** Raw pointers only for non-owning observation
- **Move Semantics:** Implement move constructors/assignment for large objects
- **Exception Safety:** Provide strong exception guarantees using noexcept where appropriate

### Type Safety
- **const-Correctness:** Mark functions const when they don't modify state
- **Explicit Conversions:** Avoid implicit conversions; use explicit cast operators
- **Type Aliases:** Use `using` over `typedef` for readability
- **Enums:** Use `enum class` for type safety, not unscoped enums

### Function Design
- **Single Responsibility:** Each function should have one clear purpose
- **Pure Functions:** Prefer functions without side effects
- **Input Validation:** Check preconditions explicitly; use assertions for internal invariants
- **Return Values:** Prefer return values over output parameters
- **Use std::optional:** For functions that may fail to compute a value

### Naming Conventions
- Classes & types: `PascalCase`
- Functions & variables: `snake_case`
- Constants: `UPPER_CASE` for compile-time constants
- Macros: Avoid; use constexpr instead
- Template parameters: UPPERCASE or descriptive names

## Common Issues & Solutions

### Memory Leaks
```cpp
// ❌ Bad
MyClass* obj = new MyClass();
// ... (might throw exception)
delete obj;  // May never execute

// ✅ Good
auto obj = std::make_unique<MyClass>();
// Auto-cleanup via RAII
```

### Move Semantics
```cpp
// ❌ Bad
void setData(std::vector<int> data) { _data = data; }

// ✅ Good
void setData(std::vector<int> data) { _data = std::move(data); }
```

### Thread-Safe Singleton
```cpp
// ✅ Best: Meyer's Singleton (thread-safe by default in C++11+)
static MyClass& getInstance() {
    static MyClass instance;
    return instance;
}
```

### Exception Safety
```cpp
// ✅ Good: Strong exception guarantee
void update(const Data& newData) {
    Data backup = _data;
    try {
        _data = newData;
        validateData(_data);  // May throw
    } catch (...) {
        _data = backup;  // Roll back
        throw;
    }
}
```

## Design Patterns in Modern C++

- **PIMPL (Pointer to Implementation):** Hide implementation details
- **CRTP (Curiously Recurring Template Pattern):** Static polymorphism without virtual overhead
- **Policy-Based Design:** Template-based customization
- **Factory Pattern:** Use factory functions instead of factory classes
- **Dependency Injection:** Accept dependencies via constructor, not singletons

## Performance Considerations

- Avoid unnecessary copies; prefer move semantics
- Use `string_view` for read-only string parameters
- Reserve capacity for containers before population
- Avoid virtual function calls in hot paths
- Use `constexpr` for compile-time computation

## Testing Requirements

- Minimum 85% code coverage for all new code
- Unit tests for all public interfaces
- Edge case tests (boundary values, empty collections, nullptrs)
- Integration tests for multi-component interactions
- Thread sanitizer tests for concurrent code
```

### `concurrency_rules.md` (Thread-Safety & Async Patterns)
```markdown
# Concurrency & Thread-Safety Guidelines

## Thread-Safe Data Structures

### Synchronization Primitives
- **std::mutex:** Basic mutual exclusion
- **std::recursive_mutex:** When same thread may reacquire lock
- **std::shared_mutex:** For reader-writer scenarios
- **std::atomic<T>:** For simple atomic values
- **std::condition_variable:** For waiting on conditions

### Lock Management
```cpp
// ✅ Good: RAII-based locking
{
    std::lock_guard<std::mutex> lock(_mutex);
    // Critical section
}  // Lock automatically released

// ✅ Better: std::unique_lock for flexibility
{
    std::unique_lock<std::mutex> lock(_mutex);
    _cv.wait(lock, [this]{ return _ready; });
    // Access shared data
}

// ❌ Avoid: Manual lock management
_mutex.lock();
// ... code that might throw
_mutex.unlock();  // May not execute
```

### Race Condition Detection
- Run code with ThreadSanitizer: `-fsanitize=thread`
- Use `std::atomic` for shared flags
- Avoid double-checked locking pattern (unless using atomics correctly)

### Deadlock Prevention
- Always acquire locks in the same order across threads
- Use lock-free data structures where possible
- Set timeouts on blocking operations
- Consider using `std::async` instead of manual threads

## Asynchronous Programming

### std::async vs Manual Threads
```cpp
// ✅ Preferred: std::async
auto future = std::async(std::launch::async, computeValue);
int result = future.get();  // Automatic exception propagation

// Avoid: Manual thread management without good reason
std::thread t(computeValue);
t.join();
```

### Future & Promise Patterns
- Use `std::promise` and `std::future` for producer-consumer patterns
- Always call `.get()` or `.wait()` on futures
- Handle exceptions in futures explicitly

## Testing Concurrent Code
- ThreadSanitizer for race detection
- AddressSanitizer for memory errors in concurrent context
- Stress tests with high thread counts
- Use gtest fixtures for concurrent test isolation
```

### `architectural_map.md` (Design Patterns & Optimization)
```markdown
# Design & Architectural Patterns

## Resource Management Patterns

### RAII (Resource Acquisition Is Initialization)
Every resource (memory, file, lock, connection) should be bound to object lifetime:
- Constructor: Acquire resource
- Destructor: Release resource
- No manual cleanup needed

### Const-Correctness
- Methods that don't modify state: `const`
- Parameters that aren't modified: `const` references
- Return values that shouldn't be modified: `const`

### Pimpl Pattern
Use pointer-to-implementation to hide details and reduce compilation dependencies.

## Performance Optimization

### Code Review Checklist
1. **Algorithmic Complexity:** O(n²) algorithms acceptable only for small datasets
2. **Memory Usage:** Avoid unnecessary allocations in loops
3. **Cache Locality:** Keep related data together
4. **SIMD Opportunities:** Vectorizable patterns should use SIMD libraries
5. **Compile-Time Computation:** Use constexpr for known values

### Benchmarking Requirements
- New performance-critical code requires benchmarks
- Regressions vs. baseline must be documented
- Profile before optimizing

## Design Review Checklist

- [ ] Single Responsibility Principle
- [ ] Open/Closed Principle (open for extension, closed for modification)
- [ ] Liskov Substitution Principle
- [ ] Interface Segregation Principle
- [ ] Dependency Inversion Principle

## Common Anti-Patterns to Avoid

- **God Objects:** Classes with too many responsibilities
- **Primitive Obsession:** Overuse of raw types instead of value objects
- **Feature Envy:** Classes using another class's internals excessively
- **Data Classes:** Classes that are just data containers without behavior
- **Global State:** Singletons and static variables for mutable state
```

---

## 4. Multi-Language Analysis & MLOps Validation Loop

### Tool Integration Architecture

CodeQualifier integrates industry-standard analysis tools:

#### C++ Static Analysis
```python
# tools/cpp_static_analyzer.py
# Integration with:
# - Clang Static Analyzer (AST-based)
# - Clang-Tidy (linting + refactoring suggestions)
# - LLVM Sanitizers (UBSan, ASan, MSan, TSan)
# - Valgrind (memory profiling)
# - cppcheck (additional checks)

from subprocess import run
import json

def analyze_cpp_file(filepath):
    """Run comprehensive C++ analysis"""
    results = {
        'static_analysis': run_clang_analyzer(filepath),
        'clang_tidy': run_clang_tidy(filepath),
        'memory_safety': run_memory_checker(filepath),
        'thread_safety': run_thread_sanitizer(filepath)
    }
    return results
```

#### Memory Safety Checking
```python
# tools/memory_safety_checker.py
# Detects:
# - Memory leaks
# - Use-after-free
# - Double-free
# - Buffer overflows
# - Invalid pointer access

def check_memory_safety(cpp_files):
    """Run AddressSanitizer + Valgrind"""
    # Compile with -fsanitize=address
    # Execute test suite
    # Parse sanitizer output
    pass
```

#### Concurrency Analysis
```python
# tools/concurrency_tracer.py
# Detects:
# - Data races
# - Deadlocks
# - Lock ordering violations
# - Use-after-free in threaded context

def analyze_concurrency(cpp_files):
    """Run ThreadSanitizer"""
    # Compile with -fsanitize=thread
    # Execute tests
    # Parse race detection output
    pass
```

### CI/CD Pipeline Integration

```yaml
# .github/workflows/codequalifier-agent.yml
name: CodeQualifier Automated Multi-Agent Review

on:
  pull_request:
    branches: [ main, develop ]
  push:
    branches: [ main ]

jobs:
  codequalifier:
    runs-on: ubuntu-latest
    container:
      image: ubuntu:22.04
      options: --cap-add=SYS_PTRACE

    steps:
      - name: Checkout Code
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Setup Environment
        run: |
          apt-get update
          apt-get install -y build-essential clang clang-tidy llvm valgrind python3-pip
          pip3 install -r requirements.txt

      - name: Install Kiro Engine
        run: curl -fsSL https://cli.kiro.dev/install | bash

      - name: Run Style Agent
        env:
          KIRO_API_KEY: ${{ secrets.KIRO_API_KEY }}
        run: |
          kiro-cli chat --agent codequalifier-style-agent \
            --non-interactive "Analyze code formatting and style violations"

      - name: Run Logic Agent
        env:
          KIRO_API_KEY: ${{ secrets.KIRO_API_KEY }}
        run: |
          kiro-cli chat --agent codequalifier-logic-agent \
            --non-interactive "Check for logical errors and dead code patterns"

      - name: Run C++ Safety Agent (if C++ changes detected)
        env:
          KIRO_API_KEY: ${{ secrets.KIRO_API_KEY }}
        run: |
          if git diff origin/main..HEAD --name-only | grep -E '\.(cpp|cc|cxx|h|hpp)$'; then
            kiro-cli chat --agent codequalifier-cpp-safety-agent \
              --non-interactive "Analyze C++ memory safety, RAII compliance, and thread safety"
          fi

      - name: Compile Check
        run: |
          mkdir -p build && cd build
          cmake ..
          make -j$(nproc)

      - name: Run Tests with Sanitizers
        env:
          ASAN_OPTIONS: detect_leaks=1:halt_on_error=1
          TSAN_OPTIONS: halt_on_error=1
        run: |
          cd build
          ctest --output-on-failure

      - name: Run QA Agent
        env:
          KIRO_API_KEY: ${{ secrets.KIRO_API_KEY }}
        run: |
          kiro-cli chat --agent codequalifier-qa-agent \
            --non-interactive "Identify coverage gaps and suggest test improvements"

      - name: Generate Report
        run: python3 mlops/metrics_evaluator.py codequalifier-report.json trace-log.jsonl --output-format markdown

      - name: Post Results to PR
        if: github.event_name == 'pull_request'
        uses: actions/github-script@v7
        with:
          script: |
            const report = require('./codequalifier-report.json');
            github.rest.issues.createComment({
              issue_number: context.issue.number,
              owner: context.repo.owner,
              repo: context.repo.repo,
              body: report.summary
            });
```

---

## 5. Getting Started

### Prerequisites
- Python 3.9+
- C++ compiler (optional, only if you want to inspect real C/C++ sources locally)
- Kiro CLI 2.0+ (not required for the current MVP in this branch)
- Docker (optional, for future isolated analysis flows)

### Installation

```bash
# Clone repository
git clone https://github.com/rajibdash/AI-CodeQualifier.git
cd AI-CodeQualifier

# Run setup script
./setup.sh

# Activate the virtual environment created by setup.sh
source .venv/bin/activate

# Run the current test suite
python -m unittest discover -s tests -v

# Parse a sample C++ fixture
python tools/ast_parser.py tests/cpp_test_fixtures/sample.cpp --pretty

# Run heuristic C++ review checks
python tools/cpp_static_analyzer.py tests/cpp_test_fixtures/sample.cpp --pretty
python tools/memory_safety_checker.py tests/cpp_test_fixtures/sample.cpp --pretty
python tools/concurrency_tracer.py tests/cpp_test_fixtures/sample.cpp --pretty
```

### Configuration

The current MVP does not require `.kiro-config.yaml`. The following example remains a future integration target once `.kiro/` manifests and runtime wiring are added:

**Create `.kiro-config.yaml` in your repository:**
```yaml
codequalifier:
  language: cpp
  cpp_standard: 17
  clang_format_style: google
  min_coverage: 85
  enable_sanitizers: [address, memory, thread, undefined]
  agents:
    - codequalifier-style-agent
    - codequalifier-logic-agent
    - codequalifier-cpp-safety-agent
    - codequalifier-qa-agent
```

### Local Usage

**Current MVP commands:**
```bash
# Parse a Python file
python tools/ast_parser.py tools/ast_parser.py --pretty

# Aggregate local analyzer output
python mlops/metrics_evaluator.py report.json trace.jsonl --output-format markdown

# Trace a Python script
python tools/dynamic_tracer.py tools/ast_parser.py -- --help
```

**Future Kiro-oriented workflow (not yet available in this branch):**
```bash
# Full PR analysis
kiro-cli chat --agent codequalifier-logic-agent \
  --non-interactive "Review all changes in this PR for logical issues"

# Generate test suggestions
kiro-cli chat --agent codequalifier-qa-agent \
  --non-interactive "Suggest missing tests for modified functions"

# Validate agent configurations
kiro-cli agent validate .kiro/agents/cpp-safety-agent.json
```

### Advanced: Using the API

```python
import kiro_client
import json

# Initialize client
client = kiro_client.KiroClient(api_key="YOUR_KIRO_API_KEY")

# Analyze file with multiple agents
agents = ["style-agent", "logic-agent", "cpp-safety-agent"]
results = {}

for agent_name in agents:
    response = client.analyze(
        agent_name=agent_name,
        code_path="src/myfile.cpp",
        language="cpp"
    )
    results[agent_name] = response.findings

# Process results
print(json.dumps(results, indent=2))
```

---

## 6. Best Practices & Common Patterns

### Code Review Workflow
1. **Author** pushes PR with code changes
2. **Style-Agent** runs: checks formatting, naming, syntax
3. **Logic-Agent** runs: detects logical errors, dead code
4. **CPP-Safety-Agent** runs (if C++): memory, threading, RAII
5. **Build System** runs: compilation, warnings
6. **QA-Agent** runs: tests, coverage analysis
7. **Coder-Agent** (optional): applies suggested fixes
8. **Human Review** validates recommendations

### Recommended Agent Chains
```
For C++ Projects:
  style-agent → logic-agent → cpp-safety-agent → qa-agent

For Python Projects:
  style-agent → logic-agent → qa-agent

For Mixed Codebases:
  style-agent → logic-agent → (cpp-safety-agent if C++) → qa-agent
```

---

## 7. Troubleshooting & FAQ

**Q: How do I handle legacy code that violates guidelines?**
A: Use configuration overrides in `.kiro-config.yaml` to exclude paths or rules for legacy code, while enforcing standards for new code.

**Q: Can agents fix code automatically?**
A: Only the `coder-agent` can modify code, and only after all safety checks pass. Style-Agent and Logic-Agent are read-only.

**Q: How are ThreadSanitizer warnings handled?**
A: The cpp-safety-agent treats ThreadSanitizer warnings as blocking issues. Fix data races before merging.

**Q: Can I customize the C++ guidelines?**
A: Yes, edit `.kiro/steering/cpp_guidelines.md` and update agent resource references.

---

## 8. Support & Contributing

For issues, feature requests, or contributions:
- **GitHub Issues:** https://github.com/rajibdash/AI-CodeQualifier/issues
- **Documentation:** https://github.com/rajibdash/AI-CodeQualifier/wiki
- **Contributing:** See CONTRIBUTING.md

---

**Last Updated:** September 2026
**Version:** 2.0.0
