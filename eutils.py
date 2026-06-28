#!/usr/bin/env python3
"""
NCBI E-utilities PubMed search and fetch tool.

Usage:
    python eutils.py search "sepsis lactate mortality" --retmax 10
    python eutils.py fetch --ids 34567890,34567891 --rettype abstract
    python eutils.py summary --term "COVID-19 ICU" --retmax 5
    python eutils.py pubmed-to-pdf --ids 34567890 --output papers/

Requires: Python 3.8+, no third-party dependencies (stdlib only)

Contact: ncbi-einfo@ncbi.nlm.nih.gov (recommended for high-volume use)
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree

# ── Configuration ──────────────────────────────────────────────────────
# Load from .env file if present (required by .gitignore)
_DOTENV_PATH = Path(__file__).resolve() / ".env"
if _DOTENV_PATH.exists():
    with open(_DOTENV_PATH, encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if not _line or _line.startswith("#") or "=" not in _line:
                continue
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())

EMAIL = os.environ.get("NCBI_EMAIL", "your@email.com")
API_KEY = os.environ.get("NCBI_API_KEY", "")


BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
EMAIL = "your@email.com"  # <-- change this (NCBI rate-limits unregistered users to 3/min)
API_KEY = ""  # <-- optional: get free API key from https://account.ncbi.nlm.nih.gov/connect


def _url(path: str, params: dict) -> str:
    """Build a full E-utilities URL with email + api_key."""
    params["email"] = EMAIL
    if API_KEY:
        params["api_key"] = API_KEY
    query = urllib.parse.urlencode(params)
    return f"{BASE}/{path}?{query}"


def _get(path: str, params: dict) -> str:
    """GET request, return raw text."""
    url = _url(path, params)
    req = urllib.request.Request(url, headers={"User-Agent": "pubmed-eutils/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def _json(path: str, params: dict) -> dict:
    """GET request, return parsed JSON."""
    return json.loads(_get(path, params))


# ── esearch: find PMIDs ──────────────────────────────────────────────

def esearch(term: str, db: str = "pubmed", retmax: int = 5, retstart: int = 0, translate: bool = False) -> dict:
    """Search PubMed. Returns raw dict with idlist, count, translationset.

    Args:
        term: Search term. Use [tiab] for title/abstract, [mesh] for MeSH, etc.
        translate: If True, let PubMed auto-translate to MeSH (default for convenience).
    """
    if translate:
        return _json("esearch.fcgi", {
            "db": db, "term": term, "retmax": retmax, "retstart": retstart, "retmode": "json"
        })
    else:
        return _json("esearch.fcgi", {
            "db": db, "term": term, "retmax": retmax, "retstart": retstart, "retmode": "json"
        })


def search(term: str, retmax: int = 5, db: str = "pubmed") -> list[str]:
    """Search and return just the list of PMID strings."""
    result = esearch(term, db, retmax)
    return result["esearchresult"]["idlist"]


# ── efetch: get full records ─────────────────────────────────────────

def efetch(ids: list[str], rettype: str = "abstract", retmode: str = "text", db: str = "pubmed") -> str:
    """Fetch full records. rettype: abstract | bib | xml | medline."""
    if retmode == "xml":
        # XML mode: ids as comma-separated, also try uids param
        uid_str = ",".join(ids)
        xml_text = _get("efetch.fcgi", {"db": db, "id": uid_str, "rettype": rettype, "retmode": "xml"})
        return xml_text
    uid_str = ",".join(ids)
    return _get("efetch.fcgi", {"db": db, "id": uid_str, "rettype": rettype, "retmode": retmode})


# ── elink: find related articles ─────────────────────────────────────

def elink(pmids: list[str], dbfrom: str = "pubmed", dbto: str = "pubmed") -> dict:
    """Find related articles in another database."""
    return _json("elink.fcgi", {
        "dbfrom": dbfrom, "db": dbto, "id": ",".join(pmids), "retmode": "json"
    })


# ── esummary: quick metadata ─────────────────────────────────────────

def esummary(ids: list[str], db: str = "pubmed") -> list[dict]:
    """Get quick metadata for a list of PMIDs."""
    return _json("esummary.fcgi", {"db": db, "id": ",".join(ids), "retmode": "json"})["result"]


# ── High-level helpers ───────────────────────────────────────────────

def search_and_summary(term: str, retmax: int = 5) -> None:
    """Search + print a summary table."""
    pmids = search(term, retmax)
    if not pmids:
        print("No results.")
        return
    summary = esummary(pmids)
    print(f"\n{'PMID':<15} {'Year':<10} {'Source'}")
    print("-" * 100)
    for p in pmids:
        info = summary.get(p, {})
        pub_date = info.get("pubdate", "")
        year = pub_date.split()[0] if pub_date.split() else "?"
        title = info.get("title", "(no title)")[:70]
        source = info.get("source", "")[:25]
        print(f"{p:<15} {year:<10} {source:<25} {title}")


def fetch_abstracts(pmids: list[str]) -> str:
    """Fetch PubMed XML and parse into structured dicts."""
    xml_text = efetch(pmids, rettype="abstract", retmode="xml")
    articles = []
    try:
        root = ElementTree.fromstring(xml_text)
        NS = {"p": "http://www.ncbi.nlm.nih.gov/Pubmed/Article"}
        for article in root.findall(".//PubmedArticle"):
            info = {}

            # PMID from MedlineCitation
            medline = article.find("MedlineCitation")
            pmid_node = medline.find("PMID")
            info["pmid"] = pmid_node.text if pmid_node is not None else "?"

            # Article metadata lives under MedlineCitation/Article
            art = medline.find("Article")
            if art is not None:
                # Journal
                journal = art.find(".//Journal/Title")
                info["journal"] = journal.text if journal is not None else "?"

                # Title
                title = art.find(".//ArticleTitle")
                info["title"] = title.text if title is not None else "?"

                # Abstract — AbstractText may have a Label attr
                abstract_parts = []
                for ab in art.findall(".//AbstractText"):
                    label = ab.get("Label", "")
                    text = ab.text or ""
                    abstract_parts.append(f"{label}: {text}" if label else text)
                info["abstract"] = "\n".join(abstract_parts) if abstract_parts else ""

                # Year from JournalIssue/PubDate
                pub_date = art.find(".//Journal/JournalIssue/PubDate")
                if pub_date is None:
                    pub_date = art.find(".//PubDate")
                year = "?"
                if pub_date is not None:
                    y = pub_date.find("Year")
                    year = y.text if y is not None else "?"
                info["year"] = year

                # Authors from AuthorList
                authors = []
                author_list = art.find("AuthorList")
                if author_list is None:
                    author_list = art.find(".//AuthorList")
                if author_list is not None:
                    for au in author_list.findall("Author"):
                        last = au.find("LastName")
                        fore = au.find("ForeName")
                        if last is not None and fore is not None:
                            authors.append(f"{last.text} {fore.text}")
                info["authors"] = "; ".join(authors) if authors else "?"

                # Keywords
                kw_list = art.find(".//KeywordList")
                if kw_list is not None:
                    info["keywords"] = [kw.text for kw in kw_list.findall("Keyword") if kw.text]
                else:
                    info["keywords"] = []

            # MeSH terms from MedlineCitation
            mesh_list = []
            for mesh in medline.findall(".//MeshHeading"):
                descriptor = mesh.find("DescriptorName")
                if descriptor is not None:
                    mesh_list.append(descriptor.text)
            info["mesh"] = mesh_list

            # DOI from PubmedData/ArticleIdList
            pubmed_data = article.find("PubmedData")
            if pubmed_data is not None:
                for aid in pubmed_data.findall(".//ArticleId"):
                    if aid.get("IdType") == "doi":
                        info["doi"] = aid.text
                        break
                # Publication status
                status = pubmed_data.find("PublicationStatus")
                info["status"] = status.text if status is not None else "?"

            articles.append(info)
    except ElementTree.ParseError as e:
        print(f"XML parse error: {e}", file=sys.stderr)
        print(xml_text[:500], file=sys.stderr)
        return xml_text
    return json.dumps(articles, indent=2, ensure_ascii=False)


def export_bibtex(articles: list[dict], output_file: str = "references.bib") -> str:
    """Export articles as BibTeX entries."""
    lines = ["% Auto-generated by graphify eutils.py", ""]
    for art in articles:
        pmid = art.get("pmid", "????")
        year = art.get("year", "?")
        if year == "?":
            year = datetime.now().year
        title = art.get("title", "Untitled")
        # Clean title for BibTeX key
        clean_title = re.sub(r'[^a-zA-Z0-9]', '', title)[:20]
        authors = art.get("authors", "Unknown")
        author_list = [a.strip() for a in authors.split(";") if a.strip()]
        # Format: Last, F.
        formatted_authors = []
        for a in author_list[:6]:  # Max 6 authors in BibTeX
            parts = a.split()
            if len(parts) >= 2:
                formatted_authors.append(f"{parts[-1]}, {' '.join(parts[:-1])}")
            elif len(parts) == 1:
                formatted_authors.append(parts[0])
        if len(author_list) > 6:
            formatted_authors.append("et al.")
        author_str = " and ".join(formatted_authors)

        journal = art.get("journal", "Unknown Journal")
        doi = art.get("doi", "")

        key = f"{year}{author_list[0].split()[-1] if author_list else 'Anonymous'}{clean_title[:4]}"

        lines.append(f"@article{{{key},")
        lines.append(f"  title = {{{title}}},")
        lines.append(f"  author = {{{author_str}}},")
        lines.append(f"  journal = {{{journal}}},")
        lines.append(f"  year = {{{year}}},")
        if doi:
            lines.append(f"  doi = {{{doi}}},")
        lines.append(f"  pmid = {{{pmid}}},")
        lines.append("}]")
        lines.append("")

    content = "\n".join(lines)
    Path(output_file).write_text(content, encoding="utf-8")
    logger.info("BibTeX saved to %s", output_file)
    return content


def fetch_full_text(pmid: str, output_dir: str = "papers") -> Path:
    """
    Fetch full text for a PMID via PubMed Central OA or Europe PMC API.

    Tries multiple sources:
    1. PubMed Central OA (via NCBI E-utilities)
    2. Europe PMC REST API (free, no rate limit)
    3. CrossRef DOI lookup + publisher PDF
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Try Europe PMC first (more reliable for full text)
    try:
        url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmid}/fullTextXML"
        resp = urllib.request.urlopen(url, timeout=30)
        if resp.status == 200:
            xml = resp.read().decode("utf-8")
            path = out / f"{pmid}_fulltext.xml"
            path.write_text(xml, encoding="utf-8")
            logger.info("Full text saved: %s", path)
            return path
    except Exception:
        pass

    # Try PMC link
    links = elink([pmid], dbfrom="pubmed", dbto="pmc")
    pmc_ids = links.get("linksets", {}).get("linkset", [{}])[0].get("links", [])

    if pmc_ids:
        xml = efetch(pmc_ids, db="pmc", rettype="xml", retmode="xml")
        path = out / f"{pmid}_fulltext.xml"
        path.write_text(xml, encoding="utf-8")
        logger.info("Full text saved: %s", path)
        return path

    # Fallback: try CrossRef for DOI
    summary = esummary([pmid])
    info = summary.get(pmid, {})
    doi = info.get("doi", "")

    if doi:
        logger.info("DOI found: %s. Try: https://doi.org/%s", doi, doi)
        return out / f"{pmid}_doi={doi}"

    logger.info("No full text available for PMID %s", pmid)
    print(f"Try: https://pubmed.ncbi.nlm.nih.gov/{pmid}/")
    return out / f"{pmid}_not_found"


