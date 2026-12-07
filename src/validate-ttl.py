"""Validate SKOS Turtle vocabulary files in data/vocabs/.

Checks performed for each .ttl file (details in
docs/specifications/vocabulary-validation.md):

  1. Turtle syntax    — rdflib can parse the file without error
  2. ConceptScheme    — at least one skos:ConceptScheme is declared; with several
                        (e.g. an XKOS classification plus its item-types scheme),
                        the per-scheme checks run over that scheme's members
  3. Scheme props     — required dcterms/skos metadata is present
  4. Concept props    — every skos:Concept has prefLabel, definition, inScheme,
                        reg:status and skos:notation
  5. skos:inScheme    — every Concept is linked to a ConceptScheme in the file
  6. Top concept      — hasTopConcept / topConceptOf are bidirectionally consistent
  7. IRI prefix       — concept IRIs share a common base with the scheme IRI
  8. Duplicate labels — no two concepts share the same prefLabel in the same
                        language; no altLabel equals another concept's prefLabel
  9. Dates            — created / modified / version are ISO 8601 (YYYY-MM-DD),
                        created <= modified, scheme modified >= every concept
                        modified, dcat:version equals dcterms:modified
 10. Registry status  — reg:status values are reg-statuses IRIs; concept
                        maturity does not contradict the scheme's status
 11. Supersession     — superseded concepts carry dcterms:isReplacedBy pointing
                        at a current concept in the scheme
 12. Hierarchy        — broader/narrower/related targets exist; no concept is
                        both a top concept and has a broader; no current
                        concept is an orphan; no broader cycles
 13. Text             — definitions are complete sentences; literals carry a
                        language tag and no stray whitespace; no two scheme
                        note properties hold the same text; no concept count
                        in the description; no http://kos.geospecimens.org
 14. Scheme metadata  — no skos:prefLabel / skos:definition on the scheme;
                        bartoc:kos-type (KOS type) present; agents are IRIs that
                        are described in the file; derivation mode and
                        prov:wasDerivedFrom agree; citation names the title
 15. Duplicate blocks — no subject is declared twice in the Turtle text

Profiles: the default ``vocab`` profile applies every check at full severity.
Files under a ``glossaries`` folder use the ``glossary`` profile, where the
checks the glossary builder cannot satisfy (literal agents, scheme prefLabel,
sentence-form definitions, version/modified agreement, KOS type) are reported
as warnings.  Override with ``--profile``.

Run from the project root:
    python src/validate-ttl.py [--profile vocab|glossary] [--no-report] [path ...]

If no paths are given, all *.ttl files in data/vocabs/ are validated, except
the agent registry agents.ttl, the *-mappings.ttl files and the
*_sssom_mappings.ttl files.  A summary report is written to
docs/validation_results/validate-ttl-YYYY-MM-DD-HHMMSS.md unless --no-report.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, RDF, SKOS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validation_report import FileResult, relpath, write_report  # noqa: E402

# ---------------------------------------------------------------------------
# Namespace shorthands
# ---------------------------------------------------------------------------

DCAT = Namespace("http://www.w3.org/ns/dcat#")
SCHEMA = Namespace("https://schema.org/")
REG = Namespace("http://purl.org/linked-data/registry#")
XKOS = Namespace("http://rdf-vocabulary.ddialliance.org/xkos#")
PROV = Namespace("http://www.w3.org/ns/prov#")
VANN = Namespace("http://purl.org/vocab/vann/")
BARTOC = Namespace("http://bartoc.org/")
KOS_TYPE = BARTOC["kos-type"]          # the only KOS-type predicate (2026-12-07)

REG_STATUS_BASE = "https://linked.data.gov.au/def/reg-statuses/"
REG_STATUSES = {
    "accepted", "addition", "deprecated", "experimental", "invalid",
    "notAccepted", "reserved", "retired", "stable", "submitted",
    "superseded", "valid",
}
# Concepts with these statuses are not current: they may lack a position in
# the hierarchy and must not be used as replacement targets.
NON_CURRENT = {"deprecated", "superseded", "invalid", "retired", "notAccepted"}
# Maturity ladder for scheme-vs-concept comparison (check 10).
MATURE = {"accepted", "stable", "valid"}
IMMATURE = {"submitted", "experimental", "reserved", "addition"}

DERIVATION_NONE = {
    "https://linked.data.gov.au/def/vocdermods/none",
    "https://linked.data.gov.au/def/vocdermods/original",
}
NKOS_TYPE_BASE = "http://w3id.org/nkos/nkostype#"
BARTOC_TYPE_BASE = "http://bartoc.org/kos-type/"
LEGACY_HOST = "http://kos.geospecimens.org"

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# ---------------------------------------------------------------------------
# Required properties on the ConceptScheme
# ---------------------------------------------------------------------------

REQUIRED_SCHEME_PROPS: list[tuple[str, URIRef]] = [
    ("dcterms:title",       DCTERMS.title),
    ("dcterms:description", DCTERMS.description),
    ("dcterms:created",     DCTERMS.created),
    ("dcterms:modified",    DCTERMS.modified),
    ("dcterms:publisher",   DCTERMS.publisher),
    ("dcterms:creator",     DCTERMS.creator),
    ("reg:status",          REG.status),
]

# Required properties on every skos:Concept
REQUIRED_CONCEPT_PROPS: list[tuple[str, URIRef]] = [
    ("skos:prefLabel",  SKOS.prefLabel),
    ("skos:definition", SKOS.definition),
    ("skos:inScheme",   SKOS.inScheme),
    ("reg:status",      REG.status),
    ("skos:notation",   SKOS.notation),
]

# Scheme note-like properties that must not repeat one another's text.
SCHEME_TEXT_PROPS: list[tuple[str, URIRef]] = [
    ("dcterms:description", DCTERMS.description),
    ("dcterms:provenance",  DCTERMS.provenance),
    ("skos:historyNote",    SKOS.historyNote),
    ("skos:scopeNote",      SKOS.scopeNote),
    ("vann:usageNote",      VANN.usageNote),
    ("skos:note",           SKOS.note),
    ("skos:changeNote",     SKOS.changeNote),
]

AGENT_PROPS: list[tuple[str, URIRef]] = [
    ("dcterms:publisher",   DCTERMS.publisher),
    ("dcterms:creator",     DCTERMS.creator),
    ("dcterms:contributor", DCTERMS.contributor),
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

ANSI_RED    = "\033[31m"
ANSI_YELLOW = "\033[33m"
ANSI_GREEN  = "\033[32m"
ANSI_RESET  = "\033[0m"
ANSI_BOLD   = "\033[1m"

_use_color = sys.stdout.isatty()


def _c(text: str, code: str) -> str:
    return f"{code}{text}{ANSI_RESET}" if _use_color else text


def red(t: str) -> str:    return _c(t, ANSI_RED)
def yellow(t: str) -> str: return _c(t, ANSI_YELLOW)
def green(t: str) -> str:  return _c(t, ANSI_GREEN)
def bold(t: str) -> str:   return _c(t, ANSI_BOLD)


def short(iri: URIRef | str) -> str:
    """Last path segment of an IRI, for messages."""
    return str(iri).rstrip("/").rsplit("/", 1)[-1]


def status_name(g: Graph, subject: URIRef) -> set[str]:
    return {short(o) for o in g.objects(subject, REG.status)}


def qname(prop: URIRef) -> str:
    s = str(prop)
    for pfx, ns in (("dcterms", DCTERMS), ("skos", SKOS), ("dcat", DCAT),
                    ("vann", VANN), ("prov", PROV), ("schema", SCHEMA),
                    ("reg", REG), ("bartoc", BARTOC)):
        if s.startswith(str(ns)):
            return f"{pfx}:{s[len(str(ns)):]}"
    return s


class Report:
    """Accumulates errors and warnings for a single file."""

    def __init__(self, path: Path, profile: str) -> None:
        self.path = path
        self.profile = profile
        self.errors:   list[str] = []
        self.warnings: list[str] = []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def strict(self, msg: str) -> None:
        """Error in the vocab profile, warning in the glossary profile."""
        (self.error if self.profile == "vocab" else self.warn)(msg)

    @property
    def ok(self) -> bool:
        return not self.errors

    def print(self) -> None:
        status = green("PASS") if self.ok else red("FAIL")
        header = f"{bold(self.path.name)}  [{status}]  ({self.profile} profile)"
        print(header)
        for e in self.errors:
            print(f"  {red('ERROR')}  {e}")
        for w in self.warnings:
            print(f"  {yellow('WARN')}   {w}")
        if self.ok and not self.warnings:
            print(f"  {green('All checks passed.')}")
        print()


# ---------------------------------------------------------------------------
# Individual checks
# ---------------------------------------------------------------------------

def check_syntax(path: Path, report: Report) -> Graph | None:
    """Parse the file; return the graph or None on failure."""
    g = Graph()
    try:
        g.parse(str(path), format="turtle")
        return g
    except Exception as exc:  # noqa: BLE001
        report.error(f"Turtle parse error: {exc}")
        return None


def check_concept_schemes(g: Graph, report: Report) -> list[URIRef]:
    """Return the file's skos:ConceptSchemes, primary scheme first.

    A file may declare more than one scheme — e.g. an XKOS classification plus
    the auxiliary "item types" scheme its levels reference via xkos:organizedBy.
    As in vocab-publisher's build-vocabs.js, the primary scheme is the one with
    the most member concepts (tie-break: the one carrying xkos:numberOfLevels).
    """
    schemes = [URIRef(s) for s in g.subjects(RDF.type, SKOS.ConceptScheme)]
    if not schemes:
        report.error("No skos:ConceptScheme found.")
        return []

    def score(s: URIRef) -> tuple[int, bool]:
        members = sum(1 for c in g.subjects(SKOS.inScheme, s)
                      if (c, RDF.type, SKOS.Concept) in g)
        return members, (s, XKOS.numberOfLevels, None) in g

    return sorted(schemes, key=score, reverse=True)


def check_scheme_properties(
    g: Graph, scheme: URIRef, report: Report, label_scheme: bool = False
) -> None:
    """Required metadata must be present on the ConceptScheme."""
    which = f" <{scheme}>" if label_scheme else ""
    for label, prop in REQUIRED_SCHEME_PROPS:
        if not any(True for _ in g.objects(scheme, prop)):
            report.error(f"ConceptScheme{which} missing {label}")


def check_concepts(
    g: Graph, scheme: URIRef, report: Report
) -> list[URIRef]:
    """Return all skos:Concept subjects; check required properties."""
    concepts = list(g.subjects(RDF.type, SKOS.Concept))
    if not concepts:
        report.warn("No skos:Concept instances found.")
        return []

    for concept in concepts:
        short_ = f"<{concept}>"
        for label, prop in REQUIRED_CONCEPT_PROPS:
            if not any(True for _ in g.objects(concept, prop)):
                report.error(f"Concept {short_} missing {label}")

    return concepts


def check_in_scheme(
    g: Graph, schemes: list[URIRef], concepts: list[URIRef], report: Report
) -> None:
    """Every Concept's skos:inScheme must point to a scheme declared in the file."""
    for concept in concepts:
        in_schemes = set(g.objects(concept, SKOS.inScheme))
        if not in_schemes & set(schemes):
            others = ", ".join(f"<{s}>" for s in in_schemes) or "(none)"
            report.error(
                f"<{concept}> skos:inScheme does not reference the scheme IRI. "
                f"Found: {others}"
            )


