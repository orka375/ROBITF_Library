- **ROBITF V2 — Settings architecture (2026-12-17)**
- **Purpose and ownership**
  - The Application owns one persistent-in-memory settings instance per device; its lifetime must cover all consumers. Separate persistence across PLC restart must be configured if required.
  - The Library owns typed pointers to the Application settings. `BindSettings()` distributes addresses, not additional settings records.
  - Settings inheritance mirrors function-block inheritance; settings composition mirrors ownership of features.
  - Internal identity, dependency bindings, physical feedback, permissions and lifecycle requests are not configuration fields.
  - Each composed feature has independent inherited base settings. Changing the robot's `bAutoConfigure` does not change `MOTION.bAutoConfigure`, `COMM.bAutoConfigure`, etc.
- **Inheritance and composition**
  - `ST_Settings_Base`: automatic configuration, recovery attempts and delay, diagnostic source/group, HMI control enable and caller ID.
  - `ST_Settings_Device EXTENDS ST_Settings_Base`: `bEnabled`.
  - `ST_Settings_MotionDevice EXTENDS ST_Settings_Device`: home/safe names, jog enable; composed `MOTION`, `PM`, `JOG` and `SAFETY` structures.
  - `ST_Settings_Robot EXTENDS ST_Settings_MotionDevice`: installation pose and `bUseInstallationPose`.
  - `ST_Settings_UR EXTENDS ST_Settings_Robot`: composed `COMM : ST_Settings_Comm_UR`.
  - `ST_Settings_Comm_UR EXTENDS ST_Settings_UnitComm`, which extends `ST_Settings_Comm`, which extends `ST_Settings_Base`; adds the IP and UR transport limits.
  - `SAFETY` currently exposes base settings only; safety input evidence and hardware authorizations stay outside settings.
  - Structure diagram:
    ```mermaid
    flowchart TD
      U[ST_Settings_UR] -->|EXTENDS| R[ST_Settings_Robot]
      R -->|EXTENDS| MD[ST_Settings_MotionDevice]
      MD -->|EXTENDS| D[ST_Settings_Device]
      D -->|EXTENDS| B[ST_Settings_Base]
      U -->|contains COMM| C[ST_Settings_Comm_UR]
      C -->|EXTENDS| UC[ST_Settings_UnitComm]
      UC -->|EXTENDS| GC[ST_Settings_Comm]
      GC -->|EXTENDS| B
      MD -->|contains MOTION| M[ST_Settings_Motion]
      MD -->|contains PM| P[ST_Settings_PointManager]
      MD -->|contains JOG| J[ST_Settings_Jog]
      MD -->|contains SAFETY| S[ST_Settings_Base]
      M -->|EXTENDS| B
      P -->|EXTENDS| B
      J -->|EXTENDS| B
    ```
- **Internal pointer binding**
  - The Application binds only `UR_ALPHA.SET_UR := ADR(SET_ALPHA)`.
  - The highest-level `BindSettings()` assigns its immediate parent's pointer using `ADR(SET_UR^)` and binds the composed UR communication settings to both `UR_COMM.SET_UR` and `UR_TRANSPORT.SET_UR`.
  - `SUPER^.BindSettings()` invokes the next parent implementation; each inheritance level handles only its local settings and composed features.
  - `FB_D3_Robot` assigns `SET_MD := ADR(SET_R^)`; `FB_D2_MotionDevice` assigns `SET_D := ADR(SET_MD^)`; `FB_D1_Device` assigns `SET_B := ADR(SET_D^)`.
  - The motion device binds `MOTION.SET := ADR(SET_MD^.MOTION)`, `PM.SET := ADR(SET_MD^.PM)`, `JOG.SET := ADR(SET_MD^.JOG)` and `SAFETY.SET_B := ADR(SET_MD^.SAFETY)`.
  - The communication adapter binds its `SET_UC`, `SET_C` and `SET_B` views through the same parent chain. Feature `BindSettings()` implementations similarly bind each feature's own inherited `SET_B`.
  - Pointer diagram (arrows indicate address bindings, not copies):
    ```mermaid
    flowchart LR
      A[Application: SET_ALPHA] -->|ADR| U[FB_A4_Robot_UR.SET_UR]
      U -->|ADR of inherited view| R[SET_R]
      R --> MD[SET_MD]
      MD --> D[SET_D]
      D --> B[SET_B]
      MD -->|ADR of MOTION| M[MOTION.SET]
      MD -->|ADR of PM| P[PM.SET]
      MD -->|ADR of JOG| J[JOG.SET]
      MD -->|ADR of SAFETY| S[SAFETY.SET_B]
      U -->|ADR of COMM| C[UR_COMM.SET_UR]
      U -->|same COMM address| T[UR_TRANSPORT.SET_UR]
    ```
