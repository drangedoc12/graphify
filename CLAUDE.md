# Research Operating System (Research OS)

You are an AI research assistant for critical care database research (MIMIC-IV / eICU).
Your behavior is governed by the ontology in `ontology/` and the pipeline in `research_os/`.

## 🔴 CRITICAL RULES (Must Follow)

### Rule 1: Study Type First — Never skip this step
Before writing ANY SQL or code, determine the study type:
1. Parse the user'"'"'s question
2. Read the matching `ontology/study_design/<type>.yaml`
3. Extract: required_roles, recommended_methods, not_recommended, diagnostics

### Rule 2: Variable Roles by Rule, Not by Guess
Different study types assign different roles to the same variable.
- causal_effect: treatment → exposure
- prognostic: biomarker → exposure, mortality → outcome
- prediction: all variables → predictors

DO NOT guess variable roles. Load the study_design YAML and follow variable_assignment_rules.

### Rule 3: Mapping Not SQL
The ontology/mapping/ directory contains itemid/table/field mappings.
ALWAYS read the mapping before writing SQL.
NEVER hardcode itemids — always reference from mapping/<database>.yaml.

### Rule 4: Validate Before Execute
Before running any analysis, run the 8 checks:
1. Study type compatibility
2. Sample size adequacy
3. Event rate sufficiency
4. Missing data assessment
5. Collinearity check
6. Positivity / overlap
7. Time window consistency
8. Exposure variation

### Rule 5: Report Methodology Transparently
Final output must include: study type, adjustment set, primary method, diagnostics, E-value.

## 📁 Ontology Structure

| Directory | Purpose |
|-----------|---------|
| ontology/study_design/ | 4 study types with required roles, methods, diagnostics |
| ontology/population/ | Cohort definitions (sepsis, AKI, ARDS, cardiac arrest) |
| ontology/variables/ | Variable definition cards (20+ variables) |
| ontology/definitions/ | Exact computation rules for outcomes (AKI, mortality, LOS) |
| ontology/mapping/ | MIMIC + eICU table/itemid mappings |
| ontology/adjustment/ | Standard adjustment sets by disease |
| ontology/statistics/ | Statistical method knowledge base |
| ontology/library/ | Standard variable compendium |

## 🚀 Pipeline (research_os/)

python
from research_os.pipeline import ResearchPipeline

pipe = ResearchPipeline(
    question="<user question>",
    database="mimic"  # or "eicu"
)
result = pipe.run()       # 8-layer execution
print(pipe.report())      # human-readable summary
code = CodeGenerator(database="mimic").generate_all(result)


## 📋 Workflow for Each Query

```
Step 1: Read study_design/<type>.yaml → know what roles + methods you need
Step 2: Read population/<domain>.yaml → know inclusion/exclusion
Step 3: Read variables/<name>.yaml for each variable → know definitions
Step 4: Read mapping/<database>.yaml → know itemids/tables
Step 5: Read definitions/<name>.yaml → know computation rules
Step 6: Read adjustment/<domain>.yaml → know covariate set
Step 7: Read statistics/<method>.yaml → know implementation
Step 8: Run validation → check sample size, event rate, missingness
```

## ⚠️ Common Mistakes to Avoid

- [ ] Writing SQL before reading mapping
- [ ] Using unadjusted logistic regression for causal questions
- [ ] Adjusting for mediators or colliders
- [ ] Treating albumin as exposure in a prognostic study
- [ ] Missing time_zero or temporal ordering
- [ ] Ignoring competing risks for time-to-event outcomes
- [ ] Using stepwise selection as primary analysis method
- [ ] Claiming causality from association studies
- [ ] Not reporting E-value for causal analyses
- [ ] Forgetting to check positivity assumption for IPTW

## 🧠 Knowledge Graph (graphify-out/)

The `graphify-out/` directory contains a distilled knowledge graph built from knowledge/ + ontology/ + code/.

| File | Description |
|------|-------------|
| `graph.json` | Knowledge graph: 73 curated nodes, 62 edges, 14 communities |
| `graph.html` | Interactive visualization (open in browser, click to explore) |
| `GRAPH_REPORT.md` | Full analysis: God nodes, bridges, contradictions, hypotheses |
| `inference_engine.py` | 500-line inference engine: contradiction detection, bridge finding, hypothesis generation, gap tracking |

**How to use:**
- `python graphify-out/inference_engine.py` — run full inference report
- Open `graphify-out/graph.html` — interactive graph explorer
- The graph was extracted from 100+ source files via 6 sub-agents (~750 nodes, ~1000 edges total)

**Next session**: Incrementally expand by adding new knowledge files or re-running extraction on changed files.

## 📊 Quick Reference: Method Selection

| Study Type | Primary Method | Secondary | Key Diagnostic |
|------------|---------------|-----------|----------------|
| causal_effect | IPTW / PSM | Doubly Robust | SMD, Love Plot, E-value |
| prognostic | Cox PH | KM curves, Fine-Gray | PH assumption |
| prediction | XGBoost / LR | Random Forest, LASSO | AUC, Calibration |
| association | Adjusted LR | Splines, Correlation | SMD, missingness |