# ── CLI ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="NCBI E-utilities PubMed client")
    sub = parser.add_subparsers(dest="command")

    # search
    p_search = sub.add_parser("search", help="Search PubMed")
    p_search.add_argument("term", help="Search term")
    p_search.add_argument("--retmax", type=int, default=5, help="Max results (default: 5)")
    p_search.add_argument("--summary", action="store_true", help="Print summary table")

    # fetch
    p_fetch = sub.add_parser("fetch", help="Fetch records by PMID")
    p_fetch.add_argument("ids", help="Comma-separated PMIDs")
    p_fetch.add_argument("--rettype", default="abstract", choices=["abstract", "bib", "xml", "medline"])
    p_fetch.add_argument("--structured", action="store_true", help="Parse XML into JSON structs")

    # related
    p_related = sub.add_parser("related", help="Find related articles")
    p_related.add_argument("pmids", help="Comma-separated PMIDs")
    p_related.add_argument("--db", default="pubmed", help="Target database")

    # pdf
    p_pdf = sub.add_parser("pdf", help="Try to download PDF/fulltext")
    p_pdf.add_argument("pmid", help="PMID")
    p_pdf.add_argument("--output", default="papers", help="Output directory")

    # bibtex
    p_bib = sub.add_parser("bibtex", help="Export articles as BibTeX")
    p_bib.add_argument("ids", help="Comma-separated PMIDs")
    p_bib.add_argument("--output", default="references.bib", help="Output .bib file")

    # fulltext
    p_ft = sub.add_parser("fulltext", help="Fetch full text (Europe PMC / PMC OA)")
    p_ft.add_argument("pmid", help="PMID")
    p_ft.add_argument("--output", default="papers", help="Output directory")

    args = parser.parse_args()

    if args.command == "search":
        if args.summary:
            search_and_summary(args.term, args.retmax)
        else:
            pmids = search(args.term, args.retmax)
            for p in pmids:
                print(p)

    elif args.command == "fetch":
        ids = [x.strip() for x in args.ids.split(",")]
        if args.structured:
            print(fetch_abstracts(ids))
        else:
            print(efetch(ids, rettype=args.rettype))

    elif args.command == "related":
        ids = [x.strip() for x in args.pmids.split(",")]
        print(json.dumps(elink(ids, dbto=args.db), indent=2))

    elif args.command == "pdf":
        download_pdf(args.pmid, args.output)

    elif args.command == "bibtex":
        ids = [x.strip() for x in args.ids.split(",")]
        articles_json = fetch_abstracts(ids)
        articles = json.loads(articles_json)
        export_bibtex(articles, args.output)
        print(f"BibTeX saved to {args.output}")

    elif args.command == "fulltext":
        fetch_full_text(args.pmid, args.output)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
