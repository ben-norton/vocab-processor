#!/usr/bin/env python3
"""
Build a classification schema: a description of the structure of a
classification system (its levels, the rank at each level, the notation pattern
of the codes at each level) that holds none of the system's items. The output
is XKOS and conforms to the XKOS-AP-NO profile.

Usage:
    python src/build_classification_schema.py <id>                  # build
    python src/build_classification_schema.py <id> --from-system S  # first copy the dataset of
                                                                    # sources/classification-systems/S
    python src/build_classification_schema.py --all
    python src/build_classification_schema.py --list
    python src/build_classification_schema.py <id> --prompt         # ask even when not on a terminal
    python src/build_classification_schema.py <id> --no-prompt      # never ask; missing fields are errors
    python src/build_classification_schema.py <id> --no-report

Source: sources/classification-schemas/<id>/   (<id> is the schema id; the
schema's slug, <id>-classification-schema, is the last segment of its IRI and
the output file name)
    dataset/            a copy of the classification system: its CSVs.
                        --from-system copies them (all but *_closure.csv, which
                        is derivable). Tables are found by file-name suffix:
                          *_classification.csv         items (required; columns id,
                                                       parent_id, rank, code)
                          *_ranks.csv                  one row per rank (optional)
                          *_classification_scheme.csv  key,value metadata (optional)
                          *_sources.csv                bibliography (optional)
    schema-fields.json  where each schema field that the items cannot supply
                        comes from. Written by the prompts; edit it by hand to
                        change an answer.

Fields. What can be derived from the items is derived: the levels (the distinct
`rank` values) and an example code for each. Their order can be derived too
(by the depth most of a rank's items sit at), but that is only right when no
branch skips a rank, so `order` is asked for and a ranks-table column preferred. Every other field is given in schema-fields.json as one of
    {"value": "text"}     a single string (in "levels": shared by all levels)
    {"column": "name"}    in "levels": a column of the ranks table, joined on its
                          `rank` column; in "schema": a key of the key,value
                          metadata table ({key} references are resolved)
    null                  an optional field deliberately left empty
A field missing from the file is asked for on the terminal, with a suggestion
when the dataset has a column or key of the same name; the answer is saved. At
the prompt type the text itself, or =name to map a column, or press Enter to
take the suggestion (or to leave an optional field empty). Without a terminal
(or with --no-prompt) a missing required field is an error naming the field.

    "schema" fields   title, description, classification_iri, publisher_iri,
                      publisher_name, language_iri, status, kos_type, created (required);
                      classification_title, publisher_homepage, creator_iri,
                      modified, iri, classification_rank_namespace (optional)
    "levels" fields   definition (required); name, order, notation_pattern,
                      notation_note (optional)

Output: data/classification-schemas/<id>-classification-schema.ttl, which the
publisher serves at the schema IRI. Schemas have their own namespace, /schema/,
where the classification systems use /def/:
https://kos.geospecimens.org/schema/<id>-classification-schema (the system is
https://kos.geospecimens.org/def/<id>-classification), with ranks, levels and references beneath it at /rank/, /level/ and /reference/.

RDF model. The schema is itself a small XKOS classification whose categories
are the ranks, so every XKOS-AP-NO class is used as the profile defines it:
  <schema>         skos:ConceptScheme; dct:identifier, dct:title,
                   dct:description, dct:publisher / dct:creator (foaf:Agent),
                   dct:language, dct:created, dct:modified, dcat:version,
                   reg:status, bartoc:kos-type, xkos:numberOfLevels, xkos:levels (ordered
                   rdf:List), skos:hasTopConcept (the highest rank),
                   uneskos:contains, dct:subject <classification> (the system
                   described), dct:source (from the sources table)
  <schema>/level/<rank>  xkos:ClassificationLevel; skos:prefLabel, xkos:depth,
                   skos:member and xkos:organizedBy <schema>/rank/<rank>,
                   xkos:notationPattern, rdfs:comment (notation_note),
                   skos:example (the first code at that rank matching the pattern)
  <schema>/rank/<rank>  skos:Concept; skos:prefLabel, skos:definition, skos:notation
                   (order), dct:identifier, skos:inScheme, reg:status,
                   xkos:isPartOf / xkos:hasPart (the rank above / below),
                   xkos:previous / xkos:next, and skos:exactMatch to the
                   classification's own rank concept when
                   classification_rank_namespace is given

Checks (an error stops that schema; warnings are reported):
  error    no dataset or items table, missing item columns, no or several root
           rows, a required field missing, a mapped column or key that does not
           exist, a level without a value for a required field, non-ISO dates,
           any XKOS-AP-NO constraint not met by the output (the constraints of
           sources/schemas/xkos/xkos-ap-no-shacl-v1.ttl for skos:ConceptScheme,
           xkos:ClassificationLevel, skos:Concept and rdf:List)
  warning  a rank whose items sit at more than one depth, codes that do not
           match their level's notation_pattern, a ranks-table row for a rank
           no item carries
A Markdown summary goes to
docs/validation_results/build_classification_schema-<timestamp>.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import DCTERMS, FOAF, RDF, RDFS, SKOS, XSD

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validation_report import FileResult, relpath, write_report  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SOURCES_DIR = ROOT / "sources" / "classification-schemas"
SYSTEMS_DIR = ROOT / "sources" / "classification-systems"
SCHEMAS_DIR = ROOT / "data" / "classification-schemas"
FIELDS_FILE = "schema-fields.json"
SITE = "https://kos.geospecimens.org/schema"
BARTOC_KOS_TYPE = URIRef("http://bartoc.org/kos-type")
NKOS_TYPES = "http://w3id.org/nkos/nkostype#"
SLUG_SUFFIX = "-classification-schema"


def schema_slug(schema_id: str) -> str:
    """Last segment of the schema IRI and stem of the output file."""
    return schema_id + SLUG_SUFFIX

XKOS    = Namespace("http://rdf-vocabulary.ddialliance.org/xkos#")
UNESKOS = Namespace("http://purl.org/umu/uneskos#")
REG     = Namespace("http://purl.org/linked-data/registry#")
DCAT    = Namespace("http://www.w3.org/ns/dcat#")  # rdflib's closed DCAT lacks dcat:version
EU_LANGUAGE = re.compile(r"https?://publications\.europa\.eu/resource/authority/language/")

ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
ID_RE = re.compile(r"[A-Za-z0-9._-]+")
TABLES = {  # table -> file-name suffix
    "items": "_classification.csv",
    "levels": "_ranks.csv",
    "metadata": "_classification_scheme.csv",
    "sources": "_sources.csv",
}
ITEM_COLS = ["id", "parent_id", "rank", "code"]

# name -> (required, what it is). Order is the order of the prompts.
SCHEMA_FIELDS = {
    "title": (True, "title of the classification schema (dct:title)"),
    "description": (True, "description of the classification schema (dct:description)"),
    "classification_iri": (True, "IRI of the classification system the schema describes (dct:subject)"),
    "classification_title": (False, "title of that classification system"),
    "publisher_iri": (True, "IRI of the publisher (dct:publisher, a foaf:Agent)"),
    "publisher_name": (True, "name of the publisher (foaf:name)"),
    "publisher_homepage": (False, "home page of the publisher (foaf:homepage)"),
    "creator_iri": (False, "IRI of the creator (dct:creator); empty = the publisher"),
    "language_iri": (True, "language, an EU language authority IRI (dct:language)"),
    "status": (True, "registry status IRI of the schema and its ranks (reg:status)"),
    "kos_type": (True, "KOS type, an NKOS KOS Types IRI (bartoc:kos-type); for a classification schema "
                       f"{NKOS_TYPES}classification_schema"),
    "created": (True, "date first built, YYYY-MM-DD (dct:created)"),
    "modified": (False, "date last changed, YYYY-MM-DD (dct:modified); empty = the build date"),
    "iri": (False, f"IRI of the schema; empty = {SITE}/<id>{SLUG_SUFFIX}"),
    "classification_rank_namespace": (False, "namespace of the classification's own rank concepts "
                                             "(skos:exactMatch from each rank); empty = no link"),
}
LEVEL_FIELDS = {
    "definition": (True, "definition of each rank (skos:definition)"),
    "name": (False, "label of each rank (skos:prefLabel); empty = the rank id, capitalised"),
    "order": (False, "position of each rank, 1 = highest; empty = derived from the depth most "
                     "of its items sit at (wrong when branches skip a rank)"),
    "notation_pattern": (False, "regular expression the codes at each level match (xkos:notationPattern)"),
    "notation_note": (False, "note on each level's notation (rdfs:comment)"),
}
# Fields with a fallback need no answer, so they are not asked for.
DERIVED = {"creator_iri", "modified", "iri"}


class BuildError(Exception):
    """A finding that stops the build of one schema."""


# ----------------------------------------------------------------- dataset
def read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [{k: (v or "").strip() for k, v in r.items() if k is not None} for r in reader]
        return rows, list(reader.fieldnames or [])


def copy_dataset(system: str, dataset_dir: Path) -> list[str]:
    src = SYSTEMS_DIR / system
    if not src.is_dir():
        raise BuildError(f"no such classification system: {relpath(src)}")
    files = [p for p in sorted(src.glob("*.csv")) if not p.name.endswith("_closure.csv")]
    if not files:
        raise BuildError(f"{relpath(src)} has no CSVs; run build_classification_csvs.py {system} first")
    dataset_dir.mkdir(parents=True, exist_ok=True)
    for p in files:
        shutil.copy2(p, dataset_dir / p.name)
    return [p.name for p in files]


def load_dataset(dataset_dir: Path) -> dict:
    """The dataset's tables, found by file-name suffix."""
    if not dataset_dir.is_dir():
        raise BuildError(f"no dataset at {relpath(dataset_dir)}; copy a classification system "
                         f"into it with --from-system <system>")
    ds: dict = {"files": {}}
    for table, suffix in TABLES.items():
        # *_classification.csv must not pick up *_classification_scheme.csv etc.
        found = sorted(p for p in dataset_dir.glob(f"*{suffix}"))
        if len(found) > 1:
            raise BuildError(f"several *{suffix} files in {relpath(dataset_dir)}: {[p.name for p in found]}")
        ds["files"][table] = found[0].name if found else None
        ds[table], ds[f"{table}_cols"] = read_csv(found[0]) if found else ([], [])
    if not ds["files"]["items"]:
        raise BuildError(f"no *{TABLES['items']} (the items table) in {relpath(dataset_dir)}")
    missing = [c for c in ITEM_COLS if c not in ds["items_cols"]]
    if missing:
        raise BuildError(f"{ds['files']['items']} lacks column(s) {missing}")

    # key,value metadata with {key} references resolved
    meta = {r["key"]: r.get("value", "") for r in ds["metadata"] if r.get("key")}
    ref = re.compile(r"\{([A-Za-z_]\w*)\}")
    for _ in range(len(meta)):
        resolved = {k: ref.sub(lambda m: meta.get(m.group(1), m.group(0)), v) for k, v in meta.items()}
        if resolved == meta:
            break
        meta = resolved
    ds["meta"] = meta
    return ds


