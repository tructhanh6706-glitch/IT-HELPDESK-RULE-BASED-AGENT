# Explainable IT Helpdesk – Rule-Based Agent

<p align="center">
  <strong>An Explainable AI System for IT Troubleshooting Using Horn First-Order Logic</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python" alt="Python"/>
  <img src="https://img.shields.io/badge/AI-Rule--Based%20Reasoning-purple" alt="Rule-Based AI"/>
  <img src="https://img.shields.io/badge/Logic-Horn%20FOL-orange" alt="Horn FOL"/>
  <img src="https://img.shields.io/badge/Project-P06-green" alt="Project P06"/>
  <img src="https://img.shields.io/badge/Status-Core%20Complete-brightgreen" alt="Status"/>
</p>

---

## 1. Introduction

**Explainable IT Helpdesk** is a rule-based intelligent troubleshooting system designed to assist users and IT support teams in identifying potential technical issues through logical reasoning.

In real-world IT support environments, users often report technical symptoms such as:

- Unable to access the Internet.
- Connected to Wi-Fi but no Internet connection.
- DNS resolution failures.
- Unreachable network gateways.
- Network connection timeouts.

Identifying the potential causes of these problems requires analyzing multiple symptoms and applying predefined troubleshooting knowledge.

This project addresses that challenge by developing an IT Helpdesk Rule-Based Agent based on **Horn First-Order Logic (FOL)**.

The system receives incident information, matches it against a Knowledge Base, applies logical inference algorithms, and generates potential diagnoses, troubleshooting recommendations, and ticket classifications.

Unlike Machine Learning-based prediction systems, the project uses explicitly defined logical rules and self-implemented inference algorithms. This enables transparent, traceable, and explainable reasoning.

## 2. Project Objectives

The project focuses on four primary objectives:

- **Knowledge Representation:** Represent IT troubleshooting knowledge using Predicates, Facts, and Definite Horn Clauses.
- **Logical Inference:** Implement Unification, Substitution, Forward Chaining, and Backward Chaining.
- **Explainable Reasoning:** Trace the Facts, Rules, and substitutions responsible for each conclusion.
- **Performance Evaluation:** Test and compare Forward Chaining and Backward Chaining under different scenarios.

## 3. Core Features

### 3.1. Knowledge Base Management

- Store and organize IT-related Predicates, Facts, and Rules.
- Represent technical symptoms, devices, and support tickets.
- Support DNS, Gateway, Wi-Fi, and Network Timeout scenarios.
- Validate logical rules and detect unsafe rules.
- Update the Knowledge Base with new Facts.

### 3.2. Horn Logic Parser

- Parse logical expressions and Horn Rules.
- Identify Predicate names, Variables, and Constants.
- Separate Rule Bodies and Heads.
- Validate logical syntax and rule structures.
- Handle invalid expressions and syntax errors.

### 3.3. Unification and Substitution

- Implement the Unification algorithm to find the Most General Unifier (MGU).
- Match logical terms and Predicates.
- Handle multiple variables and constant conflicts.
- Apply substitutions consistently across Predicates, Rules, and Queries.
- Support substitution composition.
- Standardize variables apart to prevent naming conflicts.

### 3.4. Forward Chaining

A data-driven inference strategy that starts with known Facts and repeatedly applies matching Rules to derive new Facts.

Key capabilities:

- Match Rule conditions against existing Facts.
- Apply Unification and Substitution.
- Generate new logical conclusions.
- Prevent duplicate Facts.
- Detect and prevent inference loops.
- Continue inference until reaching a fixed point.

### 3.5. Backward Chaining (SLD Resolution)

A goal-driven inference strategy that starts from a user query and searches for Facts and Rules that can prove the requested goal.

Key capabilities:

- Resolve queries against known Facts.
- Recursively explore applicable Rules.
- Apply SLD Resolution.
- Support variable-based queries.
- Return multiple valid solutions.
- Handle cyclic dependencies and inference failures.

### 3.6. Explainable Inference

The system provides reasoning traces to explain why a conclusion was generated.

- Record the Rules activated during inference.
- Identify supporting Facts.
- Track variable substitutions.
- Generate inference traces and proof trees.
- Preserve the provenance of derived Facts.

### 3.7. Query Processing

