# ROBITF V2 — Manual outline

- Date: 2026-12-17
- Status: proposed structure and source integration plan only; no manual chapters have been written.
- Audience: application programmers, library developers, HMI integrators and commissioning personnel.
- Scope: LIBRARY, APPLICATION and HMI; V1 appears only where needed to explain migration.
- Reference baseline: LIBRARY main at `a14e955cc5cdfa5af352d46bee8759a36a19d800`; APPLICATION main at `99c61a8b169fc9fb07211d579d0ace7845c9da25`; HMI main at `c2191c3d37c900d527a8943afdd2cfdadcbf710a` at inspection.

## Proposed table of contents

- **Part I — Introduction and architecture**
  - **01. Introduction**
    - Purpose, scope, terminology, intended users and prerequisites.
    - Role as middleware between application/SCADA and physical controllers; boundaries of standard PLC control versus independent safety functions.
  - **02. Project and library architecture**
    - Repository layout: LIBRARY, APPLICATION, HMI.
    - COMMON, CORE, FEATURES, DEVICES, ADAPTER, EXECUTION and CELL responsibilities and dependencies.
    - Interfaces, ownership, inheritance versus composition, and cyclic execution responsibilities.
  - **03. Development and naming conventions**
    - Function block category and inheritance depth; interfaces, DUTs, GVLs and methods.
    - Uppercase composed feature instances; POU folder organization and method grouping.
- **Part II — Core framework**
  - **04. Component lifecycle and state machine**
    - Component identity, setup, configuration, startup, operating states and shutdown.
    - Requests, results, guards, lifecycle hooks, inheritance and composed feature participation.
    - Cycle context, single cycle owner and feedback validity.
  - **05. Settings and configuration**
    - Application-owned settings; inherited and composed settings; binding at most-derived level.
    - Pointer lifetime, live updates, accepted parameter snapshots, limits and persistence.
    - Illustrated configuration of UR_ALPHA.
- **Part III — Equipment and features**
  - **06. Devices and capabilities**
    - Device hierarchy, motion devices, robots, axes, cameras, tools and grippers.
    - Public capability interfaces, device lifecycle and device-specific behavior.
    - Document supported implementations separately from planned capabilities.
  - **07. Communication and vendor adapters**
    - Communication lifecycle, connection, synchronization, feedback freshness and command correlation.
    - Vendor-independent commands, native command translation, native feedback and error classification.
    - UR worked example; individual adapter capability and limitation tables.
  - **08. Motion and reusable features**
    - MOTION, SAFETY, PM, JOG, COMM and optional equipment-specific features.
    - Motion ownership, commands, results, units, reference frames and coordinate conversions.
    - Point teaching and persistence, TCP/tool configuration, pallet handling and feature extension.
- **Part IV — Execution and cell orchestration**
  - **09. Execution architecture**
    - Device operations, skills, procedures and processes; interfaces and ownership.
    - Request/execution/command identifiers, snapshots, outcomes, resource acquisition and release.
    - Start, execute, pause, resume, stop, reset and recovery semantics.
  - **10. Operations and skills**
    - Standard operation and skill structure; command/check steps and runtime bindings.
    - Parameter definition, device requirements, results and failure/interruption behavior.
    - Commented standalone skill example and supported standard skill reference.
  - **11. Procedures and processes**
    - Sequential and parallel procedure patterns only.
    - Child execution, resource conflicts, result propagation and basic process control.
    - Commented standalone procedure example and example process.
  - **12. Cell management**
    - Global mode, speed override, process selection and single active process.
    - Device/process registration, aggregate status, readiness and global operational requests.
    - Application responsibilities, remaining integration and HMI mailbox.
