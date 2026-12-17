- **ROBITF V2 – Naming convention**
  - Function blocks: `FB_<Category><Level>_<Name>`, e.g. `FB_D3_Robot`.
  - Use the same name in the `.TcPOU` filename, POU declaration and project references.
  - Use PascalCase for descriptive type names; keep the existing prefix and meaningful vendor suffixes, e.g. `FB_A5_Comm_UR`.
- **Categories**
  - `D` – Device, e.g. `FB_D2_MotionDevice`.
  - `F` – Feature, e.g. `FB_F2_Jog`.
  - `A` – Adapter, e.g. `FB_A5_Comm_UR`.
  - `E` – Execution, e.g. `FB_E2_Skill`.
  - `U` – Independent utility without an inheritance number, e.g. `FB_U_Messenger`, `FB_U_FrameManager`.
- **Inheritance level**
  - `FB_0_Component` is the common component root.
  - Each `EXTENDS` adds one level; `IMPLEMENTS` does not change the level.
  - Category describes the function block's role, not its parent's category or PLC project.
  - Independent adapter and execution blocks use level 0, e.g. `FB_A0_Transport_UR` and `FB_E0_CameraRuntime`.
  - If an intermediate base class is added, update the levels and references of affected descendants.
- **Example inheritance diagram**

  ```mermaid
  graph TD
    C[FB_0_Component] --> D[FB_D1_Device]
    C --> F[FB_F1_Feature]
    C --> E[FB_E1_Executable]
    D --> MD[FB_D2_MotionDevice]
    MD --> R[FB_D3_Robot]
    R --> M[FB_D4_Manipulator]
    R --> UR[FB_A4_Robot_UR]
    F --> COM[FB_F2_Communication]
    COM --> UC[FB_F3_UnitCommunication]
    UC --> N[FB_A4_NativeUnitAdapter]
    N --> A[FB_A5_Comm_UR]
    F --> J[FB_F2_Jog]
    E --> S[FB_E2_Skill]
  ```

- **Integrated devices and features**
  - Use short uppercase instance names: `COMM`, `MOTION`, `SAFETY`, `PM`, `JOG`, `TOOL`, `ROBOT`, `MESSENGER`.
  - Qualify the instance when necessary: `UR_COMM`, `UR_TRANSPORT`.
  - Keep private implementation variables descriptive with a leading underscore, e.g. `_boundComm`.

  ```iecst
  VAR_INPUT
      COMM   : I_UnitCommunication;
      MOTION : FB_F2_MotionManager;
      SAFETY : FB_F2_RobotSafety;
      PM     : FB_F2_PointManager;
      JOG    : FB_F2_Jog;
  END_VAR
  ```

- **Other PLC objects**
  - Interfaces: `I_UnitCommunication`; standalone functions: `F_ConvertPoseUnits`.
  - Structures: `ST_MotionStatus`; enumerations: `E_Commands`; global variables: `GVL_Messaging`.
  - No inheritance numbering for interfaces, functions, DUTs or methods.
  - Group methods in purpose-specific, numbered folders, e.g. `01_Configuration`, `02_Lifecycle`, `03_Commands`.