def check_top_concepts(
    g: Graph, scheme: URIRef, concepts: list[URIRef], report: Report
) -> None:
    """hasTopConcept / topConceptOf must be bidirectionally consistent."""
    has_top = set(g.objects(scheme, SKOS.hasTopConcept))
    top_of  = set(g.subjects(SKOS.topConceptOf, scheme))

    for c in has_top - top_of:
        report.error(
            f"<{c}> listed in skos:hasTopConcept but missing "
            "skos:topConceptOf back-link."
        )
    for c in top_of - has_top:
        report.error(
            f"<{c}> has skos:topConceptOf but is not listed in "
            "skos:hasTopConcept on the scheme."
        )

    concept_set = set(concepts)
    for c in has_top:
        if c not in concept_set:
            report.error(
                f"<{c}> is in skos:hasTopConcept but is not typed "
                "as skos:Concept."
            )


def check_iri_consistency(
    g: Graph, scheme: URIRef, concepts: list[URIRef], report: Report
) -> None:
    """Concept IRIs should share a common base prefix with the scheme IRI."""
    scheme_str = str(scheme).rstrip("/")
    mismatched = [
        c for c in concepts
        if not str(c).startswith(scheme_str)
    ]
    # Normalise http/https and retry before flagging
    def normalise(s: str) -> str:
        return s.replace("https://", "http://")

    mismatched_strict = [
        c for c in mismatched
        if not normalise(str(c)).startswith(normalise(scheme_str))
    ]
    if mismatched and not mismatched_strict:
        report.warn(
            f"{len(mismatched)} concept IRI(s) differ from the scheme only "
            "in http vs https scheme. Consider normalising to https://."
        )
    for c in mismatched_strict:
        report.warn(
            f"<{c}> IRI does not begin with scheme base <{scheme_str}/>"
        )