- **Part V — Diagnostics, stopping and recovery**
  - **13. Diagnostics and Messenger**
    - EventLogger and retained diagnostics; exact Trace, Info, Warning, Error, WriteTagged syntax.
    - Stable diagnostic IDs, severity, categories, native errors, registry and lifecycle escalation.
    - Resolution versus acknowledgement; revision/session-aware HMI acknowledgement.
  - **14. Error handling, stopping and recovery**
    - Distinguish controller/native error, protective stop, emergency stop, internal program failure and lost communication.
    - Operational stop request, verified standstill, invalid feedback and unknown command outcomes.
    - Fault classification, reset, recover, restart, continuation authorization and request correlation.
    - Device, skill, procedure, process and cell escalation.
    - Safety boundary: no software-control claim of safety-rated stopping or permission.
- **Part VI — HMI**
  - **15. TwinCAT HMI architecture and setup**
    - Project folder structure, settings, server/symbol access and reusable UserControls.
    - Status/command structures, naming, parameter bindings, style and responsive layout.
    - Read-only status versus authorized command mailboxes; stale/unknown data and feedback.
  - **16. HMI operation**
    - Device overview, robot state, communication, jogging, point teaching and diagnostics.
    - Recovery controls, cell control and process/skill views where implemented.
    - Native PLC VIS, if retained, documented separately from TwinCAT HMI.
- **Part VII — Application integration and maintenance**
  - **17. Creating an application**
    - TwinCAT library build/import, dependencies, event type catalog and application tasks.
    - Declaration, settings, dependency binding, setup, configuration and cyclic invocation.
    - End-to-end UR_ALPHA example; add features, execution, cell and HMI in stages.
  - **18. Commissioning, troubleshooting and migration**
    - Installation prerequisites, deployment, library regeneration and version compatibility.
    - Commissioning checklist, feedback and interlock validation and diagnostic troubleshooting.
    - V1 → V2 naming, configuration, point and execution parameter migration.
    - Known limitations, pending integration and validation status.
- **Appendices**
  - A — Glossary and abbreviations.
  - B — Library and function block hierarchy.
  - C — Interface and method reference, typed parameters and return semantics.
  - D — DUTs, enums, status/command and settings structures.
  - E — Complete commented example files (UR setup, skill, procedure, process, CELL and HMI integration).
  - F — Source references, implementation status and revision history.

## Architecture overview for the future manual

- Conceptual ownership and request/feedback flow; not a PLC dependency or safety schematic.

```mermaid
flowchart TD
    H[HMI / SCADA] <-->|Status and requests| A[APPLICATION]
    A --> C[CELL coordinator]
    A --> D[Devices]
    A --> E[Execution instances]
    C <-->|Registration and control| D
    C <-->|Selected process and status| E
    E -->|Capability interfaces| D
    D --> F[Composed features]
    D --> V[Vendor adapters]
    V <-->|Native communication| P[Physical controllers]
    K[COMMON and CORE contracts / lifecycle] -.-> C
    K -.-> E
    K -.-> D
```

## Source integration plan

- **Current V2 library documents — primary chapter inputs**
  - [Naming convention](2026-12-17-naming-convention.md) → 03, Appendix B.
  - [Settings architecture](2026-12-17-settings-architecture.md) → 05, 17, Appendix D/E.
  - [Diagnostics and Messenger](2026-12-17-diagnostics-and-messenger.md) → 13, 14, 15 and Appendix C; preserve exact API signatures and examples.
  - [Cell management](2026-12-17-cell-management.md) → 12, 14, 16, 17; mark local-source status and pending integration.
