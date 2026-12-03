# AUT_Translation

| | |
|---|---|
| **Namespace / short** | `AUT_TRANS` |
| **Error source** | `SOURCES.TRANSLATIONS` = 60 |
| **Merged version** | 1.1.2.0 |
| **Migration type** | Temp-variant merge |

## Purpose

Language/text-translation library used to translate status and error texts (including HMI-facing strings) across
languages.

## Error approach

Carries the new error system (source id 60).

## Merge notes

Merged from the temp branch (+1 SP). Note: `FC_TranslateError` → `FC_TranslateIOError` is a **byte-identical rename**
(not a functional change / not a loss).

> Internal-structure detail to be expanded when the library is next opened.
