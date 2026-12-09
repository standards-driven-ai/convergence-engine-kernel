"""The tool's error vocabulary."""


class UseCaseUnreadableError(Exception):
    """A file that cannot be read as a use case at all: missing, not text, or without a readable header."""