- **Archived library design sources — background, reconcile against current implementations**
  - [01 Robot stopping methods](Archiv/01-robot-stopping-methods.md), [02 Emergency-stop recovery](Archiv/02-emergency-stop-recovery.md), [03 Robot safety standards](Archiv/03-robot-safety-standards.md), [05 Controller error handling and recovery](Archiv/05-controller-error-handling-and-recovery.md) → 14 and 18; verify current behavior and applicable safety references before publishing.
  - [06 SCADA / PLC / robot middleware](Archiv/06-scada-plc-robot-middleware.md) → 01, 02, 07.
  - [07 Robot middleware state machine](Archiv/07-robot-middleware-state-machine.md), [09 Generic component state machine](Archiv/09-generic-component-state-machine.md) → 04 and 14.
  - [08 Communication FB question](Archiv/08-communication-function-block-question.md) → gap in 07; question only, not implementation documentation.
  - [10 Function block inheritance, guards and features](Archiv/10-function-block-inheritance-and-features.md), [11 Industrial component categories](Archiv/11-industrial-component-categories.md) → 02, 04, 06, 08.
  - [12 Component/skill composition and SCADA access](Archiv/12-component-skill-composition-and-scada.md), [13 Executable terminology](Archiv/13-executable-terminology.md), [15 Skill and feature interfaces](Archiv/15-skill-and-feature-interfaces.md) → 04, 09–11.
  - [14 TwinCAT project structure](Archiv/14-project-structure.md) → 02 and 17; update library names/dependencies against the current tree.
  - [16 Standardized skills](Archiv/16-standardized-skills.md), [17 Execution migration](Archiv/17-execution-migration.md) → 08–11, 18; reconcile legacy names, interfaces and behavior with current EXECUTION.
  - [04 Reference request](Archiv/04-markdown-reference-request.md), [Archive index](Archiv/README.md) → provenance only; not manual chapters.
  - [VIS design standard](Archiv/VIS-Design-Standard.md), [State overview](Archiv/vis/Batch01-StateOverview.md), [Device/feature adapters](Archiv/vis/DeviceFeatureAdapters.md), [VIS manager](Archiv/vis/VisManager.md) → optional native VIS material, not interchangeable with ROBHMI V2.
- **HMI repository documents — reconcile with the latest V2 local UserControls**
  - [HMI parameter naming](https://github.com/orka375/ROBITF_HMI/blob/main/ROBHMI/Docs/HMI-Parameter-Naming.md) → 15.
  - [Styling and sizing](https://github.com/orka375/ROBITF_HMI/blob/main/ROBHMI/Docs/Styling-and-sizing.md) → 15.
  - [TCP reference frames](https://github.com/orka375/ROBITF_HMI/blob/main/ROBHMI/Docs/TCP-reference-frames.md) → 08 and 16.
  - [Unit error recovery](https://github.com/orka375/ROBITF_HMI/blob/main/ROBHMI/Docs/Unit-error-recovery.md) → 14, 16, but verify against V2.
- **Additional source material required before final chapter writing**
  - Current local EXECUTION implementation and its standalone skill/procedure documentation; repository head inspected does not show the full new execution delivery.
  - Latest local HMI V2 setup and usage guide and updated HMI project; not present at inspected HMI repository baseline.
  - Current CELL source and project registration; the available CELL guide explicitly describes local source with remaining integration.
  - APPLICATION UR setup source (including settings, communication binding and cycle ownership); no separate application manual was found in the inspected documentation search.
  - Current COMMON/CORE/FEATURES/DEVICES/ADAPTER code for exact interface signatures, lifecycle, commands, stop/recovery and vendor support.
  - Current build/commissioning evidence; distinguish documented source from compiled or hardware-validated behavior.

## Chapter writing and integration rules

- Keep one authoritative explanation per concept; cross-reference it instead of repeating independent versions.
- Each technical chapter: purpose → architecture/diagram → state/ownership/data contract → exact usage/API → commented Structured Text example → limitations and integration status.
- Reuse diagrams and source examples only after updating renamed objects and verifying applicability.
- Prefer current V2 source over current V2 Markdown where behavior differs; flag contradictions for resolution; use archive only as design rationale.
- Separate documented, implemented, integrated, compiled and commissioned statuses; do not infer later statuses from earlier ones.
- Use English, bullet-point style, exact symbol names and units, Mermaid for hierarchy/state/data-flow diagrams, and relative links wherever possible.
- Do not change or delete source documentation during integration.
- Proposed chapter-writing sequence: 01–05 → 06–08 → 09–12 → 13–14 → 15–16 → 17–18 → appendices.
