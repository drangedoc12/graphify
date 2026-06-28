#!/usr/bin/env python3
"""
Automated PubMed search → structured fetch → knowledge/ save pipeline.

Reads research gaps from gaps/index.md, extracts keywords, searches PubMed,
parses structured results, and saves them as knowledge/ entries following the
5-step extraction protocol (exposures → outcomes → definitions → DB mappings → knowledge/).

Usage:
    python pubmed_pipeline.py search --gap "TyG Index and Mortality" --retmax 10
    python pubmed_pipeline.py search --all --retmax 5 --priority high
    python pubmed_pipeline.py search --topic "lactate clearance sepsis" --retmax 10 --save
    python pubmed_pipeline.py search --topic "lactate clearance sepsis" --retmax 10 --dry-run
    python pubmed_pipeline.py fetch --ids 12345678,87654321 --save
    python pubmed_pipeline.py fetch --ids 12345678 --save-knowledge --topic "Lactate Clearance"
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from xml.etree import ElementTree


# ── Paths ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
VARIABLES_DIR = BASE_DIR / "variables"
GAPS_FILE = BASE_DIR / "gaps" / "index.md"
EUTILS_SCRIPT = BASE_DIR / "eutils.py"


def ensure_eutils():
    """Import eutils functions. Falls back to inline implementation if eutils.py missing."""
    if EUTILS_SCRIPT.exists():
        import importlib.util
        spec = importlib.util.spec_from_file_location("eutils", str(EUTILS_SCRIPT))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    else:
        print("WARNING: eutils.py not found. Install it at project root first.", file=sys.stderr)
        sys.exit(1)


# ── Gap parser ─────────────────────────────────────────────────────────

def parse_gaps(filepath: Path = None) -> list[dict]:
    """Parse gaps/index.md into structured gap entries.

    Each entry has: title, source, description, feasibility, priority, status, section
    """
    fp = filepath or GAPS_FILE
    if not fp.exists():
        print(f"Gaps file not found: {fp}", file=sys.stderr)
        return []

    gaps = []
    current_section = ""
    current_title = ""
    current_entry = {}

    with open(fp, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip()

            # Section header (## ...)
            m = re.match(r"^##\s+(.+)", line)
            if m:
                current_section = m.group(1).strip()
                continue

            # Subsection header (### ...) — new gap entry
            m = re.match(r"^###\s+(.+)", line)
            if m:
                # Save previous entry
                if current_title and current_entry.get("description"):
                    current_entry["section"] = current_section
                    gaps.append(current_entry)
                current_title = m.group(1).strip()
                current_entry = {"title": current_title, "section": current_section}
                continue

            # Field extraction (- **Field**: Value)
            m = re.match(r"^-\s+\*\*(\w+)\*\*:\s+(.*)", line)
            if m and current_entry:
                field = m.group(1).strip()
                value = m.group(2).strip()
                current_entry[field.lower()] = value

    # Save last entry
    if current_title and current_entry.get("description"):
        current_entry["section"] = current_section
        gaps.append(current_entry)

    return gaps


def extract_keywords(gap: dict) -> str:
    """Extract search keywords from a gap description.

    Strategy:
    1. Title words (most important)
    2. Key clinical terms from description
    3. Avoid common stop words
    """
    # Start with title words (already good keywords)
    title_words = gap.get("title", "").lower()

    # Add key terms from description if present
    desc = gap.get("description", "").lower()
    # Look for quoted terms, acronyms, and clinical keywords
    quoted = re.findall(r'"([^"]+)"', desc)
    acronyms = re.findall(r'\b([A-Z]{2,})\b', desc)
    # Combine: title + quoted + acronyms
    parts = [title_words] + quoted + acronyms
    return " AND ".join(parts)


def gap_to_search_term(gap: dict) -> str:
    """Convert a gap entry into a PubMed search term string."""
    title = gap.get("title", "")
    # Clean title: remove paper references, keep core concept
    title = re.sub(r'\(Paper\s+\d+\)', '', title)
    title = re.sub(r'\(Multiple\s+papers.*?\)', '', title)
    title = re.sub(r'\(Paper\s+\d+\)', '', title)
    title = title.strip()

    # Extract key clinical terms from description
    desc = gap.get("description", "")
    # Look for specific terms in quotes or technical terms
    quoted = re.findall(r'"([^"]+)"', desc)
    # Look for specific biomarkers/conditions
    biomarkers = re.findall(r'\b(lactate|TyG|qSOFA|NLR|PLR|SII|CAR|AIP|GPR|EASIX|SHR|LAR|ePWV|ePVS|haptoglobin|bicarbonate|ramelteon|dexmedetomidine|fosfomycin|CRRT|ECMO|FiO2)\b', desc, re.IGNORECASE)

    parts = [title] + quoted + biomarkers
    # Deduplicate, filter short words
    parts = list(dict.fromkeys(parts))  # preserve order, dedup
    parts = [p for p in parts if len(p) > 2]

    if not parts:
        return title

    # Combine with AND, limit to [tiab]
    if len(parts) <= 3:
        return " AND ".join(parts) + "[tiab]"
    else:
        # Use first two most relevant parts
        return f"({parts[0]} AND {parts[1]})[tiab]"


# ── Knowledge writer ───────────────────────────────────────────────────

def create_knowledge_entry(topic: str, articles: list[dict], gap: dict = None) -> str:
    """Create a knowledge/ entry in the standard 6-section format.

    Matches the structure of knowledge/aki/overview.md
    """
    # Sanitize topic for directory name
    slug = re.sub(r'[^a-z0-9]+', '-', topic.lower()).strip('-')

    entry = f"# {topic} - Literature Review\n\n"
    entry += f"<!-- Auto-generated from PubMed search. Gap: {gap.get('title', '') if gap else ''} -->\n\n"

    # Section 1: Clinical Background
    entry += "## 1. Clinical Background\n\n"
    if articles:
        entry += f"Key findings from {len(articles)} recent PubMed articles:\n\n"
        for i, art in enumerate(articles[:5], 1):
            entry += f"{i}. **{art.get('title', 'N/A')}** ({art.get('journal', '?')}, {art.get('year', '?')})\n"
            abstract = art.get('abstract', '')[:300]
            if abstract:
                entry += f"   {abstract}...\n"
            entry += "\n"

    # Section 2: Variable Definitions
    entry += "## 2. Variable Definitions\n\n"
    entry += "Variables identified from literature:\n\n"
    variables = extract_variables_from_articles(articles)
    for v in variables[:10]:
        entry += f"- **{v['name']}** ({v['type']}): {v['desc']}\n"
    if not variables:
        entry += "_No variables auto-extracted. Manual review needed._\n"

    # Section 3: MIMIC-IV Mapping
    entry += "\n## 3. MIMIC-IV Mapping\n\n"
    entry += "Mapping suggestions based on identified variables:\n\n"
    for v in variables[:5]:
        mapping = suggest_mimic_mapping(v)
        entry += f"- {v['name']}: {mapping}\n"

    # Section 4: eICU Mapping
    entry += "\n## 4. eICU Mapping\n\n"
    entry += "Notes on eICU data availability:\n\n"
    entry += "- eICU has lower granularity for many lab values\n"
    entry += "- Baseline creatinine strategy differs (no pre-admission data)\n"
    entry += "- Urine output recording less complete\n"

    # Section 5: Potential Pitfalls
    entry += "\n## 5. Potential Pitfalls\n\n"
    entry += "| Issue | Description | Solution |\n"
    entry += "|-------|-------------|----------|\n"
    entry += "| Heterogeneous populations | Sepsis/ARDS definitions vary across studies | Use Sepsis-3 criteria consistently |\n"
    entry += "| Missing data | ICU databases have incomplete recordings | Report data availability rates |\n"
    entry += "| Confounding | Severity of illness correlates with both exposure and outcome | Use propensity scoring / LASSO |\n"

    # Section 6: References
    entry += "\n## 6. References\n\n"
    for i, art in enumerate(articles, 1):
        refs = []
        if art.get('authors'):
            authors = art['authors'].split(';')[:3]
            refs.append(', '.join(authors) + (" et al." if len(art['authors'].split(';')) > 3 else ""))
        else:
            refs.append("Unknown")
        refs.append(art.get('year', '?'))
        refs.append(f'"{art.get("title", "?")}".')
        if art.get('journal'):
            refs.append(art['journal'])
        if art.get('doi'):
            refs.append(f"doi:{art['doi']}")
        entry += f"{i}. {', '.join(refs)}\n"

    return slug, entry


def extract_variables_from_articles(articles: list[dict]) -> list[dict]:
    """Heuristic variable extraction from article abstracts.

    Looks for common clinical variable patterns.
    """
    variables = []
    seen = set()

    for art in articles:
        abstract = art.get('abstract', '').lower()

        # Common clinical variable patterns
        patterns = {
            'lactate': {'name': 'lactate_level', 'type': 'exposure', 'desc': 'Serum lactate concentration'},
            'lactate clearance': {'name': 'lactate_clearance_rate', 'type': 'exposure', 'desc': 'Rate of lactate reduction over time'},
            'sofa': {'name': 'sofa_score', 'type': 'exposure', 'desc': 'Sequential Organ Failure Assessment score'},
            'qsofa': {'name': 'qsofa_score', 'type': 'exposure', 'desc': 'Quick SOFA score'},
            'creatinine': {'name': 'serum_creatinine', 'type': 'exposure', 'desc': 'Serum creatinine level'},
            'apsiii|apacheii|sapsii': {'name': 'severity_score', 'type': 'confounder', 'desc': 'ICU severity score'},
            'vasopressor': {'name': 'vasopressor_use', 'type': 'exposure', 'desc': 'Use of vasopressor/inotrope agents'},
            'mortality|death|survival': {'name': 'mortality', 'type': 'outcome', 'desc': 'All-cause mortality'},
            'los|length.of.stay': {'name': 'los_icu', 'type': 'outcome', 'desc': 'Length of ICU stay'},
            'ventilat': {'name': 'mechanical_ventilation', 'type': 'exposure', 'desc': 'Mechanical ventilation duration'},
            'crrt|renal.replacement': {'name': 'rrt_use', 'type': 'exposure', 'desc': 'Renal replacement therapy use'},
            'fluid': {'name': 'fluid_balance', 'type': 'exposure', 'desc': 'Cumulative fluid balance'},
            'bicarbonate': {'name': 'serum_bicarbonate', 'type': 'exposure', 'desc': 'Serum bicarbonate level'},
            'neutrophil': {'name': 'neutrophil_count', 'type': 'exposure', 'desc': 'Neutrophil count'},
            'albumin': {'name': 'serum_albumin', 'type': 'exposure', 'desc': 'Serum albumin level'},
            'platelet': {'name': 'platelet_count', 'type': 'exposure', 'desc': 'Platelet count'},
            'hemoglobin|hgb': {'name': 'hemoglobin', 'type': 'exposure', 'desc': 'Hemoglobin level'},
            'wbc|leukocyte': {'name': 'wbc_count', 'type': 'exposure', 'desc': 'White blood cell count'},
            'temperature': {'name': 'body_temperature', 'type': 'exposure', 'desc': 'Body temperature'},
            'map|mean.art.pressure': {'name': 'map_target', 'type': 'exposure', 'desc': 'Mean arterial pressure target'},
        }

        for pattern, var_info in patterns.items():
            if re.search(pattern, abstract) and var_info['name'] not in seen:
                seen.add(var_info['name'])
                variables.append(var_info)

    return variables


def suggest_mimic_mapping(variable: dict) -> str:
    """Suggest MIMIC-IV table/itemid mapping for a variable."""
    mappings = {
        'lactate_level': 'labevents.itemid=50813 (lactate)',
        'lactate_clearance_rate': 'Derived from serial labevents (itemid=50813)',
        'sofa_score': 'Derived: vitals + labevents + vasopressor + gcs',
        'qsofa_score': 'Derived: respiration + gcs + systolic BP',
        'serum_creatinine': 'labevents.itemid=50912 (creatinine)',
        'severity_score': 'APACHEII/SAPSII/NEWS in chartevents',
        'vasopressor_use': 'chartevents (vasopressor) + prescriptions table',
        'mortality': 'hospital.admissions.deathtime / deaths table',
        'los_icu': 'icustays.intetime/outtime or chartevents (duration)',
        'mechanical_ventilation': 'chartevents (ventilator) + procedures table',
        'rrt_use': 'chartevents (cvvhd/crpd) + procedures table',
        'fluid_balance': 'intakeoutput (input) - chartevents (output)',
        'serum_bicarbonate': 'labevents.itemid=50820 (bicarbonate)',
        'neutrophil_count': 'labevents.itemid=51300 (neutrophils)',
        'serum_albumin': 'labevents.itemid=50876 (albumin)',
        'platelet_count': 'labevents.itemid=51265 (platelet)',
        'hemoglobin': 'labevents.itemid=50811 (hemoglobin)',
        'wbc_count': 'labevents.itemid=51300 (wbc)',
        'body_temperature': 'chartevents.itemid=223762 (temperature)',
        'map_target': 'chartevents.itemid=220045 (MAP)',
    }
    return mappings.get(variable['name'], 'Manual mapping required')


def save_knowledge(slug: str, content: str, topic_dir: str = None) -> Path:
    """Save knowledge entry following the 6-section template.

    Creates knowledge/<topic_dir>/<slug>.md or knowledge/<slug>.md
    """
    if topic_dir:
        out_dir = KNOWLEDGE_DIR / topic_dir
    else:
        # Auto-detect topic dir from section
        out_dir = KNOWLEDGE_DIR

    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{slug}.md"

    # Check if variable already exists
    if out_file.exists():
        print(f"WARNING: {out_file} already exists. Skipping.", file=sys.stderr)
        return out_file

    out_file.write_text(content, encoding="utf-8")
    print(f"Saved: {out_file}")
    return out_file


# ── Main pipeline ──────────────────────────────────────────────────────

def search_pubmed(term: str, retmax: int = 5, save: bool = False,
                  dry_run: bool = False, topic: str = None,
                  save_knowledge_flag: bool = False,
                  ids: list[str] = None) -> list[dict]:
    """Core pipeline: search → fetch → parse → (optionally save)."""
    eu = ensure_eutils()

    if ids:
        # Direct fetch by IDs
        print(f"Fetching {len(ids)} articles by PMID...")
        articles_json = eu.fetch_abstracts(ids)
        articles = json.loads(articles_json)
    else:
        # Search + fetch
        print(f"Searching PubMed: {term}")
        pmids = eu.search(term, retmax=retmax)
        if not pmids:
            print("No results found.")
            return []
        print(f"Found {len(pmids)} articles: {', '.join(pmids)}")

        articles_json = eu.fetch_abstracts(pmids)
        articles = json.loads(articles_json)

    print(f"\nParsed {len(articles)} articles with structured data:\n")
    for i, art in enumerate(articles, 1):
        title = art.get('title', '(no title)')[:80]
        print(f"  {i}. [{art.get('pmid', '?')}] {title}")

    if dry_run:
        print("\n[Dry run — not saving]")
        return articles

    if save_knowledge_flag and articles:
        topic_name = topic or (articles[0].get('title', '')[:50] + "...")
        slug, content = create_knowledge_entry(topic_name, articles)
        save_knowledge(slug, content, topic_dir=None)
    elif save:
        # Save raw JSON
        out = BASE_DIR / "pubmed_results.json"
        out.write_text(json.dumps(articles, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved raw results: {out}")

    return articles


def search_gaps_to_pubmed(priority: str = None, retmax: int = 5, save: bool = False) -> None:
    """Search PubMed for all (or filtered) research gaps."""
    gaps = parse_gaps()
    if not gaps:
        print("No gaps found in index.")
        return

    if priority:
        gaps = [g for g in gaps if g.get("priority") == priority]
        print(f"Filtered to {len(gaps)} gaps with priority={priority}")

    print(f"Processing {len(gaps)} gaps...\n")

    for i, gap in enumerate(gaps, 1):
        term = gap_to_search_term(gap)
        title = gap.get("title", "Unknown")[:50]
        section = gap.get("section", "")

        print(f"[{i}/{len(gaps)}] Gap: {title}")
        print(f"  Section: {section}")
        print(f"  Search term: {term}")

        try:
            articles = search_pubmed(term, retmax=min(retmax, 5), save=save, topic=section)
            if articles:
                slug, content = create_knowledge_entry(
                    title.replace('/', '-').strip(),
                    articles,
                    gap=gap
                )
                save_knowledge(slug, content, topic_dir=None)
            print()
        except Exception as e:
            print(f"  ERROR: {e}", file=sys.stderr)
            print()


# ── CLI ────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="PubMed → Knowledge pipeline")
    sub = parser.add_subparsers(dest="command")

    # search
    p_search = sub.add_parser("search", help="Search PubMed and optionally save")
    p_search.add_argument("term", nargs="?", help="Search term (or use --ids/--gap)")
    p_search.add_argument("--retmax", type=int, default=5, help="Max results")
    p_search.add_argument("--save", action="store_true", help="Save raw JSON")
    p_search.add_argument("--dry-run", action="store_true", help="Show results without saving")
    p_search.add_argument("--topic", help="Topic name for knowledge entry")
    p_search.add_argument("--save-knowledge", action="store_true", help="Save as knowledge/ entry")
    p_search.add_argument("--ids", help="Comma-separated PMIDs (skip search)")

    # gaps
    p_gaps = sub.add_parser("gaps", help="Search all gaps")
    p_gaps.add_argument("--retmax", type=int, default=5)
    p_gaps.add_argument("--priority", choices=["high", "medium", "low"])
    p_gaps.add_argument("--save", action="store_true")

    args = parser.parse_args()

    if args.command == "search":
        ids = None
        if args.ids:
            ids = [x.strip() for x in args.ids.split(",")]

        search_pubmed(
            term=args.term or "",
            retmax=args.retmax,
            save=args.save,
            dry_run=args.dry_run,
            topic=args.topic,
            save_knowledge_flag=args.save_knowledge,
            ids=ids,
        )

    elif args.command == "gaps":
        search_gaps_to_pubmed(
            priority=args.priority,
            retmax=args.retmax,
            save=args.save,
        )

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
