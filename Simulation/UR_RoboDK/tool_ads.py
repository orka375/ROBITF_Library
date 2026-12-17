"""V2 ADS tool feedback bridge.

URScript owns simulated tool actuation; ADS publishes evidence only. The former
V1 bOut / bToolActive polling must not drive the same RoboDK tool a second time.
"""
from runtime_ads import RuntimeAdsBridge


class ToolAdsBridge(RuntimeAdsBridge):
    """Existing tool_ads entry point; use isolated V2 runtime feedback symbols."""