def check_duplicate_labels(
    g: Graph, concepts: list[URIRef], report: Report
) -> None:
    """No two concepts share a prefLabel; no altLabel equals a prefLabel."""
    seen: dict[tuple[str, str], list[URIRef]] = defaultdict(list)
    for concept in concepts:
        for label in g.objects(concept, SKOS.prefLabel):
            key = (str(label).strip().lower(), getattr(label, "language", "") or "")
            seen[key].append(concept)

    for (label_text, lang), owners in seen.items():
        if len(owners) > 1:
            lang_tag = f"@{lang}" if lang else ""
            owner_list = ", ".join(f"<{c}>" for c in owners)
            report.error(
                f'Duplicate skos:prefLabel "{label_text}"{lang_tag} on: {owner_list}'
            )

    # Alternative labels: an altLabel that equals any concept's prefLabel in
    # the same language makes the two concepts indistinguishable by label
    # (the Name Types "Cataloged Name" / "Object Name" collision).
    alt_seen: dict[tuple[str, str], list[URIRef]] = defaultdict(list)
    for concept in concepts:
        for alt in g.objects(concept, SKOS.altLabel):
            key = (str(alt).strip().lower(), getattr(alt, "language", "") or "")
            alt_seen[key].append(concept)
            if key in seen:
                owners = ", ".join(f"<{c}>" for c in seen[key])
                report.error(
                    f'<{concept}> skos:altLabel "{alt}" equals the skos:prefLabel '
                    f"of: {owners}"
                )
    for (label_text, lang), owners in alt_seen.items():
        if len(owners) > 1:
            lang_tag = f"@{lang}" if lang else ""
            owner_list = ", ".join(f"<{c}>" for c in owners)
            report.warn(
                f'skos:altLabel "{label_text}"{lang_tag} is shared by: {owner_list}'
            )


