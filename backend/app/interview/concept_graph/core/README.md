# interview.concept_graph.core

## Owns

Pure graph helpers. No database and no model calls.

## Public API

`concept_key`, `neighbours`, `flat_graph_from_brief`, `resolve_or_add`.

## Inputs

Concept names, graphs, brief dicts.

## Outputs

Keys, neighbour pairs, flat graphs, and graphs with a dynamic node appended.

## Storage

None.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Neighbour relation is wrong | `_graph.neighbours` |
| Seeds missing on a flat node | `_flat.py` and `areas_soft_match` |