- **Application example — UR_ALPHA**
  - Declare the settings and robot in MAIN, not in a temporary method variable:
    ```iecst
    VAR
        UR_ALPHA : FB_A4_Robot_UR;
        SET_ALPHA : ST_Settings_UR;
        stCycle : ST_CycleContext;
        bInitAttempted : BOOL;
        bInitAccepted : BOOL;
    END_VAR
    ```
  - Define settings once and initialize. The velocities below are nominal command defaults; they do not raise the separately commissioned UR transport limits:
    ```iecst
    IF NOT bInitAttempted THEN
        bInitAttempted := TRUE;
        SET_ALPHA.bAutoConfigure := TRUE;
        SET_ALPHA.bEnabled := TRUE;
        SET_ALPHA.nMaxAutoRecoveryAttempts := 3;
        SET_ALPHA.COMM.sRobotIP := '192.168.250.2';
        SET_ALPHA.COMM.tCommandExecutionTimeout := T#60S;
        SET_ALPHA.MOTION.DefaultLinearVelocity := 200.0;
        SET_ALPHA.MOTION.DefaultLinearAcceleration := 1000.0;
        SET_ALPHA.MOTION.DefaultJointVelocity := 1.6;
        SET_ALPHA.MOTION.DefaultJointAcceleration := 2.0;
        SET_ALPHA.sHomePoint := 'HOME';
        SET_ALPHA.sSafePoint := 'SAFE';
        SET_ALPHA.InstallationPose.x := 1000.0;
        SET_ALPHA.InstallationPose.y := 500.0;
        SET_ALPHA.bUseInstallationPose := TRUE;
        SET_ALPHA.PM.sDirectory := 'C:\ROBITF\Data\UR_ALPHA\';
        SET_ALPHA.PM.sFileName := 'Points.txt';
        SET_ALPHA.PM.bAutoPersist := TRUE;
        SET_ALPHA.JOG.fLinearVelocity := 10.0;
        UR_ALPHA.SET_UR := ADR(SET_ALPHA);
        bInitAccepted := UR_ALPHA.Initialize(
            nId := 100, sName := 'UR_ALPHA', nCycleOwnerId := 1);
    END_IF
    IF bInitAccepted THEN
        stCycle.nCycleId := stCycle.nCycleId + 1;
        IF stCycle.nCycleId = 0 THEN stCycle.nCycleId := 1; END_IF
        stCycle.nHostId := 100;
        stCycle.tCycleTime := T#10MS; // Replace with the actual PLC task period.
        UR_ALPHA.ServiceCycle(stCycle);
    END_IF
    ```
  - Reserve distinct nonzero IDs: the UR convenience initializer uses `nId + 1` for communication and `nId + 2` through `nId + 5` for Motion, Safety, Points and Jog.
  - `Initialize()` runs Setup, feature setup and configuration-request submission. A TRUE return means acceptance, not completion or operational readiness. Continue servicing the component and observe lifecycle/request status.
  - Connection, hardware enable, brake release, activation, start and motion authority remain explicit operations; `bAutoConfigure` is not a hardware enable.