- Accept logical queries.
- Validate query expressions.
- Execute Forward or Backward Chaining.
- Return inference results in JSON format.
- Distinguish PROVED, UNKNOWN, TIMEOUT, and OUT_OF_MEMORY states.

### 3.8. Explainable Smart Ticket Triage

- Accept a ticket ID, device ID, and observed symptom facts.
- Infer the responsible support team, diagnostic hypotheses, and recommended actions from the Knowledge Base.
- Include proof trees, supporting facts, and rule IDs for each result; recommendations are hypotheses, not confirmed root causes.

### 3.9. Testing and Performance Evaluation

Evaluate the correctness and efficiency of both inference strategies using:

- Rule Activations.
- Attempted Unifications.
- Derived Facts.
- Query Latency.
- Peak Memory.

The project also includes scenario-based testing for missing information, duplicate conclusions, cyclic rules, variable queries, and Knowledge Base updates.

## 4. System Architecture

The system follows a modular architecture that separates logical representation, parsing, inference, explanation, and evaluation.

```text
                    USER INPUT (JSON)
                           |
                           v
                  +------------------+
                  |   Horn Parser    |
                  +------------------+
                           |
                           v
                  +------------------+
                  |  Knowledge Base  |
                  +------------------+
                           |
                  +--------+--------+
                  |                 |
                  v                 v
          +---------------+ +----------------+
          | Forward       | | Backward       |
          | Chaining      | | Chaining (SLD) |
          +---------------+ +----------------+
                  |                 |
                  +--------+--------+
                           |
                           v
                  +------------------+
                  | Unification &    |
                  | Substitution     |
                  +------------------+
                           |
                           v
                  +------------------+
                  | Explanation      |
                  | & Proof Tree     |
                  +------------------+
                           |
                           v
                  +------------------+
                  | Query Processing |
                  +------------------+
                           |
                           v
                     JSON OUTPUT
```

## 5. Logical Reasoning

### 5.1. Knowledge Representation

The system represents IT troubleshooting knowledge using Predicates, Facts, and Definite Horn Clauses.

Example Facts:

```prolog
NoInternet(PC01).
WifiAssociated(PC01).
GatewayUnreachable(PC01).
Ticket(T1, PC01).
```

Example Rule (variables start with `?`):

```prolog
NoInternet(?x) AND WifiAssociated(?x)
AND GatewayUnreachable(?x)
-> SuspectGatewayIssue(?x).
```

### 5.2. Unification

Unification determines whether two logical expressions can be made identical through variable substitution.

Example:

```text
WifiAssociated(?x)
WifiAssociated(PC01)
```

Result:

```python
{
    "?x": "PC01"
}
```

### 5.3. Substitution

Substitution applies variable bindings consistently to logical expressions.

```python
theta = {"?x": "PC01"}
```

Input:

```text
NoInternet(?x)
```

Output:

```text
NoInternet(PC01)
```

### 5.4. Forward Chaining Example

Given the following Facts:

```prolog
NoInternet(PC01).
WifiAssociated(PC01).
GatewayUnreachable(PC01).
Ticket(T1, PC01).
```

And Rules:

```prolog
NoInternet(?x) AND WifiAssociated(?x)
AND GatewayUnreachable(?x)
-> SuspectGatewayIssue(?x).

SuspectGatewayIssue(?x)
-> Recommend(?x, RestartRouter).

Ticket(?t, ?x) AND SuspectGatewayIssue(?x)
-> Flag(?t, NetworkTeam).
```

Expected Derived Facts:

```prolog
SuspectGatewayIssue(PC01).
Recommend(PC01, RestartRouter).
Flag(T1, NetworkTeam).
```

The system identifies a potential gateway issue, recommends restarting the router, and classifies the support ticket under the Network Team.

**Note:** Diagnostic conclusions represent hypotheses based on the available Knowledge Base, not guaranteed real-world root causes.

## 6. Advanced Features and Planned Enhancements

The following features improve usability and transparency. The CLI replay, FC/BC benchmark, rule-based triage, and Streamlit dashboard are implemented. A full interface for editing vocabulary and rules remains future work.

### 6.1. Implemented: Interactive IT Helpdesk Dashboard

- Enter device identifiers, symptoms, and ticket information.
- Select Forward Chaining or Backward Chaining.
- Display potential diagnoses and troubleshooting recommendations.
- Show inference execution states.
- Inspect ticket history and download saved results.
- Automatically save ticket observations and results to local history; manually review observations before adding them to reusable facts.

