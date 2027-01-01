"""One settings system: every setting the kernel's tools read, named `{section}.{key}`, kept in `.engine-configuration/` and
resolved through layers so each place names only what it changes (`guideline:configuration`).

Tools and other code read a setting with `read_configuration(root).get(...)`, `.values([...])` or `.section(...)`; an agent asks
`engine-config get KEY [KEY ...]`.
"""

from convergence_engine_kernel.configuration.resolution import Configuration, ResolvedSetting
from convergence_engine_kernel.configuration.sources import read_configuration

__all__ = ["Configuration", "ResolvedSetting", "read_configuration"]