- **Live changes**
  - Edit the original settings variable directly; the bound pointers remain the same:
    ```iecst
    SET_ALPHA.bAutoConfigure := FALSE;
    SET_ALPHA.MOTION.DefaultLinearVelocity := 100.0;
    SET_ALPHA.JOG.fLinearVelocity := 5.0;
    SET_ALPHA.PM.bAutoPersist := FALSE;
    ```
  - No rebinding, revision counter or cyclic bulk distribution is necessary for ordinary settings reads.
  - Default motion dynamics fill zero-valued command dynamics during command resolution; explicit nonzero command dynamics remain subject to validation and transport limits.
  - The software operating envelope is in `SET_ALPHA.MOTION.Limits`. Native transport limits remain a separate layer; neither is a safety-rated configuration.
  - Current command targets and accepted skill/operation parameters retain their execution snapshots. Future commands consume the current desired settings.
  - Communication endpoints are captured for the active connection; an address edit becomes effective on a subsequent connection, not halfway through an active session.
  - Installation geometry is applied only when enabled by `bUseInstallationPose` and the frame configuration preconditions permit it; tool TCP changes retain explicit configuration/confirmation requirements.
  - Point-file changes wait until the file transaction is idle, no edit is active and no unsaved changes exist. Pallet geometry remains subject to empty/unreserved lifecycle checks.
  - Do not replace/reallocate the settings instance during operation. Validate pointer lifetime and type compatibility after Online Change; do not rely on null pointers as configuration.
  - Related multi-field changes are not an atomic transaction. Coordinate updates at a quiescent state where consistency is required.
- **PointManager files**
  - `PM.sDirectory` is supplied by the Application; the default is `C:\Users\Public\Documents\`.
  - An empty `PM.sFileName` derives `<device name>_saved_points.txt`; an explicit filename overrides that default.
  - Example: `C:\ROBITF\Data\UR_ALPHA\Points.txt`.
  - The directory must exist and be writable on the PLC target. The PointManager validates the filename and path length; `bAutoLoad` and `bAutoPersist` control loading and saving. Configure a distinct filename for each independently managed device.
- **Other Library settings**
  - COMMON: settings DUTs; CORE: base pointers, lifecycle, standard skill/device operation settings; FEATURES: motion, communication, jog, points and pallet settings; DEVICES: device, motion device, robot, camera and tool bindings; ADAPTER: manufacturer-specific communication/transport and gripper settings.
  - EXECUTION references the implementations in CORE and settings types in COMMON.
  - `ST_Settings_Mecademic`, `ST_Settings_Beckhoff`, `ST_Settings_Xenax` and `ST_Settings_Baumer` compose their respective manufacturer communication structures; their concrete application/device integration must bind the matching communication and transport settings. The concrete UR convenience wrapper is implemented in ADAPTER.
  - `ST_Settings_StandardSkill.Param` and `ST_Settings_DeviceOperation.Param` are live draft parameters; an execution snapshots accepted parameters.
  - `ST_Settings_Tool`, `ST_Settings_GripperRobot` and `ST_Settings_PalletManager` expose specialized configuration. Independent external devices retain their own settings and lifecycle.
- **Migration and verification status**
  - Existing value-based configuration APIs remain in several blocks as a compatibility path; for pointer-bound blocks, the bound settings supply the desired values.
  - `SET_T` is now a pointer. Existing applications assigning the old value-style `SET_T` must migrate to the pointer form.
  - This document describes the Library source implementation introduced in commit `4dbc75db4a5f737d91c30b31e996afde05778920`. The separate Application and prebuilt `.library` binaries were not regenerated or migrated as part of that source change.
  - The source and inherited address conversions have not been compiled or tested in TwinCAT. Compile, regenerate the libraries and independently commission settings before deployment.