def check_dates(
    g: Graph, scheme: URIRef, concepts: list[URIRef], report: Report
) -> None:
    """Dates are ISO 8601 text (YYYY-MM-DD) and chronologically consistent."""
    def iso_values(subject: URIRef, prop: URIRef, label: str) -> list[str]:
        vals: list[str] = []
        for o in g.objects(subject, prop):
            text = str(o).strip()
            if not ISO_DATE.match(text):
                report.error(
                    f"<{subject}> {label} {text!r} is not an ISO 8601 date "
                    "(YYYY-MM-DD)."
                )
            else:
                vals.append(text)
        return vals

    created  = iso_values(scheme, DCTERMS.created,  "dcterms:created")
    modified = iso_values(scheme, DCTERMS.modified, "dcterms:modified")
    version  = iso_values(scheme, DCAT.version,     "dcat:version")

    if created and modified and max(created) > min(modified):
        report.error(
            f"<{scheme}> dcterms:created {created[0]} is later than "
            f"dcterms:modified {modified[0]}."
        )
    if version and modified and version[0] != modified[0]:
        report.strict(
            f"<{scheme}> dcat:version {version[0]} differs from dcterms:modified "
            f"{modified[0]} (date-based versioning: both record the last change)."
        )

    latest_concept = ""
    latest_subject: URIRef | None = None
    for c in concepts:
        iso_values(c, DCTERMS.created, "dcterms:created")
        for m in iso_values(c, DCTERMS.modified, "dcterms:modified"):
            if m > latest_concept:
                latest_concept, latest_subject = m, c
    if modified and latest_concept and latest_concept > modified[0]:
        report.strict(
            f"<{latest_subject}> was modified {latest_concept}, after the scheme's "
            f"dcterms:modified {modified[0]}; update the scheme date and version."
        )


