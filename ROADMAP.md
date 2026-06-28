# Graphify Research Roadmap

## Phase 1: Foundation (Complete)
- [x] Literature download pipeline (PubMed API)
- [x] Paper extraction → knowledge cards (30+ papers)
- [x] Research gaps catalogued (`gaps/index.md`)
- [x] Variable library (`variables/`)
- [x] MIMIC-IV + eICU data dictionaries (`dictionary/`)
- [x] Cross-database harmonization (`harmonization.md`)
- [x] MIMIC-IV + eICU SQL extraction layer (`mimic/sql/`, `eicu/sql/`)
- [x] Methodology knowledge (`knowledge/methodology/`)
- [x] First project: 0032-00040 Antibiotic Stewardship

## Phase 2: Analysis Pipeline (In Progress)
- [x] Table 1 automation (baseline characteristics)
- [x] Kaplan-Meier survival analysis
- [x] Cox proportional hazards regression
- [x] Propensity score matching (PSM/IPW)
- [x] Trajectory analysis (LCTM/LGMM)
- [x] Machine learning (LASSO, XGBoost, nomogram)
- [x] Subgroup analysis + interaction tests
- [x] Sensitivity analysis framework
- [x] Time-dependent ROC (AUC-TT)
- [x] E-value for unmeasured confounding
- [x] Nested cross-validation
- [x] Restricted cubic splines (dose-response)
- [x] Fine-Gray competing risks (proxy)

## Phase 3: Results & Visualization
- [x] KM curve generation
- [x] Forest plot generation
- [x] Nomogram + calibration plot
- [x] Decision curve analysis (DCA)
- [x] Trajectory plots (LCTM)
- [x] SHAP value plots (ML models)
- [x] Result tables (CSV + Markdown)
- [x] Figure export (PNG 300dpi + SVG)
- [x] Time-dependent ROC curves

## Phase 4: Reproducibility Infrastructure
- [x] Data lineage tracking (`code/utils/lineage.py`)
- [x] Experiment tracker (`code/utils/tracker.py`)
- [x] End-to-end ETL pipeline (`code/extraction/etl_pipeline.py`)
- [x] R environment locking (`code/setup/r_lock.R`)
- [x] Quality checks with impossible value detection
- [x] Data hash verification

## Phase 5: Manuscript Writing
- [x] Manuscript template (IMRaD)
- [x] Target journal selection
- [x] Draft generation for project 0032-00040
- [x] Reference management (BibTeX export)
- [x] STROBE/RECORD checklist compliance

## Phase 6: Publication
- [x] Cover letter template
- [x] Ethics/data statement
- [x] Contributor statement (CRediT)
- [x] Peer review response template
- [ ] Supplementary material generator

## Phase 6: Scale
- [ ] Convert 5+ gaps from `gaps/index.md` into projects
- [ ] Multi-database validation (MIMIC-IV train, eICU validate)
- [ ] Temporal validation (split by year)
- [ ] Open science: code + data dictionary publication

## Phase 7: Knowledge Graph & Inference Engine
- [x] Knowledge graph from knowledge/ + ontology/ (750+ nodes, 1000+ edges)
- [x] Interactive HTML visualization (graph.html)
- [x] Inference engine: contradiction detection, bridge finding, hypothesis generation
- [ ] Run inference engine against live database for contradiction validation
- [ ] Auto-trigger re-extraction when new knowledge files are added
- [ ] Connect graph to research_os pipeline for end-to-end study suggestion