### 6.2. Implemented in CLI: Inference Replay

An interactive feature that allows users to inspect the reasoning process step by step.

- Replay each inference step.
- Highlight supporting Facts.
- Display activated Rules.
- Show variable substitutions (θ).
- Highlight newly derived Facts.
- Provide Next, Previous, Play, and Pause controls.

### 6.3. Implemented: Forward vs. Backward Chaining Benchmark

Compare both inference algorithms using the same Knowledge Base and query scenarios.

- Compare inference results.
- Measure Rule Activations.
- Compare Attempted Unifications.
- Measure execution time and memory consumption.
- Save parity and performance comparisons as JSON, CSV, and Markdown reports; interactive benchmark visualization remains planned.

### 6.4. Partial: Additive Fact Persistence

- Ticket observations and analysis history are stored in `data/ticket_history.sqlite3`.
- Saved observations are loaded into the working Knowledge Base for later GUI queries and triage.
- The original `data/knowledge_base/predicates.json`, `facts.json`, and `rules.json` remain the base Knowledge Base and are not edited by the GUI.
- Rules and vocabulary are read-only in the GUI; there is no full rule editor.

### 6.5. Implemented in CLI: Smart Ticket Triage

An extension that improves the practical applicability of the IT Helpdesk Agent.

- Automatically classify support tickets.
- Suggest appropriate IT support teams.
- Recommend troubleshooting actions.
- Provide explanations for ticket classification.

Example:

```prolog
Ticket(T1, PC01).
SuspectGatewayIssue(PC01).

Flag(T1, NetworkTeam).
```

## 7. Project Requirements

The system is designed to meet the following minimum requirements:

| Requirement | Minimum Target |
|---|---:|
| Predicate Vocabulary | 10 |
| Horn Rules | 20 |
| Inference Depth | 3 levels |
| Ground Facts | 50 |
| Test Scenarios | 12 |

Additional requirements:

- Support queries containing variables.
- Support multiple valid solutions.
- Handle missing information.
- Prevent duplicate derived Facts.
- Detect cyclic inference.
- Validate logical syntax.
- Handle unification failures.
- Standardize variables apart before rule application.
- Distinguish UNKNOWN from execution resource failures.

Input supplied with `--input` is validated against `schemas/input.schema.json`
before facts, rules, and queries are parsed. Inference applies step and wall-time
bounds to both strategies; the CLI defaults are 20,000 steps and 5,000 ms per
query (`--max-steps` and `--max-time-ms` can override them). A completed search
without a proof returns `UNKNOWN`; reaching a configured bound returns `TIMEOUT`.
If Python raises `MemoryError`, the result is `OUT_OF_MEMORY`.

## 8. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Core system implementation |
| JSON | Knowledge Base and data exchange |
| Git | Version control |
| GitHub | Source code management and collaboration |
| Visual Studio Code | Development environment |
| draw.io | Architecture and workflow diagrams |

The core logical reasoning algorithms are implemented by the project team. Pre-packaged Prolog engines or logic solvers are not used as substitutes for the required algorithms.

## 9. Project Structure

The project uses a `src/` layout. Importable application modules live under `src/`; fixtures, schemas, generated results, and documentation remain at the repository root. Files marked *generated* are created by the report and presentation build command.