def check_statuses(
    g: Graph, scheme: URIRef, concepts: list[URIRef], report: Report
) -> None:
    """reg:status values are known reg-statuses; maturity is consistent."""
    def valid_status(subject: URIRef) -> set[str]:
        names: set[str] = set()
        for o in g.objects(subject, REG.status):
            s = str(o)
            if not s.startswith(REG_STATUS_BASE) or short(s) not in REG_STATUSES:
                report.error(
                    f"<{subject}> reg:status <{s}> is not a reg-statuses IRI "
                    f"({REG_STATUS_BASE}{{{'|'.join(sorted(REG_STATUSES))}}})."
                )
            else:
                names.add(short(s))
        return names

    scheme_status = valid_status(scheme)
    immature_concepts: list[URIRef] = []
    mature_concepts: list[URIRef] = []
    for c in concepts:
        st = valid_status(c)
        if st & IMMATURE:
            immature_concepts.append(c)
        if st & MATURE:
            mature_concepts.append(c)

    if scheme_status & MATURE and immature_concepts:
        names = ", ".join(short(c) for c in immature_concepts[:10])
        more = f" and {len(immature_concepts) - 10} more" if len(immature_concepts) > 10 else ""
        report.error(
            f"Scheme status is {'/'.join(sorted(scheme_status))} but "
            f"{len(immature_concepts)} concept(s) are still submitted/experimental: "
            f"{names}{more}."
        )
    if scheme_status & IMMATURE and mature_concepts:
        names = ", ".join(short(c) for c in mature_concepts[:10])
        more = f" and {len(mature_concepts) - 10} more" if len(mature_concepts) > 10 else ""
        report.error(
            f"Scheme status is {'/'.join(sorted(scheme_status))} but "
            f"{len(mature_concepts)} concept(s) are already accepted/stable: "
            f"{names}{more}."
        )


def check_supersession(
    g: Graph, concepts: list[URIRef], report: Report
) -> None:
    """Superseded concepts point at a current replacement in the file."""
    concept_set = set(concepts)
    for c in concepts:
        st = status_name(g, c)
        replacements = list(g.objects(c, DCTERMS.isReplacedBy))
        if "superseded" in st and not replacements:
            report.error(
                f"<{c}> is superseded but has no dcterms:isReplacedBy."
            )
        if replacements and "superseded" not in st:
            report.warn(
                f"<{c}> has dcterms:isReplacedBy but its status is "
                f"{'/'.join(sorted(st)) or 'missing'}, not superseded."
            )
        for r in replacements:
            if r == c:
                report.error(f"<{c}> dcterms:isReplacedBy points at itself.")
            elif r not in concept_set:
                report.error(
                    f"<{c}> dcterms:isReplacedBy <{r}> is not a skos:Concept "
                    "in this file."
                )
            elif status_name(g, r) & NON_CURRENT:
                report.warn(
                    f"<{c}> is replaced by <{r}>, which is itself "
                    f"{'/'.join(sorted(status_name(g, r)))}; point at the final "
                    "current concept."
                )


