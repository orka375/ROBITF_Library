# TwinCAT project structure

This document records the library structure agreed during the project discussion. It supplements the PDF transcriptions and is not content copied from the PDF.

## Platform and library structure

The project will be developed in TwinCAT. Reusable functionality will be organized into the following libraries:

| Library | Responsibility |
| --- | --- |
| `Robitf_Common` | Shared types and interfaces. |
| `Robitf_Core` | Common lifecycle and execution infrastructure. |
| `Robitf_Features` | Reusable behavior assembled into components. |
| `Robitf_Devices` | Vendor-independent equipment implementations. |
| `Robitf_Execution` | Operations, skills, procedures and their orchestration. |
| `Robitf_Adapter_<Vendor>` | Vendor-specific implementations. |

`Robitf_Adapter_<Vendor>` represents a library naming pattern, with a separate library for each required vendor.

## Library responsibilities

### Robitf_Common

- Combines the previously proposed Types and Contracts libraries.
- Defines shared enums and structures for states, identifiers, requests, results, errors, data quality and transition evaluations.
- Defines public interfaces such as `I_Component`, `I_Executable`, `I_ComponentFeature`, `I_Resource` and capability interfaces.
- Organizes types and interfaces into folders within one library.
- Keeps implementation-specific types inside the library that owns their implementation.

### Robitf_Core

- Implements the common component lifecycle and main state machine.
- Provides common request processing, transition evaluation, events and execution tracking.
- Uses the types and interfaces defined in `Robitf_Common`.
- Interacts with features through interfaces rather than references to concrete feature implementations.

### Robitf_Features

- Implements reusable behavior such as connection monitoring, synchronization, timeouts, resource handling, configuration, recipes, calibration and recovery support.
- Allows the same feature implementation to be assembled into different component types.
- Maintains feature-specific states and contributes transition blockers, events and actions.
- Does not directly change a device's main lifecycle state.

### Robitf_Devices

- Represents equipment through vendor-independent implementations such as robots, manipulators, grippers, cameras and feeders.
- Combines the inherited component lifecycle with device-specific operations, feedback and composed features.
- Uses inheritance for shared component behavior and composition for optional features.

For example, a manipulator can contain communication, tool, TCP and payload features. A camera can reuse the communication feature and add recipe and calibration features. The device owns its main lifecycle through `Robitf_Core`; each feature contributes its specialized behavior.

### Robitf_Execution

- Provides common executable behavior and orchestration.
- Organizes executable functionality as operations, skills, procedures and processes.
- Provides the execution manager and executable registry.
- Coordinates devices through their public interfaces.

### Robitf_Adapter_<Vendor>

- Implements vendor-specific communication, native command translation and feedback normalization.
- Connects vendor-independent device behavior to the actual equipment interface.
- Uses the contracts, device bases and protocol libraries required by that vendor implementation.

## Application PLC project

- Creates the component, feature and executable instances.
- Binds dependencies through their interfaces.
- Defines stations, cells and machine-specific behavior.
- Owns I/O mapping, task configuration and cyclic scheduling.
- Assigns one cyclic execution owner to each instance.

## Dependency principles

- Keep library dependencies one-way and prevent circular references.
- Keep shared types and public contracts in `Robitf_Common`.
- Keep common lifecycle behavior in `Robitf_Core`.
- Let devices assemble reusable features.
- Keep vendor-specific details in the vendor adapter libraries.
- Assemble the required implementations in the application project.

## Scope decisions

- No separate `Robitf_Types` or `Robitf_Contracts` libraries; both are combined in `Robitf_Common`.
- No `Robitf_Scada` library is planned.
- No `Robitf_Simulation` library is planned.
