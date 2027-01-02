---
guideline_uuid: caa73328-4f82-42eb-a609-68ee87951f18
guideline_slug: repository-routing
title: "Repository Routing"
document_schema_version: 4
standing: active
---

# Repository Routing

Where a change belongs, and when and where to push it. Every agent session in the kernel, an engine or the steward follows this; each engine's `CLAUDE.md` carries a summary of it from the scaffold.

## Where a Change Belongs

The ruling behind this section and the next two: `decision:2026-11-25-a-change-goes-to-the-repository-that-owns-it`.

| Repository | Owns | Never holds |
| --- | --- | --- |
| `convergence-engine-kernel` | The document kinds and the document header, the shared definitions (`registries/`: the terms every engine shares and the vocabularies every engine reads), the `engine-` tools and the scaffold that creates engine repositories | One discipline's content; personal data |
| `convergence-engine-standards` (**planned**: the maintainer plans it as an open-source repository; not yet created as of 2026-11-25) | The official standards shared between engines | One engine's own standards; personal data |
| `{engine-slug}-convergence-engine` (an engine's own repository) | That engine's own standards, Decisions, registries and backlog, and its own tools, named with its slug | Anything every engine needs unchanged; another discipline's content; personal data |
| A steward engine, if one is used | Routing: which engine a request goes to, and which repository a change request goes to | Any engine's standards; personal data |
| A workspace (a person's or a group's own repository) | That person's or group's own content, personal data included | Standards or tools meant for others |

Telling the kernel from the standards repository: the kernel holds what every engine needs unchanged and nobody selects (`registry:terms`, `kernel`); the standards repository holds standards that several engines adopt. Work that belongs in one discipline goes to that engine; the discipline test places work that could go to several (`registry:terms`, `discipline-test`).

**Personal data never goes in an engine, the kernel or the standards repository.** A document refers to a person an engine serves as "the individual", or by the phrase the engine names for it in its own `registries/terms.md`; the people a group's engines serve are its members (`registry:terms`, `member`, `the-individual`). Anything personal belongs in that person's workspace.

**Material a member supplies that names other people** is used in session where that helps its purpose, referring to the people in it by role or relationship, not by name. Nothing stored ties back to an individual, and where only an aggregate is needed only the aggregate is kept. Text carrying personal details is redacted before it goes to the closed-question service. Names tied to a member's private work never enter a repository that will become open source; they may go in that member's personal workspace (`decision:2026-11-26-private-details-are-used-for-their-purpose-and-never-stored-or-published`, `decision:2026-11-26-private-details-are-used-for-their-purpose-and-never-stored-or-published`).

**A Change lives where its content changed**: a Change to the kernel in the kernel, a Change to an engine in that engine, a Change an engine makes to a member's work in a workspace. An Assumption lives with the Change that relies on it. A Change in a public repository links a private request by the request's UUID only, plus any other non-private information usually stored (`decision:2026-11-26-the-kernel-document-kinds-and-their-fields`).

**Until `convergence-engine-standards` exists**, a standard shared between engines is recorded as a backlog item in the kernel that names that repository as its home. It is neither added to the kernel nor copied into the engines that need it.

## Selecting, Combining and Overriding Standards

A group selects whichever standard modules are relevant to its engine's discipline, any number, may select several together, and settles conflicts between them by its own rulings; each action keeps one ruling standard module (`decision:2026-11-25-standard-modules-are-selected-and-composed`, in the one term `decision:2026-12-28-one-term-standard-module-and-the-standards-package-is-retired` gives it). A curated composition of standard modules, chosen as a whole, is not built yet (`backlog:curated-compositions-of-standard-modules`).

- **A minor adjustment to a selected standard module** (someone likes a writing standard module but wants a few changes for their own voice) is an override in their own workspace. The selected standard module stays untouched, so its updates arrive without upkeep. Overrides follow this precedence (`decision:2026-11-25-a-workspace-override-narrows-the-kernel-and-adjusts-a-standard-module`):
  - **Kernel standards** may only be narrowed by a standard module or a workspace, never loosened.
  - **A standard module's standards** may be adjusted in either direction by workspace overrides. Each override is logged and survives the standard module's updates.
  - **A standard module's standard marked as a safeguard** may only be narrowed.
  - **Privacy:** an individual may turn privacy protections off for themselves alone. Nobody may release another person's private or proprietary information without that person's documented permission.
- **Changing the selected standard module, or publishing a new one,** is optional: a choice for whoever wants the change shared, made in the repository that owns the standard module.
- **Pinning a selected standard module**, in an engine or a workspace: `selected-modules.yaml` and its lock (`artifact-types/registry.md` § Standard Module Selection and Lock).

## When Work Needs a Change Elsewhere

When work in one repository needs a change that another repository owns:

1. Make the change in the owning repository, in its own worktree, on its own branch, with its own pull request.
2. Never copy it into the dependent repository: no vendored code, no local patch, no duplicated template or definition.
3. The dependent repository receives it the way it receives everything from that owner: for the kernel, by moving its pinned commit (§ Pinning an Unmerged Kernel Commit).
4. Each pull request links the other, so a reviewer of either sees the whole change.

If the owning repository does not exist yet, raise the change as a backlog item where the table above says it waits.

### Who Routes It

When an engine's work finds a change that another repository owns, the engine passes a change request to the steward, which routes it to the kernel, the standards repository, an engine, or wherever it belongs. When that repository is not available locally, the steward drafts an issue for it on its code host. Until steward routing exists, the session routes the change itself by this document. Engines never communicate with each other directly; a steward coordinates work across engines. An engine used without a steward still works, with fewer capabilities than through one.

### Raising an Issue, Contributing a Change

- **Contributing is a choice.** Anyone may raise an issue on a convergence engine, the kernel or the standards repository without working to push a change through.
- **A repository that is not local** may be pulled, and the change drafted there for review, following § When and Where to Push.
- **Opening an issue is outward-facing.** By default the agent drafts the issue and a person files it, until the group relaxes that.

## Citing Across Repositories

A document cites, or relates to, a document in its own repository, or one of the pinned kernel or a pinned standard module, by UUID; lint resolves these from installed data (`REFERENCE_RESOLVES`, `RELATION_TARGET`). No engine cites another engine's standards or Decisions: a Decision several engines need goes to the standards repository, which engines select. A result citing another result by its result kind and UUID, and the steward's routing data, are not citations of standards and are exempt (`decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards`). A case that seems to need a citation of another engine is raised at once.

## When and Where to Push

- Commit each coherent step once it passes its checks, on a branch in a worktree; never in the main checkout.
- Push the branch to the owning repository's own `origin`, never to another repository's, and open a pull request (a draft while work continues) into the branch that repository's open work targets. Keep pushing as commits land.
- Never merge. The maintainer merges, and says when.
- Create every new repository with a README, so its first push has a base.

## Licence

Every repository is licensed Apache-2.0, for code, standards, templates and examples alike, declared once in `REUSE.toml` beside a `LICENSE` file. Files carry no per-file licence identifier lines, and there is no `INTENT.md` (`decision:2026-11-29-every-repository-is-licensed-apache-2-0-declared-once-in-reuse-toml`).

## Pinning an Unmerged Kernel Commit

During the early, rapid-development stage, a dependent pull request may pin a kernel commit that is not yet merged (`decision:2026-11-25-a-dependent-pull-request-may-pin-an-unmerged-kernel-commit`), only while:

1. the dependent pull request stays a **draft** until the kernel pull request merges;
2. the two pull requests reference each other;
3. the kernel pull request is merged with a **merge commit**, so the pinned commit stays reachable;
4. after the merge, the pin moves to the merged commit if needed, and only then may the dependent pull request leave draft.