def derive_levels(ds: dict, result: FileResult) -> list[dict]:
    """The ranks the items carry, highest first, with the depth items of each
    rank usually sit at and the codes at that rank."""
    items = ds["items"]
    by_id = {r["id"]: r for r in items}
    roots = [r for r in items if not r["parent_id"]]
    if len(roots) != 1:
        raise BuildError(f"{ds['files']['items']}: expected one root row (empty parent_id), "
                         f"found {len(roots)}")
    root_rank = roots[0]["rank"]

    depth_cache: dict[str, int] = {}

    def depth(row_id: str) -> int:
        chain = []
        while row_id not in depth_cache:
            row = by_id.get(row_id)
            if row is None:
                raise BuildError(f"{ds['files']['items']}: parent_id {row_id!r} is not an id")
            if not row["parent_id"]:
                depth_cache[row_id] = 0
                break
            chain.append(row_id)
            if len(chain) > len(items):
                raise BuildError(f"{ds['files']['items']}: parent_id cycle at id {row_id}")
            row_id = row["parent_id"]
        for rid in reversed(chain):
            depth_cache[rid] = depth_cache[by_id[rid]["parent_id"]] + 1
        return depth_cache[chain[0]] if chain else depth_cache[row_id]

    depths: dict[str, Counter] = {}
    codes: dict[str, list[str]] = {}
    for r in items:
        if not r["parent_id"]:
            continue
        if not r["rank"] or r["rank"] == root_rank:
            raise BuildError(f"{ds['files']['items']}: id {r['id']} has a parent but rank {r['rank']!r}")
        depths.setdefault(r["rank"], Counter())[depth(r["id"])] += 1
        codes.setdefault(r["rank"], []).append(r["code"])
    if not depths:
        raise BuildError(f"{ds['files']['items']}: no items below the root")

    levels = []
    for rank, counter in depths.items():
        usual, n = counter.most_common(1)[0]
        total = sum(counter.values())
        if len(counter) > 1:
            others = ", ".join(f"{c} at depth {d}" for d, c in sorted(counter.items()) if d != usual)
            result.warnings.append(f"rank {rank}: {n} of {total} items sit at depth {usual}; {others}")
        levels.append({"rank": rank, "usual_depth": usual, "codes": codes[rank], "count": total})
    levels.sort(key=lambda l: (l["usual_depth"], l["rank"]))
    return levels


