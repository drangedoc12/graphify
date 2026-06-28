# Graphify

[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![R 4.0+](https://img.shields.io/badge/R-4.0+-blue.svg)](https://www.r-project.org/)

**An AI-driven research engine for critical care database research** — built on **MIMIC-IV** and **eICU** databases.

Graphify turns published papers and raw database schemas into structured, executable knowledge. It helps researchers design cohorts, write SQL, run analyses, and produce manuscripts end-to-end.

---

## Table of Contents

- [Why Graphify](#why-graphify)
- [Features](#features)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation & Setup](#installation--setup)
- [Configuration](#configuration)
- [Quick Start](#quick-start)
- [Usage Examples](#usage-examples)
- [Knowledge Domains](#knowledge-domains)
- [Contributing](#contributing)
- [Citation](#citation)
- [License](#license)

---

## Why Graphify

A researcher needs variables, definitions, mappings, outcomes, and research gaps, not raw paper text. Graphify codifies exactly those: every concept is defined once, mapped to concrete database fields, and linked to the papers and projects that use it. The result is a knowledge base that compounds with every paper read and every project run.

```
papers  -->  knowledge  -->  variables  -->  mappings  -->  SQL  -->  analysis  -->  results
 (raw)      (definitions)   (exposure/     (MIMIC/eICU)   (extraction)            (tables,
            outcome/derived)                                        figures)
```

---

## Features

- **Structured ontology** — Study designs, populations, variables, and outcomes defined in standardized YAML
- **Database mappings** — Pre-computed field and itemid mappings for MIMIC-IV and eICU
- **Automated analysis pipeline** — Table 1, propensity score matching (PSM / IPTW), survival analysis (KM, Cox PH, Fine-Gray), subgroup analysis
- **Knowledge graph** — Distilled from 100+ source files, with an inference engine for contradiction detection and hypothesis generation
- **Paper extraction** — Automated extraction of structured knowledge from PubMed papers
- **Research gap tracking** — Identify and track untested hypotheses across the literature
- **Statistical methodology** — Pre-built adjustment sets, diagnostic checks, sensitivity analysis, E-values
- **Visualization** — KM curves, forest plots, nomograms, calibration plots, trajectory plots
- **R and Python support** — Hybrid analysis stack using both ecosystems

---

## Project Structure

```
├── papers/              Extracted papers (parsed full text + structured metadata)
├── knowledge/           Reusable clinical and methodological knowledge
├── variables/           Variable library (exposure / outcome / derived)
├── ontology/            Formal study ontology
│   ├── study_design/    Study type definitions (causal, prognostic, prediction, association)
│   ├── population/      Cohort definitions (sepsis, AKI, ARDS, cardiac arrest)
│   ├── variables/       Variable definition cards
│   ├── definitions/     Outcome computation rules
│   ├── mapping/         MIMIC-IV + eICU table/itemid mappings
│   ├── adjustment/      Standard covariate adjustment sets
│   └── statistics/      Statistical method knowledge base
├── research_os/         Research pipeline (8-layer execution)
├── graphify-out/        Knowledge graph + inference engine
├── mimic/               MIMIC-IV extraction layer
│   ├── sql/             Extraction SQL queries
│   ├── mappings/        Field mappings
│   └── codebooks/       Data dictionaries
├── eicu/                eICU extraction layer (same structure)
├── code/                Analysis and utility code
│   ├── extraction/      Paper extraction and ETL pipeline
│   ├── analysis/        Table 1, survival, propensity score
│   ├── cleaning/        Data quality checks
│   ├── visualization/   Plot generation
│   ├── r/               R scripts (db_connect, propensity, survival, table1)
│   └── utils/           Logging, lineage tracking, publication materials
├── projects/            Active study projects
├── gaps/                Research gaps extracted from literature
├── results/             Output tables, figures, logs, summaries
├── writing/             Manuscript templates and drafts
├── docs/                Documentation
├── harmoni‌zation.md     MIMIC-IV ↔ eICU crosswalk
└── CLAUDE.md            AI agent instructions (for LLM-assisted development)
```

---

## Prerequisites

### Required

- **Python 3.9+** with pip
- **R 4.0+** (optional, for R-based analysis scripts)
- Access to a PostgreSQL database with **MIMIC-IV** and/or **eICU** data loaded
  - [MIMIC-IV](https://physionet.org/content/mimiciv/) — requires credentialed access via PhysioNet
  - [eICU Collaborative Research Database](https://eicu-crd.mit.edu/) — requires credentialed access via PhysioNet

### Recommended

- PostgreSQL client (pgAdmin, DBeaver, etc.)
- Git (for version tracking your analyses)
- Virtual environment manager (conda, venv, etc.)

---

## Installation & Setup

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/graphify.git
cd graphify

# 2. Python dependencies
pip install -r requirements.txt

# 3. R dependencies (optional)
Rscript code/setup/r_setup.R

# 4. Set your database credentials
export MIMIC_PASSWORD="your_mimic_password"
export EICU_PASSWORD="your_eicu_password"
# Or create a .env file
```

### Windows

```powershell
# Set environment variables
$env:MIMIC_PASSWORD="your_mimic_password"
$env:EICU_PASSWORD="your_eicu_password"
```

---

## Configuration

### Database Connection

All database credentials are configured through **environment variables** — no passwords are hardcoded in the source code.

| Variable | Default | Description |
|----------|---------|-------------|
| `MIMIC_PASSWORD` | `""` | Password for MIMIC-IV PostgreSQL database |
| `EICU_PASSWORD` | `""` | Password for eICU PostgreSQL database |
| `PGPASSWORD` | `""` | Fallback PostgreSQL password (used by `table1.py`) |

The default connection parameters assume a local PostgreSQL instance:

| Parameter | MIMIC-IV | eICU |
|-----------|----------|------|
| Host | `localhost` | `localhost` |
| Port | `5432` | `5433` |
| Database | `mimiciv` | `eicu` |
| User | `postgres` | `postgres` |

To customize, modify the config dictionaries in:
- `code/extraction/etl_pipeline.py` (lines 257-272)
- `code/analysis/run_sglt2_analysis.py` (lines 35-41)
- `code/r/db_connect.R` (MIMIC_CONFIG / EICU_CONFIG)

---

## Quick Start

```bash
# 1. Extract a cohort from MIMIC-IV
python code/extraction/etl_pipeline.py --db mimic --project 0032-00040 \
    --sql mimic/sql/cohort.sql --exposure oral_switch

# 2. Generate Table 1
python code/analysis/table1.py --db mimic --cohort sepsis_shock \
    --exposure oral_switch --output results/table1.csv

# 3. Propensity score matching
python code/analysis/propensity.py --input results/cohort.csv \
    --exposure oral_switch \
    --covariates age sex apache_iv lactate charlson_score \
    --method all --output-dir results/

# 4. Survival analysis (Kaplan-Meier)
python code/analysis/survival.py km --input results/cohort.csv \
    --time icu_los --event mortality --group exposure --output-dir results/

# 5. Cox proportional hazards
python code/analysis/survival.py cox --input results/cohort.csv \
    --time icu_los --event mortality \
    --formula "t ~ age + sex + lactate + apache_iv + vasopressor" \
    --output-dir results/

# 6. Knowledge graph inference
python graphify-out/inference_engine.py

# 7. Or use the full pipeline
python -c "
from research_os.pipeline import ResearchPipeline
pipe = ResearchPipeline(question='SGLT2 inhibitors and AKI in sepsis', database='mimic')
result = pipe.run()
print(pipe.report())
"
```

---

## Usage Examples

### Paper Extraction

```bash
# Extract structured knowledge from a paper
python code/extraction/etl_pipeline.py --extract-paper papers/0004/full.md
```

### Cohort Building

```bash
# Build a sepsis cohort with lactate > 2
# Edit mimic/sql/cohort.sql, then:
python code/extraction/etl_pipeline.py --db mimic --project my_study \
    --sql mimic/sql/cohort.sql
```

### Variable Mapping

```bash
# Map a new variable (e.g., NLR) to database fields
# Edit ontology/mapping/mimic.yaml to add the itemid mapping
# Edit variables/exposure/nlr.yaml to define the variable
```

### Research Gap Tracking

```bash
# See identified gaps
cat gaps/index.md
# Each gap links to a source paper and suggests feasibility
```

### Visualization

```bash
# KM curve
python code/visualization/figures.py --type km --input results/cohort.csv \
    --time icu_los --event mortality --group exposure

# Forest plot
python code/visualization/figures.py --type forest --input results/cox_results.csv

# Trajectory plot
python code/visualization/figures.py --type trajectory --input results/trajectory.csv \
    --time day --value biomarker --group exposure
```

---

## Knowledge Domains

| Domain | Topics |
|--------|--------|
| **Sepsis** | Lactate, NLR, SOFA, Sepsis-3, vasopressors |
| **AKI** | Staging, diagnosis, KDIGO criteria |
| **CRRT** | Timing, dosing, modalities |
| **Mortality** | 30-day, 90-day, 1-year, in-ICU, in-hospital |
| **Cardiovascular** | SIMI, troponin, echocardiography |
| **Organ Support** | Mechanical ventilation, fluid resuscitation, ECMO |
| **Methodology** | Severity scores, confounding, survival analysis, missing data, cohort construction |
| **Comorbidities** | Diabetes, hypertension, CKD, liver disease, malignancy |

Each knowledge file includes: clinical background, variable definitions, MIMIC-IV mapping + SQL, eICU mapping + SQL, data quality pitfalls, and references.

---

## Conventions

- **Language**: English throughout
- **Variable naming**: lowercase snake_case, descriptive, with type suffix (`_initial`, `_max`, `_24h`, `_clearance_6h`)
- **File naming**: lowercase, hyphens for multi-word files
- **Variable definitions**: name, type (exposure/outcome/confounder/mediator/collider), clinical definition, data source, time window, reference
- **Citations**: every definition cites the source guideline or paper; every SQL cites the itemid/labname
- **Pitfalls**: every knowledge file lists data-quality traps

---

## Contributing

We welcome contributions! Here's how to get started:

1. **Fork** the repository
2. **Create a feature branch**: `git checkout -b feature/my-feature`
3. **Make your changes** and add tests where appropriate
4. **Run the validation checks**: `python check_yaml.py`
5. **Submit a pull request**

### What we'd love help with

- Adding new variable definitions and mappings
- Extending knowledge files for additional clinical domains
- Improving analysis scripts (R or Python)
- Writing documentation and tutorials
- Bug fixes and code cleanup

### Code Style

- Python: follow PEP 8, use type hints
- R: follow the tidyverse style guide
- SQL: use uppercase keywords, lowercase table/column names
- YAML: use 2-space indentation

---

## Citation

If you use Graphify in your research, please cite:

```bibtex
@software{graphify2026,
  author    = {Graphify Contributors},
  title     = {Graphify: An AI-Driven Research Engine for Critical Care Database Research},
  year      = {2026},
  url       = {https://github.com/YOUR_USERNAME/graphify},
  note      = {Built on MIMIC-IV and eICU databases}
}
```

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- **MIMIC-IV** and **eICU** databases by the MIT Laboratory for Computational Physiology
- PhysioNet for providing critical care data to the research community
- All contributors who have added knowledge, code, and improvements
