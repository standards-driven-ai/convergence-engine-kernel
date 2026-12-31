"""The code host that serves our own repositories (`code_host` in `.engine-lint.yaml`): the web views of their files
that `OWN_FILE_BY_PATH` refuses, and what is untested on a host other than GitHub's. Pure.

Any git host may be named. GitHub's forms are tested; another host is read with the same forms, as GitHub Enterprise
Server serves them under its own hostname, until a member acknowledges what is untested there
(`code_host_untested_acknowledged`; `decision:2026-12-28-our-own-files-are-cited-by-repository-and-path`).
"""

import re
from functools import cache

from convergence_engine_kernel.friction_notices import friction_disclosure_notice

DEFAULT_CODE_HOST = "github.com"
CODE_HOST_ACKNOWLEDGEMENT_KEY = "code_host_untested_acknowledged"
LINT_CONFIG_FILE = ".engine-lint.yaml"
_LABEL = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
_CODE_HOST = re.compile(rf"{_LABEL}(?:\.{_LABEL})+(?::\d{{1,5}})?")
_OWN_REPOSITORY = r"standards-driven-ai/(?:convergence-engine-[a-z0-9-]+|[a-z0-9-]+-convergence-engine)/"
# GitHub's file, tree and raw views, and its raw-file host (docs.github.com, "Getting permanent links to files",
# https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files, read 2026-12-29).
_GITHUB_VIEWS = re.compile(
    rf"https?://(?:github\.com/{_OWN_REPOSITORY}(?:blob|tree|raw)/|raw\.githubusercontent\.com/{_OWN_REPOSITORY})\S*"
)


def is_code_host(value: object) -> bool:
    """Whether `value` is a lowercase host name with at least one dot, and optionally a port."""
    return isinstance(value, str) and _CODE_HOST.fullmatch(value) is not None


@cache
def own_file_web_views(code_host: str) -> re.Pattern[str]:
    """A web URL to a file of one of our repositories on `code_host`: a file, tree or raw view. On a host other than
    GitHub's, GitHub Enterprise Server's forms: the same views under the host, and raw files at `https://{host}/raw/` or,
    with subdomain isolation, `https://raw.{host}/` (docs.github.com, "Enabling subdomain isolation", GitHub Enterprise
    Server 3.14, read 2026-12-31:
    https://docs.github.com/en/enterprise-server@3.14/admin/configuring-settings/hardening-security-for-your-enterprise/enabling-subdomain-isolation
    )."""
    if code_host == DEFAULT_CODE_HOST:
        return _GITHUB_VIEWS
    host = re.escape(code_host)
    views = rf"{host}/{_OWN_REPOSITORY}(?:blob|tree|raw)/|{host}/raw/{_OWN_REPOSITORY}|raw\.{host}/{_OWN_REPOSITORY}"
    return re.compile(rf"https?://(?:{views})\S*")


def untested_code_host_explanation(code_host: str) -> str:
    """What is untested on a code host other than GitHub's, what acknowledging it records, and the friction-disclosure
    notice."""
    notice = friction_disclosure_notice(
        "A code host other than github.com stops lint until a member acknowledges what is untested there",
        CODE_HOST_ACKNOWLEDGEMENT_KEY,
        LINT_CONFIG_FILE,
        "a link to one of our files in a form the host does not share with GitHub passes lint unrefused",
    )
    return (
        f"code_host names {code_host}, where the kernel's link forms are untested; they are tested only on {DEFAULT_CODE_HOST}. "
        f"On {code_host}, OWN_FILE_BY_PATH refuses a link in GitHub's forms, as GitHub Enterprise Server serves them: a file, "
        f"tree or raw view at https://{code_host}/standards-driven-ai/{{repository}}/blob|tree|raw/…, and a raw file at "
        f"https://{code_host}/raw/… or https://raw.{code_host}/…; a link in any other form, or to our repositories under "
        "another owner, passes unrefused. Nothing the kernel fetches is built from code_host: standard modules, catalogs "
        "and engines are fetched from the URLs their sources name. Ask the member to read this; once they acknowledge it, "
        f"set `{CODE_HOST_ACKNOWLEDGEMENT_KEY}: {code_host}` in {LINT_CONFIG_FILE}. {notice}"
    )