def check_hierarchy(
    g: Graph, scheme: URIRef, concepts: list[URIRef], report: Report
) -> None:
    """Semantic relations resolve; every current concept has a place."""
    concept_set = set(concepts)
    for c in concepts:
        for label, prop in (("skos:broader", SKOS.broader),
                            ("skos:narrower", SKOS.narrower),
                            ("skos:related", SKOS.related)):
            for target in g.objects(c, prop):
                if target not in concept_set:
                    report.error(
                        f"<{c}> {label} <{target}> is not a skos:Concept in this file."
                    )
                elif target == c:
                    report.error(f"<{c}> {label} points at itself.")

        broader = set(g.objects(c, SKOS.broader))
        is_top  = (c, SKOS.topConceptOf, scheme) in g
        st      = status_name(g, c)
        if broader and is_top:
            report.error(
                f"<{c}> is a top concept of the scheme and also has skos:broader "
                f"{', '.join(f'<{b}>' for b in broader)}."
            )
        if not broader and not is_top and not (st & NON_CURRENT):
            report.error(
                f"<{c}> has neither skos:broader nor skos:topConceptOf (orphan)."
            )

    # Broader cycles
    for start in concepts:
        seen = {start}
        frontier = set(g.objects(start, SKOS.broader))
        while frontier:
            if start in frontier:
                report.error(f"<{start}> is in a skos:broader cycle.")
                break
            seen |= frontier
            frontier = {b for f in frontier for b in g.objects(f, SKOS.broader)} - seen


def _is_sentence(text: str) -> bool:
    t = text.strip()
    if not t:
        return False
    first = t.lstrip("\"'“‘(“[")[:1]
    if not (first.isupper() or first.isdigit()):
        return False
    return bool(re.search(r"[.!?…][\"'”’)\]]*$", t))


def check_text(
    g: Graph, scheme: URIRef, concepts: list[URIRef], report: Report
) -> None:
    """Literal quality: sentences, language tags, whitespace, duplication."""
    # Definitions are complete sentences (upper-case start, terminal punctuation).
    for c in concepts:
        for d in g.objects(c, SKOS.definition):
            if not _is_sentence(str(d)):
                tail = str(d).strip()[-40:]
                report.strict(
                    f"<{c}> skos:definition is not a complete sentence "
                    f"(must start with a capital and end with . ! or ?): ...{tail!r}"
                )

    # Language tags and whitespace on every literal of the scheme and concepts.
    lang_props = {SKOS.prefLabel, SKOS.altLabel, SKOS.definition,
                  DCTERMS.title, DCTERMS.description}
    for subject in [scheme, *concepts]:
        for p, o in g.predicate_objects(subject):
            if not isinstance(o, Literal):
                continue
            text = str(o)
            if text != text.strip():
                report.error(
                    f"<{subject}> {qname(p)} has leading or trailing whitespace: {text!r}"
                )
            if p in lang_props and o.datatype is None and not o.language:
                report.error(f"<{subject}> {qname(p)} {text[:40]!r} has no language tag.")

    # The same text under two different scheme properties (e.g. the provenance
    # statement copied into skos:historyNote).
    by_text: dict[str, list[str]] = defaultdict(list)
    for label, prop in SCHEME_TEXT_PROPS:
        for o in g.objects(scheme, prop):
            by_text[" ".join(str(o).split()).lower()].append(label)
    for text, labels in by_text.items():
        if len(labels) > 1:
            report.error(
                f"<{scheme}> {' and '.join(labels)} hold the same text: "
                f"{text[:60]!r}..."
            )

    # Concept counts go stale.
    for o in g.objects(scheme, DCTERMS.description):
        if re.search(r"\b\d+\s+concepts?\b", str(o), re.I):
            report.error(
                f"<{scheme}> dcterms:description states a concept count; remove it "
                "(it goes stale)."
            )

    # Legacy http:// project IRIs anywhere in the graph.
    hits: set[str] = set()
    for s, p, o in g:
        for term in (s, p, o):
            if isinstance(term, URIRef) and str(term).startswith(LEGACY_HOST):
                hits.add(str(term))
            elif isinstance(term, Literal) and LEGACY_HOST in str(term):
                hits.add(f"literal on <{s}> {qname(p)}")
    for h in sorted(hits):
        report.error(f"Legacy http:// project IRI (use https://): {h}")


