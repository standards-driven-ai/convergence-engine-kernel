"""One settings system: every setting the kernel's tools read, named `{section}.{key}`, kept in `.engine-settings/` and
resolved through layers so each place names only what it changes (`guideline:configuration`).

Tools and other code read a setting with `read_settings(root).get(...)`, `.values([...])` or `.section(...)`; an agent asks
`engine-config get KEY [KEY ...]`.
"""

from convergence_engine_kernel.settings.resolution import ResolvedSetting, Settings
from convergence_engine_kernel.settings.sources import read_settings

__all__ = ["ResolvedSetting", "Settings", "read_settings"]
