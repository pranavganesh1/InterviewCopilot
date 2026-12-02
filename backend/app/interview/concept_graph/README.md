# interview.concept_graph

## Owns

The concept graph: node and edge contracts, name keys, neighbour lookup, flat fallback graphs.

## Public API

`ConceptNode`, `ConceptEdge`, `ConceptGraph`, `concept_key`, `neighbours`, `flat_graph_from_brief`, `resolve_or_add`.

## Inputs

A brief's `question_areas` and `question_bank`, or a proposed concept name.

## Outputs

A graph. Flat graphs have no edges. Dynamic nodes always have `bar_depth` 0.

## Storage

None in the pure core. Rows and vectors live in `_repo` after Task 2.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| "Two Pointers" became a second node | `concept_key` |
| A session has no graph | `flat_graph_from_brief` |
