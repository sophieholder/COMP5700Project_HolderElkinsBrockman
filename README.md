# COMP5700Project_HolderElkinsBrockman
# CIS Docker Benchmark Requirement Analyzer

Pipeline that extracts key data elements (KDEs) and requirements from CIS Docker Benchmark PDFs, compares versions, and maps differences to Hadolint rules.

## Team

|       Name       | Banner ID |  University Email  |
|------------------|-----------|--------------------|
| Sophie Holder    | 904365730 | slh0140@auburn.edu |
| Elise Elkins     | 904280244 | eme0037@auburn.edu |
| Vivian Brockman  | 904334086 | vmb0020@auburn.edu |

## LLM used for Task-1

**Gemma-3-1B** (`google/gemma-3-1b-it`, loaded via Hugging Face `transformers`).

## Project structure

```
src/            source code (Task-1, 2, 3)
tests/          test cases
PROMPT.md       zero-shot, few-shot and chain-of-thought prompts
requirements.txt
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Gemma models are gated on Hugging Face: accept the license on the model page and log in with `huggingface-cli login` before the first run.

## Run tests

```bash
python -m pytest
```
## Running the Complete Pipeline

The project integrates three main components:

- **Task 1 — Extractor:** Extracts key data elements and requirements from CIS Docker Benchmark PDFs using Gemma-3-1B and zero-shot, few-shot, and chain-of-thought prompting.
- **Task 2 — Comparator:** Compares extracted YAML files to identify differences in element names and requirements.
- **Task 3 — Executor:** Maps identified differences to Hadolint rules, analyzes Dockerfiles, and exports aggregated violations to CSV.

### Prerequisites

- Python 3.13
- Hadolint 2.15.1
- Hugging Face account with authorized access to `google/gemma-3-1b-it`
- CIS Docker Benchmark PDF documents
- Provided Dockerfile ZIP dataset

### Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
hf auth login
```

### Running the Program

```bash
python main.py input/docker-cis-v0.pdf input/docker-cis-v1.pdf dockerfiles.zip --output-dir outputs/example
```

For supported Apple Silicon systems, MPS acceleration is selected automatically.

### Generated Outputs

| File | Description |
|---|---|
| `*-kdes.yaml` | Extracted key data elements and requirements |
| `llm_outputs.txt` | Raw prompts and model responses |
| `element_differences.txt` | Differences in element names |
| `requirement_differences.txt` | Differences in element requirements |
| `mapped_rules.txt` | Selected Hadolint rule IDs |
| `hadolint_results.csv` | Aggregated Dockerfile violations |
| `scan_errors.log` | Runtime warnings and analysis failures |

## Automated Testing

Run the complete unit test suite:

```bash
python -m pytest tests/ -v
```

All 21 unit tests passed during local verification.

GitHub Actions automatically executes the unit tests following repository pushes and pull requests.

GitHub Actions cannot directly detect a local `git status` command. To provide equivalent local testing functionality, configure the following repository-specific alias:

```bash
git config --local alias.status-test '!git status && python -m pytest tests/ -v'
```

Execute:

```bash
git status-test
```

## Executable Distribution

The application was packaged using PyInstaller and verified on Apple Silicon macOS.

Build the executable using:

```bash
python -m PyInstaller --noconfirm --clean --onedir --name cis_analyzer --collect-all transformers --collect-all torch --collect-all accelerate main.py
```

Run the executable:

```bash
./dist/cis_analyzer/cis_analyzer input/docker-cis-v0.pdf input/docker-cis-v1.pdf dockerfiles.zip --output-dir outputs/example
```

The packaged executable requires Hadolint and access to the Gemma model or an existing local model cache.

The executable was successfully tested using real Gemma inference and 1,000 Dockerfiles. The identical-document comparison produced 4,054 CSV rows and 5,910 violations, with an exit status of zero.

## Final Benchmark Results

All five required comparison scenarios were executed independently using the complete provided dataset of 397,567 Dockerfiles on November 30, 2026.

| Comparison | CSV Rows | Total Violations | Runtime (Minutes) |
|---|---:|---:|---:|
| v0 vs. v1 | 477,866 | 572,330 | 39.56 |
| v0 vs. v2 | 477,866 | 572,330 | 41.18 |
| v1 vs. v2 | 477,866 | 572,330 | 37.83 |
| v1 vs. v1 | 1,598,291 | 2,283,963 | 38.55 |
| v2 vs. v2 | 1,598,291 | 2,283,963 | 38.48 |

The three different-document comparisons mapped to DL3002, DL3020, DL3057, and DL3064.

Both identical-document comparisons correctly reported no differences in element names or requirements and executed Hadolint using the configured all-rules analysis.

The five benchmark scenarios can be reproduced using:

```bash
bash run_comparisons.sh
```

## Error Handling and Known Limitations

- Two Dockerfiles consistently triggered an internal Hadolint 2.15.1 exception associated with rule DL3000. Recursive batch recovery isolated these files, recorded the failures, and allowed the remaining 397,565 files to be analyzed during each comparison.
- Gemma occasionally generated invalid YAML. The extractor continued using valid responses from the other prompting techniques when available.
- Gemma may paraphrase, omit, duplicate,or incorrectly classify requirements. Consequently, generated differences and rule mappings are not guaranteed to capture every actual change between benchmark documents.
- Exact normalized requirement matching yielded 66 of 117 source requirements for v0 and 54 of 117 for v1. This diagnostic does not account for semantically equivalent paraphrases.
- Temporary Hugging Face connectivity failures were handled using the locally cached model.
- The packaged executable is platform-specific and was tested on Apple Silicon macOS.
- Hadolint analysis is limited to static Dockerfile inspection and does not independently verify every runtime or host-level CIS security requirement.

Additional executor implementation details are available in TASK3.md. Prompting techniques are documented in PROMPT.md.

The original input documents, Dockerfile dataset, model weights, and generated benchmark outputs are maintained locally and excluded from the public source repository.

### Automatic Testing After Git Pull

GitHub Actions runs the project test suite on pushes and pull requests.

Because GitHub Actions cannot directly observe local Git pull commands, the repository also includes local Git hooks for testing after successful merges and rebases.

After cloning or forking the repository and activating the Python virtual environment, enable the hooks using:

```bash
git config --local core.hooksPath .githooks
```

The hooks automatically execute the project unit tests following applicable merge-based or rebase-based pulls.

For pulls that do not result in a merge or rebase, run:

```bash
git pull && python -m pytest tests/ -v
```
