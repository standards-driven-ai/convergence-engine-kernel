"""The kernel's clock: every moment and date a tool writes or compares is in UTC, never the machine's local zone
(guideline:writing-documents § Every Document). A tool reads it through `now`, which its tests replace."""

import datetime


def now() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


def today() -> datetime.date:
    """The UTC date, which a slug, a file name and every `…_on` field take."""
    return now().date()
