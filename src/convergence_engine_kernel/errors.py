"""The kernel's shared error vocabulary. Entry shells translate these into messages and exit codes."""


class KernelError(Exception):
    """Base for every error the kernel raises on purpose."""


class InvalidArgument(KernelError):
    """A caller supplied a value that fails validation; the message names the argument and the rule."""


class TargetCollision(KernelError):
    """Writing would replace files that already exist and were not named for replacement."""


class DocumentExists(KernelError):
    """A document with the requested slug already exists."""


class KernelDataMissing(KernelError):
    """The kernel's vocabularies, document templates or engine repository templates cannot be found."""


class MalformedDocument(KernelError):
    """A file the kernel must read (a registry, a configuration) is not in its expected shape."""


class ModuleSourceUnavailable(KernelError):
    """A standard module's source repository could not be reached, or git refused an operation on it."""


class ModuleResolutionFailed(KernelError):
    """A pinned standard module could not be resolved exactly as selected: moved, renamed, ended, another version, or a
    requirement unmet."""


class ModulesNotSynced(KernelError):
    """A locked standard module is missing from the cache, or its cached files differ from what the lock records."""


class SourceUnreachable(KernelError):
    """Another party's repository or file could not be read; the message says which and why."""


class CheckProviderFailed(KernelError):
    """A standard module's check provider could not be loaded, raised an error, or reported outside its contract."""
