# VIS manager integration

The VIS manager supports 16 registered devices, one communication, jog, point, safety and motion manager feature per device. Host supplies associations; no automatic discovery of feature ownership. Register after component identity is initialized. Register only long-lived FB instances in the same PLC application, never method-local temporary instances. Typed features use stored pointers; clear and re-register after online change or any source relocation before refreshing. Do not dereference across PLC runtimes. Separate VIS runtime requires a value-only transport; no ADS integration is included.

Call Publish() once per owning task cycle after authoritative updates; it reads GVL_Vis.nRequestedDeviceId, calls Refresh and copies stData to GVL_Vis. For a host-managed transport use Refresh and copy the output yourself. One publisher only. Selection zero or unknown produces an empty selected context. Device list is compacted, selection uses stable ID not row index. InvalidatePublished on source loss or before source destruction/relocation; Clear unregisters all sources and clears local output; call InvalidatePublished to clear global output. Unregister invalidates local output; publish again before exposing new state. No task or program is automatically scheduled. Generation is a refresh counter, not native feedback freshness or an atomic inter-task transfer protocol. UI must treat invalid snapshots and stale native feedback as unknown. If host task stops, a separate consumer watchdog/transport is required to detect frozen data. No execution or motion command routing.

Example in the same PLC application (actual host names supplied by integrator):
```iecst
// Initialization after device and feature setup:
fbVis.RegisterDevice(ipDevice := ipRobot);
fbVis.RegisterJog(nDeviceId := nRobotId, fbFeature := fbJog);
// Cyclic, after device and feature updates:
fbVis.Publish();
```

Acceptance: compile in TwinCAT; test null/zero/duplicate registration, capacity 16, unknown selection, selection switching, identity mismatch, feature absence, unregister, clear, pointer lifetime, and publication. No TwinCAT compile or runtime test performed. Native TcVIS variable bindings and navigation remain pending.
