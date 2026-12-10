#!/usr/bin/env python3
"""
Build an XKOS-AP-NO conformant SKOS/XKOS serialisation of a classification
system from the CSVs in its folder under sources/classification-systems/.

Usage:
    python src/build_xkos_ap_no.py <system>       # one folder, e.g. meteorites, dana, strunz
    python src/build_xkos_ap_no.py --all          # every folder
    python src/build_xkos_ap_no.py --list         # show the systems and their output files
    python src/build_xkos_ap_no.py <system> --no-report

Every system is laid out the same way. The folder holds one workbook, from
which `python src/build_classification_csvs.py <system>` writes the CSVs this
script reads (edit the workbook, never the CSVs). The CSV file names share a
stem, found from the single *_classification_scheme.csv in the folder:
    <stem>_classification_scheme.csv  scheme-level metadata as key,value,notes rows
    <stem>_classification.csv         the items, one row per concept
    <stem>_ranks.csv                  the ranks, highest first (order 1)
    <stem>_sources.csv                bibliography -> dct:BibliographicResource
Other CSVs in the folder (closure, data dictionary, candidate rows) are not read.

Scheme metadata (REQUIRED_META lists the required keys). A value may reference
another key as {key}, e.g. level_namespace = {base_iri}/level/, so the base
domain is edited in one place. Optional keys:
    modified          dct:modified and dcat:version (date-based versioning);
                      blank -> the build date
    kos_type          bartoc:kos-type (NKOS KOS Types IRI); required by validate-ttl.py
    version           edition of the source classification -> owl:versionInfo
                      (dcat:version is reserved for the date-based version)
    value_set_uri     where the hierarchy was taken from -> prov:wasDerivedFrom
    notation_pattern  regex every non-root code must match; checked (warning), not serialised
Any other key is listed as not serialised in the run summary, never dropped silently.

Output: <slug>.ttl, where <slug> is the last path segment of base_iri (e.g.
meteorite-classification), written both next to the CSVs and to data/vocabs/
(the copy the publisher picks up), so the two never drift apart.
Profile: sources/schemas/xkos/xkos-ap-no-shacl-v1.ttl (Norwegian application
profile of XKOS).

Ranks (<stem>_ranks.csv; columns rank, order, depth, name, definition,
notation_pattern, notation_note, concept_count):
  Each rank is a skos:Concept <rank_namespace><rank> in the rank scheme
  (rank_scheme_iri), with skos:prefLabel = name, skos:definition = definition,
  skos:notation = order, chained by xkos:next / xkos:previous in order. Level
  n (xkos:ClassificationLevel <level_namespace><rank>, xkos:depth = depth) is
  xkos:organizedBy rank n and carries xkos:notationPattern = notation_pattern
  and rdfs:comment = notation_note when given. xkos:numberOfLevels is the
  number of ranks.

Item column -> RDF mapping:
  id          -> row key only (hierarchy joins); the item IRI is minted from
                 `name` as a lower-case hyphenated slug, <concept_namespace><slug>,
                 matching the IRI pattern of the other geospecimens vocabularies.
                 dct:identifier carries the same slug literal.
  parent_id   -> skos:broader + xkos:specializes (inverses asserted)
  rank        -> skos:member from the matching xkos:ClassificationLevel; must
                 be `root` (the single parentless row) or a rank in <stem>_ranks.csv
  code        -> skos:notation (plain literal)
  name        -> skos:prefLabel @en
  description -> skos:definition @en  (AP-NO requires a Literal, not a note instance)
  source      -> dct:source -> <reference_namespace><cite_key> (short forms
                 from <stem>_sources.csv substring-matched in the field)
  notes       -> skos:editorialNote @en
  depth, materialized_path, path_labels -> not serialised (derivable)
  Any other column (uuid, parent_uuid, formula, ...) is listed as not
  serialised in the run summary.

Checks (the build of a system stops on an error; warnings are reported):
  error    missing CSV, missing/unresolved scheme key, non-ISO date,
           source_reference not a cite_key, duplicate concept slugs, rank
           value not in the ranks table, rank orders not 1..n, no or several
           root rows
  warning  concept_count in the ranks table differs from the actual count, a
           child's rank is not below its parent's rank, a code does not match
           the rank's or the scheme's notation_pattern
A Markdown summary goes to docs/validation_results/build_xkos_ap_no-<timestamp>.md.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import DCTERMS, FOAF, OWL, PROV, RDF, RDFS, SKOS, XSD

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validation_report import FileResult, relpath, write_report  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SYSTEMS_DIR = ROOT / "sources" / "classification-systems"
VOCABS_DIR = ROOT / "data" / "vocabs"

XKOS    = Namespace("http://rdf-vocabulary.ddialliance.org/xkos#")
UNESKOS = Namespace("http://purl.org/umu/uneskos#")
REG     = Namespace("http://purl.org/linked-data/registry#")
BARTOC  = Namespace("http://bartoc.org/")
DCAT    = Namespace("http://www.w3.org/ns/dcat#")  # rdflib's closed DCAT lacks dcat:version

REQUIRED_META = [
    "base_iri", "scheme_iri", "concept_namespace", "concept_prefix",
    "level_namespace", "level_prefix", "rank_namespace", "rank_prefix",
    "reference_namespace", "reference_prefix", "title", "description",
    "source_reference", "creator_iri", "language_iri", "created", "status",
    "publisher_iri", "publisher_name", "publisher_homepage", "rank_scheme_iri",
    "rank_scheme_title", "rank_scheme_description",
]
OPTIONAL_META = ["modified", "kos_type", "version", "value_set_uri", "notation_pattern"]

ITEM_COLS = ["id", "parent_id", "rank", "code", "name", "description", "source", "notes"]
ITEM_COLS_DERIVED = ["depth", "materialized_path", "path_labels"]  # derivable; not serialised
RANK_COLS = ["rank", "order", "name", "definition"]
RANK_COLS_OPTIONAL = ["depth", "notation_pattern", "notation_note", "concept_count"]

SCHEME_SUFFIX = "_classification_scheme.csv"
ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class BuildError(Exception):
    """A finding that stops the build of one system."""


# ----------------------------------------------------------------- discovery
def list_systems() -> list[Path]:
    return sorted(p for p in SYSTEMS_DIR.iterdir() if p.is_dir())


def system_stem(system_dir: Path) -> str:
    """The shared file-name stem, from the single *_classification_scheme.csv."""
    found = sorted(system_dir.glob(f"*{SCHEME_SUFFIX}"))
    if len(found) != 1:
        raise BuildError(
            f"expected one *{SCHEME_SUFFIX} in {relpath(system_dir)}, found "
            f"{[p.name for p in found]}; run build_classification_csvs.py {system_dir.name} first")
    return found[0].name[: -len(SCHEME_SUFFIX)]


def read_csv(path: Path, required_cols: list[str]) -> list[dict[str, str]]:
    if not path.is_file():
        raise BuildError(f"missing {relpath(path)}; run build_classification_csvs.py "
                         f"{path.parent.name} first")
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [{k: (v or "").strip() for k, v in r.items() if k is not None} for r in reader]
        cols = reader.fieldnames or []
    missing = [c for c in required_cols if c not in cols]
    if missing:
        raise BuildError(f"{path.name} lacks column(s) {missing}")
    return rows


def slug_of(base_iri: str) -> str:
    return base_iri.rstrip("/").rsplit("/", 1)[-1]


# ----------------------------------------------------------------- metadata
def load_scheme_meta(path: Path) -> tuple[dict[str, str], list[str]]:
    """key,value rows -> dict with {key} references resolved; also the keys
    that are recorded but not serialised (for the summary)."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        meta = {r["key"].strip(): (r["value"] or "").strip()
                for r in csv.DictReader(f) if (r["key"] or "").strip()}
    ref = re.compile(r"\{([A-Za-z_]\w*)\}")  # {key}; regex quantifiers like {2} are not keys
    for _ in range(len(meta)):
        resolved = {k: ref.sub(lambda m: meta.get(m.group(1), m.group(0)), v)
                    for k, v in meta.items()}
        if resolved == meta:
            break
        meta = resolved
    missing    = [k for k in REQUIRED_META if not meta.get(k)]
    unresolved = {k: v for k, v in meta.items() if ref.search(v)}
    if missing or unresolved:
        raise BuildError(f"{path.name}: missing keys {missing}, unresolved references {unresolved}")
    for k in ("created", "modified"):
        if meta.get(k) and not ISO_DATE.fullmatch(meta[k]):
            raise BuildError(f"{path.name}: {k} {meta[k]!r} is not an ISO 8601 date (YYYY-MM-DD)")
    unused = sorted(k for k in meta if k not in REQUIRED_META and k not in OPTIONAL_META)
    return meta, unused


