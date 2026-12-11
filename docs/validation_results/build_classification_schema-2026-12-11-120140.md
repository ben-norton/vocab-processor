# Classification schema build checks (build_classification_schema.py)

**Process:** `build_classification_schema`  
**Run:** 2026-12-11 12:01:40  
**Scope:** nickel-strunz  
**Result:** PASS — 1/1 passed, 0 error(s), 4 warning(s), 3 note(s)

## Summary

| File | Result | Errors | Warnings | Notes |
|---|---|---|---|---|
| nickel-strunz -> data/classification-schemas/nickel-strunz.ttl | PASS | 0 | 4 | 3 |

## Findings

### nickel-strunz -> data/classification-schemas/nickel-strunz.ttl

| Severity | Finding |
|---|---|
| WARN | rank group: 2765 of 2778 items sit at depth 4; 7 at depth 2, 6 at depth 3 |
| WARN | rank species: 6098 of 6201 items sit at depth 5; 1 at depth 1, 2 at depth 2, 61 at depth 3, 39 at depth 4 |
| WARN | level group: 2 of 2778 codes do not match notation_pattern '^\\d{2}\\.[A-Z]{2}\\.\\d{2}[a-z]?$': 08.DC.207, 09.BE.407 |
| WARN | level species: 37 of 6201 codes do not match notation_pattern '^\\d{2}\\.[A-Z]{2}\\.\\d{2}[a-z]?$': 0, 01.B, 01.BB, 02.GB, 03.AA ... |
| NOTE | 5 levels derived from 9421 items: class (10), division (71), subdivision (360), group (2778), species (6201) |
| NOTE | 142 triples; conforms to XKOS-AP-NO (ConceptScheme, ClassificationLevel, Concept and List constraints) |
| NOTE | answers recorded in schema-fields.json: levels.definition, levels.notation_pattern, levels.notation_note, schema.title, schema.description, schema.classification_iri, schema.classification_title, schema.publisher_iri, schema.publisher_name, schema.publisher_homepage, schema.language_iri, schema.status, schema.created, schema.classification_rank_namespace |
