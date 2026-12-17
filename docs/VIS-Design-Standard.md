# VIS Design Standard v1.0

## Approved configuration
1920 x 1080 design canvas; light content, dark left sidebar; slightly rounded corners (0–4 px); English only; mouse and keyboard; separate Point Manager page. Use native TwinCAT PLC Visualization, targeting integrated visualization, TargetVisu and WebVisu wherever supported. Original ROBHMI is a functional reference, not a runtime dependency.

## Layout
Use an 8 px grid. Main header (0,0,1920,64); sidebar (0,64,224,1016); content frame (240,80,1664,952); footer (224,1048,1696,32). Coordinates are x,y,width,height. Page local origin is the content frame origin. Standard margin and group spacing 16 px; control spacing 8 px; buttons, inputs and table rows 40 px high; navigation buttons 48 px; group headers 32 px; status indicators 16 px. Use proportional scaling with preserved aspect ratio where supported; verify all runtimes independently.

## Style
Background #F1F3F5; panel #FFFFFF; group header #E2E7EC; sidebar #2D3945; header #202A34; primary action #2563A8; text #202A34; border #CBD5E1. Semantic colors: success #15803D, warning #D97706, fault #DC2626, information/executing #2563A8, inactive #94A3B8, unknown #64748B. Always accompany meaningful colors with text or symbols. Editable fields white with visible border; read-only fields grey. Arial or verified equivalent: application title 26 px, page title 22, group title 18, standard/button/table 16, secondary 14, important values 24. Use equivalent runtime font sizes after rendering checks. Sentence case, explicit engineering units, right-aligned numeric values. No decorative animations. Provide visible keyboard focus and predictable tab order.

## Navigation
Permanent header with software stop and reset requests, left sidebar, central frame and footer. Default Overview. Pages: Overview, Jogging, Skills, Points, Recovery, Alarms, Diagnostics, Recipes, Settings, optional EtherCAT. Unsupported pages or controls hidden; temporarily unavailable actions disabled with reason. Keep global stop accessible on all pages; distinguish software stop from safety-rated emergency stop.

## Object organization
Existing VIS project is the intended integration target. Do not create a duplicate project.
- Visualizations/Main: VISU_Main, UC_Header, UC_Navigation, UC_Footer.
- Visualizations/Pages: PAGE_Overview, PAGE_Jogging, PAGE_Skills, PAGE_Points, PAGE_Recovery, PAGE_Alarms, PAGE_Diagnostics, PAGE_Recipes, PAGE_Settings, PAGE_EtherCAT.
- Visualizations/Components: Common, Devices, Features, Skills, Diagnostics.
- Visualizations/Parameters: PARA_<Skill>; Dialogs: DLG_<Purpose>.
- TextLists: TL_<Purpose> (English labels and enum display); ImagePools: IP_<Purpose>.
- DUTs: E_Vis*, ST_Vis*; POUs: FB_Vis*; GVLs: GVL_Vis where needed.
Use parameterized reusable visualization interfaces; avoid direct dependencies on concrete robot manufacturers.

## Functional contract
VIS displays read-only status snapshots, edits staged parameters and submits command requests. Existing device, feature, execution and diagnostic layers retain authority. Do not duplicate state machines or write directly to hardware drivers. Bind availability to capabilities and command authorization. Capture target identity at request time; selection changes must never redirect active commands. Validate parameters and authorization in PLC logic independently of UI. Show unknown/stale feedback explicitly, never as a valid zero. Jogging requires continuous authorization, release handling and timeout; loss of client or focus must not leave motion commanded. Reset/acknowledgment never starts motion. Recovery and continuation are separate; resume/resend only when explicitly authorized. Do not implement safety functions in visualization.

## Preparation and acceptance
1. Locate the existing VIS.plcproj and visualization manager in the working branch; inspect actual project references and native visualization serialization.
2. Establish folders, native style, text lists and main frame using the existing project.
3. Build reusable status, command, selection and parameter components; map them to verified V2 interfaces.
4. Implement pages in order: Overview, Jogging/Points, Skills, Alarms/Diagnostics/Recovery, Recipes/Settings/EtherCAT.
5. Compile in TwinCAT; verify integrated, TargetVisu and WebVisu separately, including scaling, keyboard navigation, disabled states, client disconnect and command authorization using mock devices before hardware.
6. Record runtime-specific limitations; do not claim compatibility without testing.

## Repository status at authoring
Neither accessible master nor main tree contains VIS.plcproj or native .TcVIS files. This document establishes the approved baseline; native project preparation is blocked until the existing VIS project is available. No duplicate project or guessed visualization XML is introduced.