def load_ranks(path: Path) -> list[dict[str, str]]:
    ranks = read_csv(path, RANK_COLS)
    try:
        ranks.sort(key=lambda r: int(r["order"]))
    except ValueError as e:
        raise BuildError(f"{path.name}: order must be an integer ({e})")
    orders = [int(r["order"]) for r in ranks]
    if orders != list(range(1, len(ranks) + 1)):
        raise BuildError(f"{path.name}: order must run 1..{len(ranks)} without gaps, got {orders}")
    names = [r["rank"] for r in ranks]
    if len(set(names)) != len(names) or not all(names):
        raise BuildError(f"{path.name}: rank names must be present and unique: {names}")
    for r in ranks:
        if not r["definition"]:
            raise BuildError(f"{path.name}: rank {r['rank']} has no definition")
        if not r.get("depth"):
            r["depth"] = r["order"]
    return ranks


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# ----------------------------------------------------------------- checks
def check_items(items: list[dict[str, str]], ranks: list[dict[str, str]],
                meta: dict[str, str], stem: str, result: FileResult) -> None:
    rank_order = {r["rank"]: int(r["order"]) for r in ranks}
    bad = sorted({r["rank"] for r in items} - set(rank_order) - {"root"})
    if bad:
        raise BuildError(f"{stem}_classification.csv: rank values not in {stem}_ranks.csv: {bad}")
    roots = [r for r in items if not r["parent_id"]]
    if len(roots) != 1:
        raise BuildError(f"{stem}_classification.csv: expected one root row (empty parent_id), "
                         f"found {len(roots)}")
    if roots[0]["rank"] != "root":
        raise BuildError(f"{stem}_classification.csv: the parentless row {roots[0]['id']} must "
                         f"have rank 'root', not {roots[0]['rank']!r}")
    non_root = [r for r in items if r["parent_id"] and r["rank"] == "root"]
    if non_root:
        raise BuildError(f"{stem}_classification.csv: rank 'root' on rows with a parent: "
                         f"{[r['id'] for r in non_root][:5]}")

    slugs = Counter(slugify(r["name"]) for r in items)
    dupes = sorted(s for s, n in slugs.items() if n > 1)
    if dupes:
        raise BuildError(f"{stem}_classification.csv: duplicate concept slugs, disambiguate names: "
                         f"{dupes[:10]}{' ...' if len(dupes) > 10 else ''}")

    by_id = {r["id"]: r for r in items}
    counts = Counter(r["rank"] for r in items)
    for r in ranks:
        if r.get("concept_count"):
            try:
                expected = int(r["concept_count"])
            except ValueError:
                result.warnings.append(f"{stem}_ranks.csv: concept_count {r['concept_count']!r} "
                                       f"for rank {r['rank']} is not an integer")
                continue
            if expected != counts[r["rank"]]:
                result.warnings.append(f"{stem}_ranks.csv: rank {r['rank']} concept_count "
                                       f"{expected}, but {counts[r['rank']]} rows carry it")

    inverted = [r for r in items if r["parent_id"] and by_id[r["parent_id"]]["rank"] != "root"
                and rank_order[r["rank"]] <= rank_order[by_id[r["parent_id"]]["rank"]]]
    for r in inverted[:10]:
        p = by_id[r["parent_id"]]
        result.warnings.append(f"id {r['id']} ({r['rank']} {r['code']}) is not below its parent "
                               f"id {p['id']} ({p['rank']} {p['code']}) in rank order")
    if len(inverted) > 10:
        result.warnings.append(f"... {len(inverted) - 10} more rank-order inversions")

    def check_pattern(label: str, pattern: str, rows: list[dict[str, str]]) -> None:
        try:
            rx = re.compile(pattern)
        except re.error as e:
            result.warnings.append(f"{label} notation_pattern {pattern!r} is not a valid regex: {e}")
            return
        misses = [r for r in rows if not rx.fullmatch(r["code"])]
        if misses:
            sample = ", ".join(f"{r['code']} (id {r['id']})" for r in misses[:5])
            result.warnings.append(f"{len(misses)} of {len(rows)} {label} code(s) do not match "
                                   f"notation_pattern {pattern!r}: {sample}"
                                   f"{' ...' if len(misses) > 5 else ''}")

    for r in ranks:
        if r.get("notation_pattern"):
            check_pattern(f"{r['rank']}", r["notation_pattern"],
                          [i for i in items if i["rank"] == r["rank"]])
    if meta.get("notation_pattern"):
        check_pattern("non-root", meta["notation_pattern"], [i for i in items if i["parent_id"]])


