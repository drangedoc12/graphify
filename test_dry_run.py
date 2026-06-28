#!/usr/bin/env python3
"""Dry run 测试：验证 Codewhale pipeline 8 层能否走通（不需要数据库）。"""

import sys
import logging
logging.basicConfig(level=logging.INFO, format="%(message)s")

# ─── Test 1: 所有模块能否导入 ──────────────────────────────────
print("=" * 60)
print("Test 1: 模块导入")
print("=" * 60)

try:
    from research_os.pipeline import ResearchPipeline, OntologyLoader, QueryResult
    print("  ✅ research_os.pipeline")
except Exception as e:
    print(f"  ❌ research_os.pipeline: {e}")
    sys.exit(1)

try:
    from research_os.db import DatabaseConnector
    print("  ✅ research_os.db")
except Exception as e:
    print(f"  ❌ research_os.db: {e}")

try:
    from research_os.analysis import AnalysisRunner, AnalysisResult
    print("  ✅ research_os.analysis")
except Exception as e:
    print(f"  ❌ research_os.analysis: {e}")

try:
    from research_os.generators import SqlGenerator, PythonGenerator, CodeGenerator
    print("  ✅ research_os.generators")
except Exception as e:
    print(f"  ❌ research_os.generators: {e}")

try:
    from research_os.validators import ValidationEngine
    print("  ✅ research_os.validators")
except Exception as e:
    print(f"  ❌ research_os.validators: {e}")

# ─── Test 2: Pipeline 8 层 dry run ─────────────────────────────
print("\n" + "=" * 60)
print("Test 2: Pipeline 8 层执行 (无数据库)")
print("=" * 60)

try:
    pipe = ResearchPipeline(
        question="Does early albumin reduce AKI in septic patients?",
        database="mimic",
        debug=True
    )
    result = pipe.run()
    print(f"\n  ✅ Pipeline 8 层完成")
    print(f"  Study Type: {result.study_design.type}")
    print(f"  Domain: {result.question.clinical_domain}")
    print(f"  Exposure: {result.variable_roles.exposure}")
    print(f"  Outcome: {result.variable_roles.outcome}")
    print(f"  Covariates ({len(result.variable_roles.covariates)}): {result.variable_roles.covariates}")
    print(f"  Method: {result.analysis_plan.primary_method}")
    print(f"  Validation: {'✅ PASS' if result.validation.passed else '❌ FAIL'}")
except Exception as e:
    print(f"  ❌ Pipeline failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ─── Test 3: report() 能否生成 ─────────────────────────────────
print("\n" + "=" * 60)
print("Test 3: Pipeline Report")
print("=" * 60)

try:
    report = pipe.report()
    print("  ✅ Report generated")
    # 显示前几行
    for line in report.split("\n")[:12]:
        print(f"  {line}")
except Exception as e:
    print(f"  ❌ Report failed: {e}")

# ─── Test 4: 代码生成 ──────────────────────────────────────────
print("\n" + "=" * 60)
print("Test 4: Code Generation")
print("=" * 60)

try:
    gen = CodeGenerator(database="mimic")
    code = gen.generate_all(result)
    sql_len = len(code.get("sql", ""))
    py_len = len(code.get("python", ""))
    print(f"  ✅ SQL generated: {sql_len} chars")
    print(f"  ✅ Python generated: {py_len} chars")
except Exception as e:
    print(f"  ❌ Code generation failed: {e}")

# ─── Test 5: Validation Engine ─────────────────────────────────
print("\n" + "=" * 60)
print("Test 5: Validation Engine")
print("=" * 60)

try:
    ve = ValidationEngine(result)
    c1 = ve.check_study_type()
    c2 = ve.check_sample_size(5000)
    c3 = ve.check_event_rate(0.15)
    print(f"  ✅ study_type: {c1.status} — {c1.message}")
    print(f"  ✅ sample_size: {c2.status} — {c2.message}")
    print(f"  ✅ event_rate: {c3.status} — {c3.message}")
except Exception as e:
    print(f"  ❌ Validation failed: {e}")

# ─── Test 6: Ontology Loader 读所有 YAML ────────────────────────
print("\n" + "=" * 60)
print("Test 6: Ontology Loader — 读取所有 YAML")
print("=" * 60)

try:
    ol = OntologyLoader()
    for st in ["causal_effect", "prognostic", "prediction", "association"]:
        d = ol.load_study_type(st)
        print(f"  ✅ study_design/{st}.yaml — {d.get('label', 'ok')}")

    for pop in ["sepsis", "aki", "ards", "cardiac_arrest"]:
        d = ol.load_population(pop)
        print(f"  ✅ population/{pop}.yaml — {d.get('inclusion', {}).get('description', 'ok')[:40]}")

    for v in ["lactate", "creatinine", "albumin", "sofa", "charlson"]:
        d = ol.load_variable(v)
        print(f"  ✅ variables/{v}.yaml — ok")

    mapping = ol.load_mapping("mimic")
    print(f"  ✅ mapping/mimic.yaml — {len(mapping.get('tables', {}))} tables")

    mapping_eicu = ol.load_mapping("eicu")
    print(f"  ✅ mapping/eicu.yaml — {len(mapping_eicu.get('tables', {}))} tables")

    for adj in ["sepsis", "mortality", "aki"]:
        d = ol.load_adjustment(adj)
        print(f"  ✅ adjustment/{adj}.yaml — ok")

    for method in ["iptw", "psm", "logistic", "cox", "xgboost"]:
        d = ol.load_statistics(method)
        print(f"  ✅ statistics/{method}.yaml — {d.get('label', 'ok')}")

except Exception as e:
    print(f"  ❌ Ontology loading failed: {e}")
    import traceback
    traceback.print_exc()

# ─── 总结 ──────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("Dry Run 测试完成")
print("=" * 60)
