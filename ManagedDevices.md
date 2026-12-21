# Managed devices

Use the Mecademic adapter in ADAPTER/POUs/Robot/FB_A5_Robot_Mecademic.TcPOU as the reference. The concrete classes live in ADAPTER because that project already depends on DEVICES. The base device classes remain usable with application-supplied communication.

## Application contract

1. Keep settings, hardware references and the HMI registry alive for the lifetime of the device. Supply shared permissions with ApplyManagedPermissions before setup and on each scan.
2. Bind the registry and root symbol path before calling SetupManaged. Reserve the root ID and the next five IDs for a motion device. The channel uses root + 1. Motion, safety, points and jog use root + 2 through root + 5. Setup records the first failure and does not repeat partially completed registrations.
3. Evaluate cell and procedure interlocks before RunManaged. Pass the same task cycle context to all devices. For the axes also pass the NC or JS reference. Never separately cycle a managed transport, channel or feature.
4. Use GetDeviceState() or HMI_DEVICE_S.eDeviceState for operational state. GetState() still reports the internal service lifecycle. Ready requires the device's own readiness checks. Busy covers owned motion or an active command. Readiness never grants permission to issue a command.

The application owns physical interlocks, tool registration, robot assignments, calibration, skill parameters and process sequencing. Tools use RunManaged after their existing setup and registration. Skills, procedures and processes remain explicitly triggered.

## Startup and recovery

A valid setup queues configuration. Connection waits for successful completion of the channel configuration ticket. Each service waits for its own configured READY state before submitting Start. Start receipts and outcomes are retained on the instance. The channel may keep retrying a timed-out first connection while requested and enabled, with a positive retry delay and nonzero retry allowance. The existing retry limit applies after a successful connection. Manual disconnect cancels connection demand.

Service startup does not request homing, jogging, gripping, camera capture, reset or motion resume. The existing startup queue reconciliation and verified stop still apply. A stop, pause, failed start or recovery requires explicit intervention. Automatic power remains a separate one-attempt-per-enable request within the existing 30 second window. Restoring an interlock does not rearm it.

## Offline and commissioning checks

Rebuild the library set in dependency order before resolving the application against it. The generated library packages and boot project are separate from these source changes. Verify version resolution and rebuild the application before using its generated symbols.

- Check 46 inputs and 25 outputs under GVL_Charlie.MECA_CHARLIE.Transport. Check the working counter and status word under each axis Transport. Verify the NC IDs against the configured axes.
- With actuation inhibited, confirm that frozen timestamps, invalid working counters and missing velocity data prevent false standstill evidence. Check that fresh samples restore feedback.
- Check late device startup, manual disconnect, stop, permit loss, fault acknowledgement and an occupied motion lease. Confirm no command is replayed.
- Verify that a completed command returns the device to Ready while its service remains EXECUTING. Check the HMI registry for the nested Channel paths and UR_COMM on Alpha.