# ----------------------------------------------------------------- graph
def build_graph(meta: dict[str, str], items: list[dict[str, str]], ranks: list[dict[str, str]],
                sources: list[dict[str, str]], stem: str) -> Graph:
    if meta["source_reference"] not in {s["cite_key"] for s in sources}:
        raise BuildError(f"source_reference {meta['source_reference']!r} is not a cite_key in "
                         f"{stem}_sources.csv")

    CONCEPT = Namespace(meta["concept_namespace"])
    LEVEL   = Namespace(meta["level_namespace"])
    RANK    = Namespace(meta["rank_namespace"])
    REFNS   = Namespace(meta["reference_namespace"])
    lang    = URIRef(meta["language_iri"])
    status  = URIRef(meta["status"])

    g = Graph()
    for p, n in [(meta["concept_prefix"], CONCEPT), (meta["level_prefix"], LEVEL),
                 (meta["rank_prefix"], RANK), (meta["reference_prefix"], REFNS),
                 ("xkos", XKOS), ("uneskos", UNESKOS), ("skos", SKOS), ("dct", DCTERMS),
                 ("dcat", DCAT), ("foaf", FOAF), ("reg", REG), ("xsd", XSD), ("prov", PROV),
                 ("owl", OWL)]:
        g.bind(p, n)

    scheme      = URIRef(meta["scheme_iri"])
    rank_scheme = URIRef(meta["rank_scheme_iri"])
    agent       = URIRef(meta["publisher_iri"])
    creator     = URIRef(meta["creator_iri"])
    modified    = meta.get("modified") or date.today().isoformat()
    modified_l  = Literal(modified, datatype=XSD.date)
    created_l   = Literal(meta["created"], datatype=XSD.date)

    by_id = {r["id"]: r for r in items}

    def iri(row_id: str) -> URIRef:
        return CONCEPT[slugify(by_id[row_id]["name"])]

    # publisher
    g.add((agent, RDF.type, FOAF.Agent))
    g.add((agent, FOAF.name, Literal(meta["publisher_name"], lang="en")))
    g.add((agent, FOAF.homepage, URIRef(meta["publisher_homepage"])))

    # bibliography
    src_by_short: dict[str, URIRef] = {}
    for s in sources:
        ref = REFNS[s["cite_key"]]
        src_by_short[s["short_form"]] = ref
        g.add((ref, RDF.type, DCTERMS.BibliographicResource))
        g.add((ref, RDFS.label, Literal(s["short_form"], lang="en")))
        g.add((ref, DCTERMS.bibliographicCitation, Literal(s["full_citation"], lang="en")))
        ident = s.get("identifier", "").strip()
        if ident.startswith("doi:"):
            g.add((ref, DCTERMS.identifier, URIRef("https://doi.org/" + ident[4:])))
        elif ident.startswith("ISBN:"):
            g.add((ref, DCTERMS.identifier, URIRef("urn:isbn:" + ident[5:])))
        elif ident.startswith("http"):
            g.add((ref, DCTERMS.identifier, URIRef(ident)))

    # the two schemes share this metadata
    for s, title, desc in ((scheme, meta["title"], meta["description"]),
                           (rank_scheme, meta["rank_scheme_title"], meta["rank_scheme_description"])):
        g.add((s, RDF.type, SKOS.ConceptScheme))
        g.add((s, DCTERMS.identifier, URIRef(str(s))))
        g.add((s, DCTERMS.title, Literal(title, lang="en")))
        g.add((s, DCTERMS.description, Literal(desc, lang="en")))
        g.add((s, DCTERMS.publisher, agent))
        g.add((s, DCTERMS.creator, creator))
        g.add((s, DCTERMS.language, lang))
        g.add((s, DCTERMS.created, created_l))
        g.add((s, DCTERMS.modified, modified_l))
        g.add((s, DCAT.version, Literal(modified)))
        g.add((s, REG.status, status))

    # main scheme only
    g.add((scheme, DCTERMS.source, REFNS[meta["source_reference"]]))
    g.add((scheme, XKOS.numberOfLevels, Literal(str(len(ranks)), datatype=XSD.positiveInteger)))
    if meta.get("kos_type"):
        g.bind("bartoc", BARTOC)
        for t in meta["kos_type"].split(","):
            if t.strip():
                g.add((scheme, BARTOC["kos-type"], URIRef(t.strip())))
    if meta.get("version"):
        g.add((scheme, OWL.versionInfo, Literal(meta["version"])))
    if meta.get("value_set_uri"):
        g.add((scheme, PROV.wasDerivedFrom, URIRef(meta["value_set_uri"])))
    g.add((rank_scheme, XKOS.numberOfLevels, Literal("1", datatype=XSD.positiveInteger)))

    # ranks: concepts in the rank scheme, highest first
    rank_iri = {r["rank"]: RANK[r["rank"]] for r in ranks}
    for n, r in enumerate(ranks):
        c = rank_iri[r["rank"]]
        g.add((c, RDF.type, SKOS.Concept))
        g.add((c, SKOS.prefLabel, Literal(r["name"], lang="en")))
        g.add((c, SKOS.definition, Literal(r["definition"], lang="en")))
        g.add((c, SKOS.notation, Literal(r["order"])))   # 1 = highest
        if n + 1 < len(ranks):                            # next = the rank below
            below = rank_iri[ranks[n + 1]["rank"]]
            g.add((c, XKOS.next, below))
            g.add((below, XKOS.previous, c))
        g.add((c, SKOS.inScheme, rank_scheme))
        g.add((c, REG.status, status))
        g.add((c, SKOS.topConceptOf, rank_scheme))
        g.add((rank_scheme, SKOS.hasTopConcept, c))
        g.add((rank_scheme, UNESKOS.contains, c))

    # levels, one per rank
    level_iri = {r["rank"]: LEVEL[r["rank"]] for r in ranks}
    for r in ranks:
        lvl = level_iri[r["rank"]]
        g.add((lvl, RDF.type, XKOS.ClassificationLevel))
        g.add((lvl, SKOS.prefLabel, Literal(f"{r['name']} level", lang="en")))
        g.add((lvl, XKOS.depth, Literal(r["depth"], datatype=XSD.positiveInteger)))
        g.add((lvl, XKOS.organizedBy, rank_iri[r["rank"]]))
        if r.get("notation_pattern"):
            g.add((lvl, XKOS.notationPattern, Literal(r["notation_pattern"])))
        if r.get("notation_note"):
            g.add((lvl, RDFS.comment, Literal(r["notation_note"], lang="en")))

    # ordered, explicitly typed rdf:List for xkos:levels
    head = BNode()
    Collection(g, head, [level_iri[r["rank"]] for r in ranks])
    node = head
    while node != RDF.nil:
        g.add((node, RDF.type, RDF.List))
        node = g.value(node, RDF.rest)
    g.add((RDF.nil, RDF.type, RDF.List))   # axiomatic; required by sh:class rdf:List
    g.add((scheme, XKOS.levels, head))

    # items
    for row in items:
        c = iri(row["id"])
        g.add((c, RDF.type, SKOS.Concept))
        g.add((c, SKOS.prefLabel, Literal(row["name"], lang="en")))
        g.add((c, SKOS.notation, Literal(row["code"])))
        g.add((c, DCTERMS.identifier, Literal(slugify(row["name"]))))
        g.add((c, SKOS.inScheme, scheme))
        g.add((c, REG.status, status))
        g.add((c, UNESKOS.memberOf, scheme))
        g.add((scheme, UNESKOS.contains, c))
        if row["description"]:
            g.add((c, SKOS.definition, Literal(row["description"], lang="en")))
        if row["notes"]:
            g.add((c, SKOS.editorialNote, Literal(row["notes"], lang="en")))
        for short, ref in src_by_short.items():      # provenance: short forms in the source field
            if short in row["source"]:
                g.add((c, DCTERMS.source, ref))
        if row["parent_id"]:
            p = iri(row["parent_id"])
            g.add((c, SKOS.broader, p))
            g.add((c, XKOS.specializes, p))
            g.add((p, SKOS.narrower, c))
            g.add((p, XKOS.generalizes, c))
        else:
            g.add((c, SKOS.topConceptOf, scheme))
            g.add((scheme, SKOS.hasTopConcept, c))
        if row["rank"] in level_iri:                 # the root carries no rank level
            g.add((level_iri[row["rank"]], SKOS.member, c))
    return g