```text
P06_IT_HELPDESK_RULE_BASED_AGENT/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   └── task_template.md
│   └── pull_request_template.md
├── .vscode/
│   ├── settings.json
│   └── launch.json
├── docs/
│   ├── project_plan.md
│   ├── requirements.md
│   ├── system_architecture.md
│   ├── logic_design.md
│   ├── data_dictionary.md
│   ├── input_output_schema.md
│   ├── api_design.md
│   ├── streamlit_gui.md
│   ├── meeting_minutes/
│   ├── diagrams/
│   │   ├── system_architecture.png
│   │   ├── forward_chaining_flow.png
│   │   ├── backward_chaining_flow.png
│   │   └── inference_flow.png
│   └── references.md
├── data/
│   ├── knowledge_base/
│   │   ├── predicates.json
│   │   ├── facts.json
│   │   └── rules.json
│   ├── scenarios/
│   │   ├── dns_issues.json
│   │   ├── gateway_issues.json
│   │   ├── wifi_issues.json
│   │   ├── timeout_issues.json
│   │   ├── conflict_issues.json
│   │   ├── missing_data.json
│   │   └── all_scenarios.json
│   └── queries/
│       ├── basic_queries.json
│       ├── variable_queries.json
│       └── benchmark_queries.json
├── src/
│   ├── core/ (predicate.py, rule.py, term.py, substitution.py, knowledge_base.py, unification.py, exceptions.py, vocabulary.py)
│   ├── parser/ (lexer.py, parser.py, parser_validator.py, syntax_error.py)
│   ├── inference/ (forward_chaining.py, backward_chaining.py, sld_resolution.py, standardize_apart.py, loop_detection.py, inference_engine.py, metrics.py)
│   ├── explanation/ (proof_node.py, proof_tree.py, provenance.py, trace_formatter.py)
│   ├── services/ (query_service.py, knowledge_base_service.py, validation_service.py, benchmark_service.py, ticket_triage_service.py)
│   ├── evaluation/ (metrics.py, result_comparator.py, performance_tracker.py)
│   ├── utils/ (json_handler.py, logger.py, timer.py, config.py)
│   └── interface/ (cli.py, display.py)
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── scenarios/
│   └── conftest.py
├── benchmarks/
│   ├── run_benchmark.py
│   ├── benchmark_dataset.json
│   └── benchmark_config.json
├── outputs/
│   ├── inference/
│   ├── explanations/
│   ├── test_results/
│   └── benchmarks/
├── reports/
│   ├── figures/
│   ├── tables/
│   └── Report.pdf (generated)
├── presentation/
│   ├── slides.pdf (generated)
│   └── demo/
├── schemas/
├── examples/
├── scripts/
├── pyproject.toml
├── MANIFEST.json
├── main.py
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── LICENSE
```

Scenario-specific JSON files are subsets for convenient inspection; `all_scenarios.json` remains the canonical input to the full scenario suite. Architecture and inference diagrams are provided as PNG files in docs/diagrams/.

Generate the DOCX/Markdown report, presentation source, `reports/Report.pdf`, and `presentation/slides.pdf` after running validation:

```bash
python scripts/run_validation.py
python scripts/build_project_documents.py
```

## 10. Installation and Execution

### Prerequisites

- Python 3.10 or later.
- Git.
- pip.

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd IT-HELPDESK-RULE-BASED-AGENT
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows:**

```bash
venv\Scripts\activate
```

**macOS / Linux:**