def check_scheme_metadata(
    g: Graph, scheme: URIRef, report: Report
) -> None:
    """Scheme-level conventions: labels, KOS type, agents, derivation, citation."""
    for label, prop in (("skos:prefLabel", SKOS.prefLabel),
                        ("skos:definition", SKOS.definition)):
        if any(True for _ in g.objects(scheme, prop)):
            report.strict(
                f"<{scheme}> has {label}; schemes use dcterms:title / "
                "dcterms:description instead."
            )

    if any(True for _ in g.objects(scheme, DCTERMS.type)):
        report.error(
            f"<{scheme}> uses dcterms:type; the KOS type is recorded only as "
            "bartoc:kos-type (dcterms:type was retired on 2026-12-07)."
        )
    kos_types = list(g.objects(scheme, KOS_TYPE))
    if not kos_types:
        report.strict(f"<{scheme}> missing bartoc:kos-type (KOS type).")
    for t in kos_types:
        if not str(t).startswith((NKOS_TYPE_BASE, BARTOC_TYPE_BASE)):
            report.warn(
                f"<{scheme}> bartoc:kos-type <{t}> is outside the KOS-type value domains "
                f"({NKOS_TYPE_BASE}... or {BARTOC_TYPE_BASE}...)."
            )

    for label, prop in AGENT_PROPS:
        for o in g.objects(scheme, prop):
            if isinstance(o, Literal):
                report.strict(
                    f"<{scheme}> {label} is the literal {str(o)!r}; agents must be "
                    "IRIs from the Agents.xlsx map sheet (literals are dropped by "
                    "the publisher)."
                )
            elif not any(True for _ in g.predicate_objects(o)):
                report.error(
                    f"<{scheme}> {label} <{o}> is not described in this file "
                    "(no agent block)."
                )

    modes = [str(o) for o in g.objects(scheme, REG.derivationMode)]
    derived = list(g.objects(scheme, PROV.wasDerivedFrom))
    if modes and not any(m in DERIVATION_NONE for m in modes) and not derived:
        report.error(
            f"<{scheme}> reg:derivationMode is {', '.join(short(m) for m in modes)} "
            "but prov:wasDerivedFrom is empty; list the source resources."
        )
    if modes and all(m in DERIVATION_NONE for m in modes) and derived:
        report.warn(
            f"<{scheme}> reg:derivationMode is {short(modes[0])} yet "
            f"prov:wasDerivedFrom lists {len(derived)} source(s)."
        )
    for d in derived:
        if isinstance(d, URIRef) and str(d).rstrip().endswith(("_", "#", ":")):
            report.error(
                f"<{scheme}> prov:wasDerivedFrom <{d}> is a namespace stub, "
                "not a resource."
            )
        if isinstance(d, Literal) and len(str(d).strip()) < 8:
            report.error(f"<{scheme}> prov:wasDerivedFrom {str(d)!r} is too short to name a source.")

    titles = [str(o).strip().lower() for o in g.objects(scheme, DCTERMS.title)]
    for cit in g.objects(scheme, SCHEMA.citation):
        text = str(cit).lower()
        if titles and not any(t in text for t in titles):
            report.warn(
                f"<{scheme}> schema:citation does not contain the dcterms:title "
                f"{titles[0]!r}: {str(cit)[:80]!r}"
            )


