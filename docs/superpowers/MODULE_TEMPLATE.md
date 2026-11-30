# <module>

## Owns

What this package is the only owner of. One or two sentences.

## Public API

Names exported from `__init__.py` (`__all__`). Other code imports only these.

## Inputs

Typed contracts and settings this module reads. No raw dicts across the boundary.

## Outputs

What callers get back, and which side effects (logs, rows, events) are part of the contract.

## Storage

Tables, collections, or external systems this module owns. Other modules do not query them directly.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| <symptom> | `<file or dependency>` |
