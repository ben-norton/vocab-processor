# Classification schema build checks (build_classification_schema.py)

**Process:** `build_classification_schema`  
**Run:** 2026-12-11 12:54:07  
**Scope:** dana, meteorite, nickel-strunz  
**Result:** PASS — 3/3 passed, 0 error(s), 6 warning(s), 6 note(s)

## Summary

| File | Result | Errors | Warnings | Notes |
|---|---|---|---|---|
| dana -> data/classification-schemas/dana-classification-schema.ttl | PASS | 0 | 0 | 2 |
| meteorite -> data/classification-schemas/meteorite-classification-schema.ttl | PASS | 0 | 2 | 2 |
| nickel-strunz -> data/classification-schemas/nickel-strunz-classification-schema.ttl | PASS | 0 | 4 | 2 |

## Findings

### dana -> data/classification-schemas/dana-classification-schema.ttl

| Severity | Finding |
|---|---|
| NOTE | 4 levels derived from 7304 items: class (79), subclass (366), group (2256), mineral (4602) |
| NOTE | 118 triples; conforms to XKOS-AP-NO (ConceptScheme, ClassificationLevel, Concept and List constraints) |

### meteorite -> data/classification-schemas/meteorite-classification-schema.ttl

| Severity | Finding |
|---|---|
| WARN | rank clan: 7 of 13 items sit at depth 2; 6 at depth 3 |
| WARN | rank group: 25 of 45 items sit at depth 3; 7 at depth 2, 13 at depth 4 |
| NOTE | 5 levels derived from 70 items: division (3), class (3), clan (13), group (45), subgroup (5) |
| NOTE | 137 triples; conforms to XKOS-AP-NO (ConceptScheme, ClassificationLevel, Concept and List constraints) |

### nickel-strunz -> data/classification-schemas/nickel-strunz-classification-schema.ttl

| Severity | Finding |
|---|---|
| WARN | rank group: 2765 of 2778 items sit at depth 4; 7 at depth 2, 6 at depth 3 |
| WARN | rank species: 6098 of 6201 items sit at depth 5; 1 at depth 1, 2 at depth 2, 61 at depth 3, 39 at depth 4 |
| WARN | level group: 2 of 2778 codes do not match notation_pattern '^\\d{2}\\.[A-Z]{2}\\.\\d{2}[a-z]?$': 08.DC.207, 09.BE.407 |
| WARN | level species: 37 of 6201 codes do not match notation_pattern '^\\d{2}\\.[A-Z]{2}\\.\\d{2}[a-z]?$': 0, 01.B, 01.BB, 02.GB, 03.AA ... |
| NOTE | 5 levels derived from 9421 items: class (10), division (71), subdivision (360), group (2778), species (6201) |
| NOTE | 142 triples; conforms to XKOS-AP-NO (ConceptScheme, ClassificationLevel, Concept and List constraints) |
