# Sales Pipeline – Interview Exercise

## Scenario

You're joining the data engineering team and have been handed a sales
transformation pipeline. The previous engineer left behind a **partially broken**
and **partially unimplemented** codebase. CI is red and a release is blocked.

Your task is to:

1. **Explore** the repository to understand what the pipeline does.
2. **Run the test suite** – let the failing tests guide your investigation.
3. **Debug and fix** the bugs you find.
4. **Implement** one missing feature.

---

## Project Layout

```
.
├── src/
│   ├── ingestion/
│   │   └── loader.py          # CSV loading utilities
│   ├── transformations/
│   │   └── transforms.py      # Core transformation logic  ← bugs here
│   ├── validation/
│   │   └── validators.py      # Data quality checks
│   └── pipeline.py            # Full pipeline orchestration ← bug here
├── data/raw/sales_data.csv    # Sample input data
└── tests/
    ├── test_transforms.py     # Unit tests for transforms
    ├── test_validators.py     # Unit tests for validators
    └── test_pipeline.py       # Integration tests
```

---

## Getting Started

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the full test suite

```bash
pytest tests/ -v
```

You will see several failures. **Use the test output as your starting point.**

---

## Tasks

### Task 1 — Fix the failing unit tests in `transforms.py`

There are **3 bugs** buried in `src/transformations/transforms.py`.
The failing tests in `tests/test_transforms.py` will point you directly to them.
Read the docstrings carefully — they describe the *intended* behaviour.

### Task 2 — Fix the pipeline ordering bug

`src/pipeline.py` contains a **step-ordering bug** that causes a runtime error
when the full pipeline is executed.
Look at the test failures in `tests/test_pipeline.py` and reason through the
order of operations in `run_pipeline()`.

### Task 3 — Implement the missing feature

`get_customer_tier()` in `src/transformations/transforms.py` raises
`NotImplementedError`. Implement it according to its docstring and make the
corresponding tests in `tests/test_transforms.py` pass.

---

## Acceptance Criteria

All tests must pass with no modifications to any test file:

```bash
pytest tests/ -v
# Target: all tests PASSED
```

---

## Rules

- Do **not** modify any file under `tests/`.
- Do **not** change any public function signatures.
- Each transformation function must be **pure** — it should not mutate
  the DataFrame passed to it (use `.copy()` internally).
