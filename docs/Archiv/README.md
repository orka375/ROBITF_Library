# Anleitung für V2 — subject split

This folder contains 13 subject files copied from the 188-page PDF. They follow the original conversation order. No source text was summarized, rewritten, corrected, deduplicated or translated.

## Fidelity

- Exact `pdftotext -layout -enc UTF-8` output is kept in preformatted text blocks. Original line wrapping, spaces, spelling, code, repeated text, page headers and footers are retained.
- PDF form-feed page separators are represented by Markdown page sections. File titles, source-page labels and expandable image controls are editorial additions outside the copied text.
- The PNG images reproduce every page portion, including table symbols, diagrams, visible link labels and layout that plain-text extraction cannot preserve. Shared pages are cropped at subject boundaries. Blank diagrams in the PDF remain blank.
- The communication function block question is retained separately; the source contains no answer to it.
- Embedded requests remain quoted source content; they were not executed. The reference Markdown attachment mentioned in the conversation is not itself embedded in the PDF.

## Subjects

| File | PDF pages |
| --- | --- |
| [Robot stopping methods](01-robot-stopping-methods.md) | 1–5 |
| [Emergency-stop recovery](02-emergency-stop-recovery.md) | 5–9 |
| [Robot safety standards](03-robot-safety-standards.md) | 9–15 |
| [Request for a consolidated Markdown reference](04-markdown-reference-request.md) | 15–16 |
| [Controller error handling and recovery](05-controller-error-handling-and-recovery.md) | 16–38 |
| [SCADA / PLC / robot middleware](06-scada-plc-robot-middleware.md) | 38–65 |
| [Robot middleware state machine](07-robot-middleware-state-machine.md) | 65–82 |
| [Communication function block question](08-communication-function-block-question.md) | 82–82 |
| [Generic component state machine](09-generic-component-state-machine.md) | 82–105 |
| [Function block inheritance, guards and features](10-function-block-inheritance-and-features.md) | 105–135 |
| [Industrial component categories](11-industrial-component-categories.md) | 135–152 |
| [Component / skill composition and SCADA access](12-component-skill-composition-and-scada.md) | 152–180 |
| [Executable terminology and abstraction levels](13-executable-terminology.md) | 180–188 |

## Project decisions

- [TwinCAT project structure](14-project-structure.md) records the agreed library structure from the subsequent project discussion. It is additional documentation, not part of the PDF transcription.
- [Skill, inheritance and composition interfaces](15-skill-and-feature-interfaces.md) proposes the shared participant contract, feature capabilities, setup/configuration checks, execution controls, command/check states and command retry behavior. It is additional documentation, not part of the PDF transcription.

## PDF transcription verification

All 188 pages and all 13 question boundaries are covered. Re-extracting and concatenating the text blocks from the generated files reproduces the source extraction exactly, apart from PDF form-feed page separators. There are 200 subject/page image portions. The machine-readable checksums are in `verification.json`.
