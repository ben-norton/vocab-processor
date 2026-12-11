# Classification schema build checks (build_classification_schema.py)

**Process:** `build_classification_schema`  
**Run:** 2026-12-11 12:30:36  
**Scope:** meteorite  
**Result:** PASS — 1/1 passed, 0 error(s), 2 warning(s), 3 note(s)

## Summary

| File | Result | Errors | Warnings | Notes |
|---|---|---|---|---|
| meteorite -> data/classification-schemas/meteorite.ttl | PASS | 0 | 2 | 3 |

## Findings

### meteorite -> data/classification-schemas/meteorite.ttl

| Severity | Finding |
|---|---|
| WARN | rank clan: 7 of 13 items sit at depth 2; 6 at depth 3 |
| WARN | rank group: 25 of 45 items sit at depth 3; 7 at depth 2, 13 at depth 4 |
| NOTE | 5 levels derived from 70 items: division (3), clan (13), class (3), group (45), subgroup (5) |
| NOTE | 137 triples; conforms to XKOS-AP-NO (ConceptScheme, ClassificationLevel, Concept and List constraints) |
| NOTE | answers recorded in schema-fields.json: levels.definition, levels.notation_pattern, levels.notation_note, schema.title, schema.description, schema.classification_iri, schema.classification_title, schema.publisher_iri, schema.publisher_name, schema.publisher_homepage, schema.language_iri, schema.status, schema.created, schema.classification_rank_namespace |
