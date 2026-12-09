"""Loading YAML safely, with libyaml's C parser when PyYAML was built with it.

The C loader parses front matter several times faster than the pure-Python one; both construct only plain YAML types.
"""

from typing import Any

import yaml

PURE_PYTHON_LOADER: Any = yaml.SafeLoader
C_LOADER: Any = getattr(yaml, "CSafeLoader", None)
SAFE_LOADER: Any = C_LOADER or PURE_PYTHON_LOADER
YAMLError = yaml.YAMLError


def load_yaml(text: str, loader: Any = SAFE_LOADER) -> Any:
    """Parse YAML with a safe loader: the C one when libyaml is present, otherwise the pure-Python one."""
    if loader not in (C_LOADER, PURE_PYTHON_LOADER) or loader is None:
        raise ValueError("load_yaml takes only PyYAML's safe loaders")
    return yaml.load(text, Loader=loader)  # the loader is always a safe one, checked above