def check_duplicate_subjects(path: Path, report: Report) -> None:
    """A subject declared in two separate Turtle blocks (a duplicated row)."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return
    subjects = re.findall(r"^(<[^>\s]+>|[A-Za-z][\w.-]*:[\w.-]+)\s*$", text, re.M)
    counts: dict[str, int] = defaultdict(int)
    for s in subjects:
        counts[s] += 1
    for s, n in counts.items():
        if n > 1:
            report.error(
                f"Subject {s} is declared {n} times in the Turtle text "
                "(duplicate row in the source)."
            )


# ---------------------------------------------------------------------------
# Top-level runner
# ---------------------------------------------------------------------------

def detect_profile(path: Path) -> str:
    return "glossary" if "glossaries" in {p.lower() for p in path.resolve().parts} else "vocab"


def validate_file(path: Path, profile: str | None = None) -> Report:
    report = Report(path, profile or detect_profile(path))

    g = check_syntax(path, report)
    if g is None:
        return report  # cannot proceed without a valid graph

    schemes = check_concept_schemes(g, report)
    if not schemes:
        return report

    concepts = check_concepts(g, schemes[0], report)
    check_in_scheme(g, schemes, concepts, report)
    for scheme in schemes:
        # With several schemes, each is checked against its own members;
        # concepts outside every scheme fall to the primary one.
        members = [
            c for c in concepts
            if (c, SKOS.inScheme, scheme) in g
            or (scheme == schemes[0]
                and not set(g.objects(c, SKOS.inScheme)) & set(schemes))
        ]
        check_scheme_properties(g, scheme, report, label_scheme=len(schemes) > 1)
        check_top_concepts(g, scheme, members, report)
        check_iri_consistency(g, scheme, members, report)
        check_duplicate_labels(g, members, report)
        check_dates(g, scheme, members, report)
        check_statuses(g, scheme, members, report)
        check_supersession(g, members, report)
        check_hierarchy(g, scheme, members, report)
        check_text(g, scheme, members, report)
        if scheme == schemes[0]:
            check_scheme_metadata(g, scheme, report)
    check_duplicate_subjects(path, report)

    return report


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[1]
    default_dir = root / "data" / "vocabs"

    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="*", metavar="path", help="TTL files to check")
    ap.add_argument("--profile", choices=("vocab", "glossary"),
                    help="force a profile (default: glossary for files under a "
                         "'glossaries' folder, vocab otherwise)")
    ap.add_argument("--no-report", action="store_true",
                    help="do not write a summary report to docs/validation_results/")
    args = ap.parse_args(argv)

    if args.paths:
        paths = [Path(p) for p in args.paths]
        scope = ", ".join(args.paths)
    else:
        # Neither declares a ConceptScheme: agents.ttl is the central agent
        # registry, *-mappings.ttl files carry only SKOS match triples, and
        # *_sssom_mappings.ttl files carry an SSSOM MappingSet.
        paths = sorted(
            p for p in default_dir.glob("*.ttl")
            if p.name != "agents.ttl"
            and not p.name.endswith(("-mappings.ttl", "_sssom_mappings.ttl"))
        )
        scope = "data/vocabs/*.ttl (excluding agents.ttl, *-mappings.ttl, *_sssom_mappings.ttl)"

    if not paths:
        print(f"No .ttl files found in {default_dir}")
        return 1

    reports = [validate_file(p, args.profile) for p in paths]

    print()
    for r in reports:
        r.print()

    total   = len(reports)
    passing = sum(1 for r in reports if r.ok)
    failing = total - passing

    if not args.no_report:
        results = [
            FileResult(relpath(r.path.resolve()), errors=list(r.errors),
                       warnings=list(r.warnings),
                       notes=[f"profile: {r.profile}"])
            for r in reports
        ]
        out = write_report("validate-ttl", "SKOS conformance checks (validate-ttl.py)",
                           results, scope=scope)
        print(f"Report: {relpath(out)}")

    summary = f"Results: {passing}/{total} passed"
    if failing:
        print(red(summary + f", {failing} failed"))
        return 1
    print(green(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
