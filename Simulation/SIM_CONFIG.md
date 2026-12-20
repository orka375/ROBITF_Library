# Simulator configuration

Edit `config.yaml` in this directory, then run `python sim.py`.

## Independent robot switches

- `ur5e.enabled: true/false`: enable or disable the UR5e RoboDK controller bridge (dashboard, URScript and RTDE sockets).
- `meca_ads.enabled: true/false`: enable or disable the Meca ADS/RoboDK bridge.
- `tool_ads.enabled: true/false`: optional UR tool bridge, only started when UR5e is enabled.

The UR5e parameters (robot name, network address, TCP ports, RTDE frequency, sampling frequency and simulation speed) are under `ur5e:`. Meca configuration remains under `meca_ads:`.

To run with **no robots**, set `ur5e.enabled: false` and `meca_ads.enabled: false`. The process remains running in standby until Ctrl+C, opens no UR ports, and does not attempt to connect to RoboDK.

To run Meca only, disable UR5e and enable `meca_ads`. To run UR5e only, enable UR5e and disable `meca_ads`.

The UR settings also accept legacy top-level values as fallbacks for installations with older config files. If enabled, the UR5e robot must exist in your RoboDK station.