```bash
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Application

```bash
python main.py
```

Launch the Streamlit GUI:

```bash
streamlit run app.py
```

The GUI has a sidebar for **Dashboard**, **Smart Ticket Triage**,
**Inference Playground**, and **Inference Replay & Explanation**. Smart Ticket Triage contains
the ticket form, history, and a review screen for reusable facts.
Ticket IDs are generated sequentially as `T1`, `T2`, `T3`, … and shown before submission.
Ticket observations and results are stored in `data/ticket_history.sqlite3`. Observations enter
the reusable Knowledge Base only after a person reviews and approves them in **Facts dùng lại**.
Only approved add-on facts are loaded for later queries. The source JSON files for predicates,
base facts, and rules are not modified. Replay uses real traces from current and saved queries.
Each ticket analysis also includes the base JSON facts. Ticket observations are added to this
working set; they do not replace or retract base facts for the same device. If a device has
conflicting observations in the base KB and ticket, the GUI warns about the conflict and labels
proof facts by source. Both remain available to the rules; the app does not automatically choose
which fact is correct. Sample `Ticket(...)` facts are excluded from triage to avoid collisions
with auto-generated ticket IDs, but remain available in the inference playground.

Triage a ticket and include its observations as ground facts:

```powershell
python main.py --triage T100 PC01 --symptom "NoInternet(PC01)" --symptom "WifiAssociated(PC01)" --symptom "GatewayUnreachable(PC01)" --pretty
```

The result contains diagnosis hypotheses, team assignments, recommended actions,
and proof evidence (`proof_tree`, `used_facts`, and `used_rules`). Only predicates
categorized as `Observation` in the vocabulary are accepted with `--symptom`.

To inspect inference steps interactively, run:

```bash
python main.py --query "Recommend(PC10, ?action)" --strategy backward --replay
```

Replay controls: `n` next step, `b` previous step, `Space` play/pause, `q` exit.
Use `--replay-delay 1.0` to set the playback interval in seconds. Replay also
works with `--strategy forward` to inspect derived-fact events.

Run `python scripts/run_demo.py` for a reproducible walkthrough, `python -m pytest -q` for tests, and `python scripts/run_validation.py` for the full validation workflow.

## 11. Testing and Evaluation

The project adopts a combination of unit testing, integration testing, and scenario-based testing.

### Testing Categories

| Category | Description |
|---|---|
| Unit Testing | Validate individual logical components and algorithms. |
| Integration Testing | Verify interactions between Parser, Knowledge Base, and Inference Engine. |
| Scenario Testing | Evaluate the system using practical IT troubleshooting scenarios. |
| Performance Testing | Measure inference execution and resource consumption. |

### Test Scenarios

The system is expected to cover at least 12 test scenarios, including:

1. Single-step inference.
2. Multi-step inference.
3. Variable-based queries.
4. Multiple valid solutions.
5. Missing information.
6. UNKNOWN query results.
7. Duplicate conclusions.
8. Cyclic inference rules.
9. Conflicting constants.
10. Invalid logical syntax.
11. Knowledge Base updates.
12. Substitution consistency.

### Performance Metrics

| Metric | Description |
|---|---|
| Rule Activations | Number of rules activated during inference. |
| Attempted Unifications | Number of attempted unification operations. |
| Derived Facts | Number of newly generated facts. |
| Query Latency | Time required to process a query. |
| Peak Memory | Maximum memory consumption. |

Both inference strategies will be evaluated using the same Knowledge Base and query scenarios to ensure meaningful comparison.

## 12. Inference Result States

The system distinguishes between the following execution states:

| Status | Meaning |
|---|---|
| PROVED | The query has been successfully proven. |
| UNKNOWN | The query cannot be proven using the current Knowledge Base. |
| TIMEOUT | The inference process exceeds the execution time limit. |
| OUT_OF_MEMORY | The inference process exceeds available memory. |

An unproven query is not automatically considered false. The system follows an open-world interpretation of missing knowledge.

## 13. Team Members and Responsibilities

**Project Code:** P06

| Member | Role | Main Responsibilities |
|---|---|---|
| Member 1 | Project Lead | System Architecture, Knowledge Base, and Project Coordination |
| Member 2 | Technical Lead | Horn Parser, Unification, Substitution, and Forward Chaining |
| Member 3 | Testing Lead | Backward Chaining, SLD Resolution, Explanation, and Testing |

All team members collaborate on system integration, documentation, and final demonstrations.

## 14. Development Timeline

The project is planned over four weeks.

| Week | Main Activities | Expected Deliverables |
|---|---|---|
| Week 1 | Requirement analysis, theoretical research, system design, and Knowledge Base development | Project Plan, Architecture, Knowledge Base |
| Week 2 | Parser, Unification, Forward Chaining, and Backward Chaining implementation | Core Algorithm Modules |
| Week 3 | System integration, Explanation, Knowledge Base updates, and testing | Integrated System, Test Results |
| Week 4 | Benchmarking, documentation, reporting, and final presentation | Evaluation Report, Slides, Demo |

## 15. Future Development

Potential improvements include:

- Expanding the Knowledge Base with additional IT troubleshooting domains.
- Improving the interactive dashboard.
- Enhancing inference visualization and replay.
- Supporting additional diagnostic scenarios.
- Improving the scalability of inference algorithms.
- Extending the system with more explainable troubleshooting workflows.

## 16. Academic Information

This project is developed as part of the **Introduction to Artificial Intelligence** course.

| Information | Details |
|---|---|
| Project Code | P06 |
| Project Title | IT Helpdesk Rule-Based Agent |
| Course | Introduction to Artificial Intelligence |
| Programming Language | Python |
| Core Concepts | Horn First-Order Logic, Unification, Substitution, Forward Chaining, Backward Chaining, SLD Resolution |
| Team Size | 3 Members |

---

<p align="center">
  <strong>Explainable IT Helpdesk – Making Logical Reasoning Transparent and Traceable.</strong>
</p>

<p align="center">
  <sub>Developed by the P06 Project Team.</sub>
</p>