# ----------------------------------------------------------------- driver
def build(system_dir: Path) -> FileResult:
    """Build one system; findings go in the result, errors stop that system."""
    result = FileResult(system_dir.name)
    try:
        stem = system_stem(system_dir)
        meta, unused_keys = load_scheme_meta(system_dir / f"{stem}{SCHEME_SUFFIX}")
        items   = read_csv(system_dir / f"{stem}_classification.csv", ITEM_COLS)
        ranks   = load_ranks(system_dir / f"{stem}_ranks.csv")
        sources = read_csv(system_dir / f"{stem}_sources.csv", ["cite_key", "short_form", "full_citation"])
        check_items(items, ranks, meta, stem, result)
        g = build_graph(meta, items, ranks, sources, stem)
    except BuildError as e:
        print(f"ERROR [{system_dir.name}]: {e}", file=sys.stderr)
        result.errors.append(str(e))
        return result

    slug = slug_of(meta["base_iri"])
    result.name = f"{system_dir.name} -> {slug}.ttl"
    ttl = g.serialize(format="turtle")
    for out in (system_dir / f"{slug}.ttl", VOCABS_DIR / f"{slug}.ttl"):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(ttl, encoding="utf-8")
        print(f"  written: {relpath(out)}")
    result.notes.append(f"{len(items)} concepts, {len(ranks)} ranks "
                        f"({', '.join(r['rank'] for r in ranks)}), {len(g)} triples")
    extra_cols = [c for c in items[0] if c not in ITEM_COLS + ITEM_COLS_DERIVED] if items else []
    if extra_cols:
        result.notes.append(f"{stem}_classification.csv columns not serialised: {extra_cols}")
    if unused_keys:
        result.notes.append(f"{stem}{SCHEME_SUFFIX} keys recorded but not serialised: {unused_keys}")
    for w in result.warnings:
        print(f"  WARNING: {w}")
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("system", nargs="?", help="folder name under sources/classification-systems/")
    ap.add_argument("--all", action="store_true", help="build every classification system")
    ap.add_argument("--list", action="store_true", help="list the systems and exit")
    ap.add_argument("--no-report", action="store_true",
                    help="do not write a summary report to docs/validation_results/")
    args = ap.parse_args()

    if args.list:
        for d in list_systems():
            try:
                stem = system_stem(d)
                meta, _ = load_scheme_meta(d / f"{stem}{SCHEME_SUFFIX}")
                print(f"{d.name:<14} {stem:<12} -> data/vocabs/{slug_of(meta['base_iri'])}.ttl")
            except BuildError as e:
                print(f"{d.name:<14} (not buildable: {e})")
        return
    if args.all:
        dirs = list_systems()
    elif args.system:
        dirs = [SYSTEMS_DIR / args.system]
        if not dirs[0].is_dir():
            ap.error(f"no such folder: {relpath(dirs[0])}; choose one of "
                     f"{[d.name for d in list_systems()]}")
    else:
        ap.error(f"give a system folder name or --all; systems: {[d.name for d in list_systems()]}")

    results = []
    for d in dirs:
        print(relpath(d))
        results.append(build(d))
    if not args.no_report:
        report = write_report("build_xkos_ap_no",
                              "XKOS classification build checks (build_xkos_ap_no.py)",
                              results, scope=", ".join(d.name for d in dirs))
        print(f"Report: {relpath(report)}")
    sys.exit(1 if any(r.errors for r in results) else 0)


if __name__ == "__main__":
    main()