# ----------------------------------------------------------------- fields
class Fields:
    """schema-fields.json: the answers, plus the prompts that fill the gaps."""

    def __init__(self, path: Path, ds: dict, schema_id: str, prompt: bool):
        self.path, self.ds, self.schema_id, self.prompt = path, ds, schema_id, prompt
        self.data = {"schema": {}, "levels": {}}
        if path.is_file():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                raise BuildError(f"{relpath(path)} is not valid JSON: {e}")
            for section in ("schema", "levels"):
                self.data[section] = dict(loaded.get(section) or {})
        self.asked: list[str] = []
        self.missing: list[str] = []

    # what the dataset offers for a field ------------------------------------
    def suggestion(self, section: str, name: str) -> dict | None:
        meta, title = self.ds["meta"], self.ds["meta"].get("title")
        if section == "levels":
            return {"column": name} if name in self.ds["levels_cols"] else None
        if name == "title" and title:
            return {"value": f"{title}: classification schema"}
        if name == "description":
            return None                                  # filled from the levels, see resolve_all
        alias = {"classification_iri": "scheme_iri", "classification_title": "title",
                 "classification_rank_namespace": "rank_namespace"}.get(name, name)
        return {"column": alias} if meta.get(alias) else None

    def ask(self, section: str, name: str, required: bool, what: str, suggestion: dict | None) -> dict | None:
        hint = ""
        if suggestion:
            hint = (f" [={suggestion['column']}]" if "column" in suggestion
                    else f" [{suggestion['value']}]")
        where = ("a column of the ranks table" if section == "levels"
                 else "a key of the metadata table")
        print(f"\n{section}.{name}: {what}"
              f"\n  Type the text{' shared by all levels' if section == 'levels' else ''}, "
              f"or =name to map {where}"
              f"{'; Enter takes the suggestion' if suggestion else '' if required else '; Enter leaves it empty'}.")
        while True:
            try:
                answer = input(f"  {name}{hint}: ").strip()
            except EOFError:
                answer = ""
            if not answer:
                if suggestion or not required:
                    return suggestion
                print("  This field is required.")
                if not sys.stdin.isatty():
                    raise BuildError(f"no answer for required field {section}.{name}")
                continue
            return {"column": answer[1:].strip()} if answer.startswith("=") else {"value": answer}

    def spec(self, section: str, name: str, required: bool, what: str,
             suggestion: dict | None = None) -> dict | None:
        """The stored answer for a field, asking for it (and storing it) if absent."""
        answers = self.data[section]
        if name in answers:
            return answers[name]
        suggestion = suggestion or self.suggestion(section, name)
        if name in DERIVED:
            return None
        if not self.prompt:
            if required:
                tip = (f' (the dataset suggests {json.dumps(suggestion)})' if suggestion else "")
                self.missing.append(f"{section}.{name}: {what}{tip}")
            return None
        answers[name] = self.ask(section, name, required, what, suggestion)
        self.asked.append(f"{section}.{name}")
        return answers[name]

    def save(self) -> None:
        out = {
            "$comment": "Where each classification-schema field that the items table cannot "
                        "supply comes from. {\"value\": text} is a single string (in \"levels\": "
                        "shared by all levels); {\"column\": name} maps a column of the ranks "
                        "table (\"levels\") or a key of the key,value metadata table "
                        "(\"schema\"); null leaves an optional field empty. Written by "
                        "build_classification_schema.py's prompts; edit to change an answer.",
            "schema": self.data["schema"],
            "levels": self.data["levels"],
        }
        self.path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def join_names(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def resolve_all(fields: Fields, ds: dict, levels: list[dict]) -> dict[str, str]:
    """Resolve every field: level values onto `levels`, schema values returned."""
    # levels first: the suggested schema description names them
    ranks_by_id = {r.get("rank", ""): r for r in ds["levels"]}
    carried = {l["rank"] for l in levels}
    for name, (required, what) in LEVEL_FIELDS.items():
        spec = fields.spec("levels", name, required, what)
        if spec and "column" in spec:
            col = spec["column"]
            if col not in ds["levels_cols"]:
                raise BuildError(f"levels.{name} maps column {col!r}, which "
                                 f"{ds['files']['levels'] or 'the dataset (it has no *_ranks.csv)'} "
                                 f"does not have" + (f"; its columns are {ds['levels_cols']}"
                                                     if ds["levels_cols"] else ""))
            if "rank" not in ds["levels_cols"]:
                raise BuildError(f"{ds['files']['levels']} needs a `rank` column to join on")
        for l in levels:
            if spec and "column" in spec:
                l[name] = ranks_by_id.get(l["rank"], {}).get(spec["column"], "")
            else:
                l[name] = (spec or {}).get("value", "")
            if required and not l[name] and not fields.missing:
                raise BuildError(f"level {l['rank']} has no {name}"
                                 + (f" (column {spec['column']!r} of {ds['files']['levels']} is empty "
                                    f"or has no row for it)" if spec and "column" in spec else ""))
    extra = sorted(set(ranks_by_id) - carried - {""})
    if extra and any((s or {}).get("column") for s in fields.data["levels"].values()):
        fields.unused_ranks = extra
    for l in levels:
        l["name"] = l["name"] or l["rank"].replace("_", " ").replace("-", " ").capitalize()

    # order: a mapped column wins over the depth-derived order
    if any(l["order"] for l in levels):
        try:
            levels.sort(key=lambda l: int(l["order"]))
        except ValueError:
            raise BuildError(f"levels.order values must be integers: {[l['order'] for l in levels]}")
    for n, l in enumerate(levels, start=1):
        l["order"] = n

    title = ds["meta"].get("title")
    n = len(levels)
    described = (f"The structure of the {title}: its {n} classification level{'s' if n != 1 else ''} "
                 f"({join_names([l['name'].lower() for l in levels])}, highest first), the rank at "
                 f"each level, and the notation pattern of the codes at each level. The schema "
                 f"describes how the classification is built and holds none of its items; those "
                 f"are in the classification itself.") if title else None
    values: dict[str, str] = {}
    for name, (required, what) in SCHEMA_FIELDS.items():
        suggestion = {"value": described} if name == "description" and described else None
        spec = fields.spec("schema", name, required, what, suggestion)
        if spec and "column" in spec:
            if spec["column"] not in ds["meta"]:
                raise BuildError(f"schema.{name} maps key {spec['column']!r}, which "
                                 f"{ds['files']['metadata'] or 'the dataset (it has no *_classification_scheme.csv)'} "
                                 f"does not have")
            values[name] = ds["meta"][spec["column"]]
        else:
            values[name] = (spec or {}).get("value", "")
        if required and not values[name] and not fields.missing and name in fields.data["schema"]:
            raise BuildError(f"schema.{name} is required but empty")
    return values


# ----------------------------------------------------------------- graph
def example_code(level: dict) -> str | None:
    codes = [c for c in level["codes"] if c]
    if level["notation_pattern"]:
        try:
            rx = re.compile(level["notation_pattern"])
        except re.error:
            return None
        codes = [c for c in codes if rx.fullmatch(c)]
    return codes[0] if codes else None


def check_patterns(levels: list[dict], result: FileResult) -> None:
    for l in levels:
        if not l["notation_pattern"]:
            continue
        try:
            rx = re.compile(l["notation_pattern"])
        except re.error as e:
            result.warnings.append(f"level {l['rank']}: notation_pattern {l['notation_pattern']!r} "
                                   f"is not a valid regex: {e}")
            continue
        misses = [c for c in l["codes"] if not rx.fullmatch(c)]
        if misses:
            sample = ", ".join(sorted(set(misses))[:5])
            result.warnings.append(f"level {l['rank']}: {len(misses)} of {len(l['codes'])} codes do not "
                                   f"match notation_pattern {l['notation_pattern']!r}: {sample}"
                                   f"{' ...' if len(set(misses)) > 5 else ''}")


def build_graph(v: dict[str, str], levels: list[dict], ds: dict, schema_id: str) -> Graph:
    for k in ("created", "modified"):
        if v[k] and not ISO_DATE.fullmatch(v[k]):
            raise BuildError(f"schema.{k} {v[k]!r} is not an ISO 8601 date (YYYY-MM-DD)")
    slug = schema_slug(schema_id)
    iri = (v["iri"] or f"{SITE}/{slug}").rstrip("/")
    if iri.rsplit("/", 1)[-1] != slug:
        raise BuildError(f"schema.iri {iri} must end in /{slug} (the folder name plus {SLUG_SUFFIX})")

    schema  = URIRef(iri)
    RANK    = Namespace(iri + "/rank/")
    LEVEL   = Namespace(iri + "/level/")
    agent   = URIRef(v["publisher_iri"])
    creator = URIRef(v["creator_iri"] or v["publisher_iri"])
    status  = URIRef(v["status"])
    if not v["kos_type"].startswith(NKOS_TYPES):
        raise BuildError(f"schema.kos_type {v['kos_type']!r} is not an NKOS KOS Types IRI ({NKOS_TYPES}...)")
    subject = URIRef(v["classification_iri"])
    modified = v["modified"] or date.today().isoformat()

    g = Graph()
    for p, n in [("rank", RANK), ("level", LEVEL), ("xkos", XKOS), ("uneskos", UNESKOS),
                 ("skos", SKOS), ("dct", DCTERMS), ("dcat", DCAT), ("foaf", FOAF), ("reg", REG),
                 ("bartoc", Namespace("http://bartoc.org/")), ("xsd", XSD)]:
        g.bind(p, n)

    g.add((agent, RDF.type, FOAF.Agent))
    g.add((agent, FOAF.name, Literal(v["publisher_name"], lang="en")))
    if v["publisher_homepage"]:
        g.add((agent, FOAF.homepage, URIRef(v["publisher_homepage"])))
    g.add((creator, RDF.type, FOAF.Agent))

    g.add((schema, RDF.type, SKOS.ConceptScheme))
    g.add((schema, DCTERMS.identifier, schema))
    g.add((schema, DCTERMS.title, Literal(v["title"], lang="en")))
    g.add((schema, DCTERMS.description, Literal(v["description"], lang="en")))
    g.add((schema, DCTERMS.subject, subject))
    g.add((schema, DCTERMS.publisher, agent))
    g.add((schema, DCTERMS.creator, creator))
    g.add((schema, DCTERMS.language, URIRef(v["language_iri"])))
    g.add((schema, DCTERMS.created, Literal(v["created"], datatype=XSD.date)))
    g.add((schema, DCTERMS.modified, Literal(modified, datatype=XSD.date)))
    g.add((schema, DCAT.version, Literal(modified)))
    g.add((schema, REG.status, status))
    g.add((schema, BARTOC_KOS_TYPE, URIRef(v["kos_type"])))
    g.add((schema, XKOS.numberOfLevels, Literal(str(len(levels)), datatype=XSD.positiveInteger)))
    if v["classification_title"]:
        g.add((subject, RDFS.label, Literal(v["classification_title"], lang="en")))

    # the source the classification was taken from, when the dataset names one
    cite_key = ds["meta"].get("source_reference")
    src = next((s for s in ds["sources"] if s.get("cite_key") == cite_key), None) if cite_key else None
    if src and src.get("full_citation"):
        ref = URIRef(f"{iri}/reference/{cite_key}")
        g.add((schema, DCTERMS.source, ref))
        g.add((ref, RDF.type, DCTERMS.BibliographicResource))
        g.add((ref, RDFS.label, Literal(src.get("short_form") or cite_key, lang="en")))
        g.add((ref, DCTERMS.bibliographicCitation, Literal(src["full_citation"], lang="en")))
        ident = src.get("identifier", "")
        if ident.startswith("doi:"):
            g.add((ref, DCTERMS.identifier, URIRef("https://doi.org/" + ident[4:])))
        elif ident.startswith("ISBN:"):
            g.add((ref, DCTERMS.identifier, URIRef("urn:isbn:" + ident[5:])))
        elif ident.startswith("http"):
            g.add((ref, DCTERMS.identifier, URIRef(ident)))

    for n, l in enumerate(levels):
        if not ID_RE.fullmatch(l["rank"]):
            raise BuildError(f"rank {l['rank']!r} cannot be used in an IRI (letters, digits, . _ - only)")
        c, lvl = RANK[l["rank"]], LEVEL[l["rank"]]
        g.add((c, RDF.type, SKOS.Concept))
        g.add((c, SKOS.prefLabel, Literal(l["name"], lang="en")))
        g.add((c, SKOS.definition, Literal(l["definition"], lang="en")))
        g.add((c, SKOS.notation, Literal(str(l["order"]))))      # 1 = highest
        g.add((c, DCTERMS.identifier, Literal(l["rank"])))
        g.add((c, SKOS.inScheme, schema))
        g.add((c, REG.status, status))
        g.add((schema, UNESKOS.contains, c))
        if n == 0:
            g.add((c, SKOS.topConceptOf, schema))
            g.add((schema, SKOS.hasTopConcept, c))
        else:                                                    # a rank is part of the rank above
            above = RANK[levels[n - 1]["rank"]]
            g.add((c, XKOS.isPartOf, above))
            g.add((above, XKOS.hasPart, c))
            g.add((c, XKOS.previous, above))
            g.add((above, XKOS.next, c))
        if v["classification_rank_namespace"]:
            g.add((c, SKOS.exactMatch, URIRef(v["classification_rank_namespace"] + l["rank"])))

        g.add((lvl, RDF.type, XKOS.ClassificationLevel))
        g.add((lvl, SKOS.prefLabel, Literal(f"{l['name']} level", lang="en")))
        g.add((lvl, XKOS.depth, Literal(str(l["order"]), datatype=XSD.positiveInteger)))
        g.add((lvl, XKOS.organizedBy, c))
        g.add((lvl, SKOS.member, c))
        if l["notation_pattern"]:
            g.add((lvl, XKOS.notationPattern, Literal(l["notation_pattern"])))
        if l["notation_note"]:
            g.add((lvl, RDFS.comment, Literal(l["notation_note"], lang="en")))
        example = example_code(l)
        if example:
            g.add((lvl, SKOS.example, Literal(example)))

    # ordered, explicitly typed rdf:List for xkos:levels (sh:class rdf:List)
    head = BNode()
    Collection(g, head, [LEVEL[l["rank"]] for l in levels])
    node = head
    while node != RDF.nil:
        g.add((node, RDF.type, RDF.List))
        node = g.value(node, RDF.rest)
    g.add((RDF.nil, RDF.type, RDF.List))
    g.add((schema, XKOS.levels, head))
    return g


# ----------------------------------------------------------------- XKOS-AP-NO
def check_ap_no(g: Graph) -> list[str]:
    """The constraints of xkos-ap-no-shacl-v1.ttl on the four classes a schema
    uses. Returns the violations (an empty list means the graph conforms)."""
    out: list[str] = []

    def n3(node) -> str:
        return node.n3(g.namespace_manager)

    def count(s, p, lo: int | None, hi: int | None) -> list:
        vals = list(g.objects(s, p))
        if lo is not None and len(vals) < lo:
            out.append(f"{n3(s)}: {n3(p)} needs at least {lo} value(s), has {len(vals)}")
        if hi is not None and len(vals) > hi:
            out.append(f"{n3(s)}: {n3(p)} allows at most {hi} value(s), has {len(vals)}")
        return vals

    def each(s, p, vals, ok, what: str) -> None:
        for o in vals:
            if not ok(o):
                out.append(f"{n3(s)}: {n3(p)} value {n3(o)} is not {what}")

    is_a = lambda cls: (lambda o: (o, RDF.type, cls) in g)                       # noqa: E731
    literal = lambda o: isinstance(o, Literal)                                   # noqa: E731
    iri = lambda o: isinstance(o, URIRef)                                        # noqa: E731
    typed = lambda dt: (lambda o: isinstance(o, Literal) and o.datatype == dt)   # noqa: E731
    a_date = lambda o: isinstance(o, Literal) and o.datatype in (XSD.date, XSD.dateTime)  # noqa: E731
    agent = is_a(FOAF.Agent)

    for s in g.subjects(RDF.type, SKOS.ConceptScheme):
        each(s, XKOS.numberOfLevels, count(s, XKOS.numberOfLevels, 1, 1), typed(XSD.positiveInteger),
             "an xsd:positiveInteger")
        each(s, DCTERMS.identifier, count(s, DCTERMS.identifier, 1, 1), lambda o: iri(o) or literal(o),
             "an IRI or literal")
        each(s, DCTERMS.title, count(s, DCTERMS.title, 1, None), literal, "a literal")
        each(s, DCTERMS.publisher, count(s, DCTERMS.publisher, 1, 1), agent, "a foaf:Agent")
        each(s, DCTERMS.creator, count(s, DCTERMS.creator, None, None), agent, "a foaf:Agent")
        each(s, DCTERMS.description, count(s, DCTERMS.description, None, None), literal, "a literal")
        each(s, DCTERMS.language, count(s, DCTERMS.language, None, None),
             lambda o: iri(o) and EU_LANGUAGE.match(str(o)), "an EU language authority IRI")
        each(s, DCTERMS.modified, count(s, DCTERMS.modified, None, 1), a_date, "an xsd:date or xsd:dateTime")
        each(s, DCTERMS.issued, count(s, DCTERMS.issued, None, 1), a_date, "an xsd:date or xsd:dateTime")
        each(s, XKOS.levels, count(s, XKOS.levels, None, 1), is_a(RDF.List), "an rdf:List")
        each(s, UNESKOS.contains, count(s, UNESKOS.contains, None, None), is_a(SKOS.Concept), "a skos:Concept")

    for s in g.subjects(RDF.type, XKOS.ClassificationLevel):
        each(s, XKOS.depth, count(s, XKOS.depth, 1, 1), typed(XSD.positiveInteger), "an xsd:positiveInteger")
        each(s, SKOS.member, count(s, SKOS.member, 1, None), is_a(SKOS.Concept), "a skos:Concept")
        each(s, XKOS.organizedBy, count(s, XKOS.organizedBy, None, 1), iri, "an IRI")
        each(s, XKOS.notationPattern, count(s, XKOS.notationPattern, None, None), literal, "a literal")

    for s in g.subjects(RDF.type, SKOS.Concept):
        each(s, SKOS.prefLabel, count(s, SKOS.prefLabel, 1, None), literal, "a literal")
        each(s, SKOS.inScheme, count(s, SKOS.inScheme, 1, None), is_a(SKOS.ConceptScheme), "a skos:ConceptScheme")
        each(s, SKOS.topConceptOf, count(s, SKOS.topConceptOf, None, None), is_a(SKOS.ConceptScheme),
             "a skos:ConceptScheme")
        each(s, DCTERMS.identifier, count(s, DCTERMS.identifier, None, 1), lambda o: iri(o) or literal(o),
             "an IRI or literal")
        for p in (SKOS.definition, SKOS.altLabel, SKOS.note, SKOS.example):
            each(s, p, g.objects(s, p), literal, "a literal")
        for p in (XKOS.next, XKOS.previous):
            each(s, p, count(s, p, None, 1), is_a(SKOS.Concept), "a skos:Concept")
        for p in (XKOS.isPartOf, XKOS.hasPart, XKOS.specializes, XKOS.generalizes):
            each(s, p, g.objects(s, p), is_a(SKOS.Concept), "a skos:Concept")

    for s in g.subjects(RDF.type, RDF.List):
        each(s, RDF.first, count(s, RDF.first, None, 1), is_a(XKOS.ClassificationLevel),
             "an xkos:ClassificationLevel")
        each(s, RDF.rest, count(s, RDF.rest, None, 1), is_a(RDF.List), "an rdf:List")
    return out


# ----------------------------------------------------------------- driver
def build(schema_dir: Path, prompt: bool, from_system: str | None) -> FileResult:
    """Build one schema; findings go in the result, errors stop it."""
    schema_id = schema_dir.name
    result = FileResult(schema_id)
    fields = None
    try:
        if not ID_RE.fullmatch(schema_id):
            raise BuildError(f"schema id {schema_id!r} may use only letters, digits, '.', '_' and '-'")
        if from_system:
            copied = copy_dataset(from_system, schema_dir / "dataset")
            print(f"  copied {len(copied)} file(s) from {relpath(SYSTEMS_DIR / from_system)}")
            result.notes.append(f"dataset copied from sources/classification-systems/{from_system}: "
                                f"{', '.join(copied)}")
        ds = load_dataset(schema_dir / "dataset")
        levels = derive_levels(ds, result)
        fields = Fields(schema_dir / FIELDS_FILE, ds, schema_id, prompt)
        fields.unused_ranks = []
        try:
            values = resolve_all(fields, ds, levels)
        finally:
            if fields.asked:
                fields.save()
                print(f"\n  saved {len(fields.asked)} answer(s) to {relpath(fields.path)}")
        if fields.missing:
            raise BuildError("fields the dataset cannot supply are not in "
                             f"{relpath(fields.path)}; run on a terminal (or with --prompt) to be "
                             f"asked for them, or add them by hand: " + " | ".join(fields.missing))
        check_patterns(levels, result)
        if fields.unused_ranks:
            result.warnings.append(f"{ds['files']['levels']} has rows for ranks no item carries: "
                                   f"{fields.unused_ranks}")
        g = build_graph(values, levels, ds, schema_id)
        violations = check_ap_no(g)
        if violations:
            raise BuildError("the output does not conform to XKOS-AP-NO: " + " | ".join(violations))
    except BuildError as e:
        print(f"ERROR [{schema_id}]: {e}", file=sys.stderr)
        result.errors.append(str(e))
        return result

    out = SCHEMAS_DIR / f"{schema_slug(schema_id)}.ttl"
    result.name = f"{schema_id} -> {relpath(out)}"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(g.serialize(format="turtle"), encoding="utf-8")
    print(f"  written: {relpath(out)}")
    result.notes.append(f"{len(levels)} levels derived from {len(ds['items'])} items: "
                        + ", ".join(f"{l['rank']} ({l['count']})" for l in levels))
    result.notes.append(f"{len(g)} triples; conforms to XKOS-AP-NO (ConceptScheme, "
                        f"ClassificationLevel, Concept and List constraints)")
    if fields.asked:
        result.notes.append(f"answers recorded in {FIELDS_FILE}: {', '.join(fields.asked)}")
    for w in result.warnings:
        print(f"  WARNING: {w}")
    return result


def list_schemas() -> list[Path]:
    return sorted(p for p in SOURCES_DIR.iterdir() if p.is_dir()) if SOURCES_DIR.is_dir() else []


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("schema", nargs="?", help="schema id: a folder under sources/classification-schemas/")
    ap.add_argument("--from-system", metavar="SYSTEM",
                    help="copy the CSVs of sources/classification-systems/SYSTEM into the "
                         "schema's dataset/ folder first (creates the schema folder)")
    ap.add_argument("--all", action="store_true", help="build every schema")
    ap.add_argument("--list", action="store_true", help="list the schemas and exit")
    ap.add_argument("--prompt", action="store_true", help="ask for missing fields even without a terminal")
    ap.add_argument("--no-prompt", action="store_true", help="never ask; missing required fields are errors")
    ap.add_argument("--no-report", action="store_true",
                    help="do not write a summary report to docs/validation_results/")
    args = ap.parse_args()

    if args.list:
        for d in list_schemas():
            out = SCHEMAS_DIR / f"{schema_slug(d.name)}.ttl"
            print(f"{d.name:<24} -> {relpath(out)}{'' if out.is_file() else '  (not built)'}")
        return
    if args.all:
        if args.from_system:
            ap.error("--from-system needs a single schema id")
        dirs = list_schemas()
    elif args.schema:
        dirs = [SOURCES_DIR / args.schema]
        if not dirs[0].is_dir() and not args.from_system:
            ap.error(f"no such folder: {relpath(dirs[0])}; existing schemas: "
                     f"{[d.name for d in list_schemas()]}. To start one from a classification "
                     f"system, add --from-system <system>")
    else:
        ap.error(f"give a schema id or --all; schemas: {[d.name for d in list_schemas()]}")

    prompt = not args.no_prompt and (args.prompt or sys.stdin.isatty())
    results = []
    for d in dirs:
        print(relpath(d))
        results.append(build(d, prompt, args.from_system))
    if not args.no_report:
        report = write_report("build_classification_schema",
                              "Classification schema build checks (build_classification_schema.py)",
                              results, scope=", ".join(d.name for d in dirs))
        print(f"Report: {relpath(report)}")
    sys.exit(1 if any(r.errors for r in results) else 0)


if __name__ == "__main__":
    main()
