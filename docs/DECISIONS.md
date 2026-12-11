# Decision log

Reasoning behind non-obvious changes, newest first. Companion documents:
[REVIEW.md](archive/REVIEW.md) (the original feature-completeness review that
drove v0.9) and [PLAN.md](archive/PLAN.md) (the phased implementation plan).
Both are archived: everything in them has shipped.

---

## 2026-12-10 — Dependabot auto-merge runs on `pull_request`

### Why

GitHub now blocks `pull_request_target` on public repositories by default,
with enforcement from 2026-12-02. From 2026-12-06 every run of
`dependabot-auto-merge.yml` ended in `startup_failure`, so no Dependabot PR
could be armed for auto-merge.

### What changed

- The workflow runs on `pull_request`.
- The job runs only for branches that start with `dependabot/uv/`.

### Why not an Actions policy that allows `pull_request_target`

A policy scoped to this one file would also work. It is a repository setting
that the code does not show, and it keeps an event GitHub is steering public
repositories away from. GitHub's own Dependabot auto-merge example uses
`pull_request`.

### Correction to the original auto-merge entry

That entry says Dependabot `pull_request` runs get a read-only token, which
cannot enable auto-merge. Read-only is only the default. The workflow's
`permissions` key raises it, and the workflow already had that key.

### Why the branch check

`pull_request_target` took the workflow file from `main`. `pull_request` takes
it from the PR. A Dependabot bump of `fetch-metadata` edits this file, so the
new version would run with a write token before anyone reviewed it. The job
never acted on `github-actions` PRs, so skipping them loses nothing.

### Not verified yet

Only a Dependabot `uv` PR can exercise this job. The next one is the test.

---

## 2026-11-10 — Archived items: reachable by name, counted on delete

### Why

Homebox leaves archived items out of `GET /entities` unless
`includeArchived=true` is sent. 1.5.0 added that switch to `search_items`
and recorded the rest as an open question. Reading every caller of
`_search_all` then found three places where the hidden items give a wrong
result, one of them in a delete.

### What changed

- **`_exact_matches` falls back to archived items.** It runs the same
  two-step lookup as before on active items. Only if that finds nothing does
  it run again on archived items.
- **`delete_location` counts archived items.** A location that held only
  archived items passed the emptiness check. The delete then orphaned them
  to the top level without `confirm_nonempty=True`.
- **`field_index` includes archived items.** It exists to prevent duplicates
  before an import, and an archived item still holds its alias value.

### Why active items win instead of one merged lookup

A merged lookup would make an old behavior worse. A common history is: sell
the drill, archive it, buy another, give it the same name. Today
`set_item("Drill")` updates the new one. With a merged lookup the same call
would be refused as ambiguous. With the fallback, every identifier that
resolved before resolves to the same item, and the only new result is a
match where there was none.

### Why the archived pass is cheap

Homebox has no archived-only filter, so the archived pass asks for
everything. The list rows carry `archived`, so the pass fetches detail only
for the archived rows. A miss with an alias field configured used to cost
one detail GET per item; it now costs that plus one per archived item.

### Why the fuzzy read fallback and the listings stay active-only

`get_item("drill")` falls back to the first keyword hit. An archived hit
there would be a guess about an item the user has put away, so the fallback
does not look. `warranties_expiring`, `location_contents` and default
`search_items` answer "what do I have", which is what the archive flag
removes an item from. The move and create destination lookup is unchanged
too: putting an item into an archived container is not a case anyone asked
for.

### Verified

14 new tests in `tests/test_archived.py`; 7 fail on the 1.5.0 code. One of
them asserts the request count of the archived pass. 162 tests pass and
ruff is clean. A read-only run against a live 0.26.2 instance resolved each
of its 3 archived items by name with `get_item`. No write ran live.

---

## 2026-11-10 — Completeness pass: search filters, sold fields, a test per tool

### Why

A review of the project after 1.4.0 found no open plan items, but three kinds
of gap. Two read tools returned less than the write tools could set. 21 of 39
tools had no test. The repository had no security policy, no issue or PR
templates, and two planning documents that read as open work.

### What changed

- **`get_item` returns the sold fields.** `mark_sold` wrote `soldDate`,
  `soldTo`, `soldPrice` and `soldNotes`, and no read tool returned them. This
  completes #25, which did the same for `description`, `insured`, `archived`
  and `warrantyDetails`.
- **`search_items(location=…)`.** The location is resolved as everywhere else
  (name or `/` path). The search sends the id of that location and of every
  location beneath it as `parentIds`, 40 ids per request.
- **`search_items(include_archived=…)`.** Homebox hides archived items from
  `GET /entities`, so an archived item could not be found by search at all.
  The flag sends `includeArchived=true`. A summary row carries
  `archived: true` only for an archived item, so normal output is unchanged.
- **A test for every tool.** `tests/fake_homebox.py` is an in-memory Homebox
  that keeps state. Its PUT replaces the entity, as Homebox 0.26 does. A write
  tool that forgets to preserve a field now fails a test, where before only
  `_preserve_item_body` was tested and the tools that call it were not.
- **Repository:** `SECURITY.md`, issue forms, a PR template, an `Unreleased`
  changelog section, Python 3.14 in CI, and the `Production/Stable`
  classifier. `PLAN.md` and `REVIEW.md` moved to `docs/archive/`.

The `main: require CI` ruleset names its required checks by Python version.
`test (3.14, lowest)` and `test (3.14, latest)` were added to it on
2026-11-10, after the 3.14 jobs had run green on two PRs.

### Why a location filter matches sub-locations but not items inside items

"Power tools in the Garage" means the whole garage, shelves included, so a
direct-children filter would give the wrong answer to the usual question.
The location tree is already in hand from resolving the name, so the
sub-location ids cost no extra request. Items inside items are different:
finding them needs one request per container item. `location_contents(
recursive=True)` already does that walk, and the docstring points to it.

### Why `includeArchived` although the swagger omits it

Homebox 0.26.2's swagger lists only `q`, `page`, `pageSize`, `tags` and
`parentIds` for `GET /entities`. A read-only probe of a live 0.26.2 instance
returned 639 items without the parameter and 642 with it. The server honors
it; the swagger is incomplete. The same probe showed that repeated
`parentIds` are ORed (33 + 4 = 37) and that `q` and `parentIds` are ANDed.

### Why a fake server instead of more per-test route mocks

The older tests register one respx route per request. That works for a
resolver test, but a write tool makes four or five requests, and a canned
GET response cannot show whether the PUT wiped a field. The fake keeps one
entity and applies the PUT to it, so the assertion reads the stored state.
The older tests keep their route mocks; they test request order and counts,
which the fake does not constrain.

### Why the README states release provenance

Every file on PyPI from 0.9.0 to 1.4.0 (16 files) carries a PEP 740
attestation naming this repository, `publish.yml` and the `pypi`
environment. `pypa/gh-action-pypi-publish` produces them by default under
trusted publishing, so the workflow did not change. The README did not say
so, and a user had no stated way to tell this package from a copy. The
verify command in the README was run against the 1.4.0 wheel and returned
`OK`. The text claims a tie to the repository and workflow, not to an exact
commit: the commit is in the signing certificate, but the verify command
does not print it.

### Found on the way

`tests/conftest.py` popped `HOMEBOX_LABEL_DIR`, but the module's `.env`
loader uses `setdefault`, so a developer's real `.env` put the value back. A
label test would then write into the real label directory. The first run of
the new `qrcode` test did exactly that (one 7-byte file, removed). conftest
now sets the variable to an empty string. CI has no `.env`, so it was never
affected.

### Not changed

By-name resolution (`_exact_matches`) did not see archived items in 1.5.0.
The entry above this one changes that.

### Verified

148 tests pass on Python 3.13 and 3.14 (78 before). Ruff 0.16.7 is clean.
The search parameters were probed read-only against a live 0.26.2 instance.
The new `search_items` filters then ran read-only against the same instance:
a location with 20 sub-locations returned 164 items (14 are direct children),
and `include_archived` added the 3 archived items, each flagged. No write
tool was run live; the write tools did not change.

---

## 2026-10-25 — `move_item` refuses a location (#19)

### Why

`_resolve_exact` resolves an assetId to any entity, including a location.
`move_item` didn't check the kind, so it could move a location under an
item. The #18 probe showed that Homebox then drops the location from
`/entities/tree`.

### What changed

`move_item` returns an error for a location and points to
`set_location(parent=…)`, as `delete_item` already does.

### Why not guard `_resolve_exact` instead

Some write tools are meant to work on locations. For example,
`attach_document` adds wayfinding photos to them. Only `move_item` changes a
parent: `duplicate_item` keeps the original's parent, and no other write tool
takes one. So the guard sits in the one tool that can do the damage.

### Verified

`test_move_refuses_a_location` fails on the old code. A live run gave
`move_item` a `ZZ ` location's assetId and an item destination. The move
was refused, and the location stayed in the tree.

---

## 2026-10-25 — `create_item` into an item; location parents stay location-only (#18)

### Why

#7 let `move_item` put an item inside another item. `create_item` still
accepted only a location, so creating a lens in a camera bag took two calls.

### What changed

`create_item` resolves `location` with `_find_destination`, the same
resolver as `move_item`. The order is unchanged: strict assetId, then
location, then item.

### Not changed, and why

- **`set_location(parent=…)` and `create_location(parent=…)`.** A live probe
  on 0.26 found that Homebox accepts a location placed under an item. The
  location then disappears from `/entities/tree`, even with
  `withItems=true`. `_find_location`, `list_locations` and `delete_location`
  can no longer find it by name. An item parent there would hide the
  location, so they stay location-only.
- **`import_csv`.** It sends `HB.location` to Homebox's own import, which
  creates missing locations by name. There is no resolver on our side to
  share.

The probe also showed that `move_item` can do the same damage today: a
location's assetId resolves to the location. That is tracked in #19.

### Verified

Seven tests in `tests/test_create.py`. The five item-parent and error cases
fail on the old code. A live run with `ZZ ` entities created items by item
name, path and assetId, and checked that a location still wins over an item
with the same full path. All test entities were deleted.

---

## 2026-10-25 — Read an identifier as an assetId only in `000-012` form (#14)

### Why

Homebox's `ParseAssetID` strips `-` and runs `Atoi`, so `12`, `1-2` and
`000-012` all mean asset `000-012`. Every resolver tried `/assets` first. An
item named or aliased `12` was therefore unreachable, and a write to it went
to whichever entity held asset `000-012`. On the production instance that
entity is a location ("West wall"). #7 fixed this for `move_item`
destinations only.

### What changed

`_asset_lookup` returns `None` without calling Homebox unless the
identifier fully matches `\d{3}-\d{3,}`. `_resolve_exact`, `_resolve_fuzzy`
and `_find_destination` all go through it, so the rule is in one place.

### Alternatives rejected

- **Keep the loose lookup, but prefer a name or alias match over it.** That
  costs a keyword search, and often a full alias scan, on every assetId
  call. It also leaves `12` meaning two things.
- **Fix only the write resolver.** A read of `12` would then show a
  different entity from the one a write to `12` changes.

### Checked first

No skill or doc passes a short-form assetId. The skills use assetIds from
server responses, which are always in `000-xxx` form. Every `item_id` alias
on the production instance is a slug, never a number. So nothing in use
depended on the loose form.

### Verified

Three new tests in `tests/test_resolve.py` fail on the old code and pass on
the new. A live run created a `ZZ ` item with `item_id` `12`. Both resolvers
returned that item, and `000-012` still returned West wall. `move_item("12",
…)` moved the `ZZ ` item, and West wall was unchanged.

---

## 2026-10-25 — `move_item` into an item: locations first (#6, #7)

### Why

Homebox 0.26 made items and locations both entities, so an item can be the
parent of another item (a lens in a camera bag). `move_item` looked up its
destination only as a location. PR #7 (by @wmorland) adds item destinations.

### What changed

`_find_destination` resolves `location` in this order:

1. **An assetId in the strict `000-012` form** goes to that entity.
2. **A location** by name or path, exactly as before. If any location
   matches, no items are looked up.
3. **Only if no location matches, an item** by exact name, narrowed by a
   path. Item ancestors count as path segments (`Camera Bag/Lens Pouch`).

A move into the item itself, or into an item it contains, is refused. More
than one matching item is refused, and the error lists each assetId.

### Alternatives rejected

- **Match locations and items in one pass** (the first version of #7). A
  location and an item can have the same full path: the location
  `House/Office/Desk` and an item `Desk` in `House/Office`. Every ref then
  matches both and is refused. A location has no assetId to use instead, so
  nothing could be moved into that location again. One pass also made every
  move to a location do a keyword search plus a GET per result, which costs
  hundreds of calls on a common word like `Office`.
- **Refuse a location/item clash at the same depth.** For the same reason,
  this makes the location unreachable. With locations first, a bare name
  goes to the location as it always did, and the item is still reachable by
  its assetId.
- **Move anyway, but add a note naming the clashing item.** Needs a search
  on every move to a location. The assetId already covers the item case.
- **Accept any assetId form.** Homebox's `ParseAssetID` strips `-` and runs
  `Atoi`, so `12` means asset `000-012`. A loose form takes over numbered
  bins and shelves. Only the strict form goes to `/assets`.
- **Match item destinations by alias field.** The alias field is not
  indexed by keyword search, so this needs a scan of the whole inventory.
  A partial version let the description decide whether the alias matched.
  Destinations match by exact name only.

### Open

- The *item being moved* (and every write tool's `identifier`) still goes
  through `_asset_lookup` in any form, so `12` resolves to asset `000-012`.
  Tracked in #14.
- `create_item`, `import_csv` and `set_location` still accept only a
  location as the parent. A shared resolver could come later.

### Verified

Unit tests in `tests/test_move.py`. A live run against a production
instance used throwaway `ZZ ` entities. It passed 12 checks, including a
bin named `12` while asset `000-012` exists, and the `Desk` same-path case.
All test entities were deleted, and each returned 404 afterwards.

---

## 2026-10-21 — SHA-pin every action; checkout v7, setup-uv v10

### Why

Dependabot opened #8 (setup-uv 5→7) and #9 (checkout 4→7). setup-uv was
already at v10.3.0, but Dependabot stopped at v7. Since v8, setup-uv publishes
no floating `@v8`-style major tags, as a supply-chain measure after the
tj-actions compromise. `ci.yml` referenced `@v5`, a floating tag, so v7 was
the newest version Dependabot could offer in that form.

### What changed

- `ci.yml` now pins actions by commit SHA with a `# vX.Y.Z` comment, the same
  as `publish.yml`. Every action in the repo is now SHA-pinned.
- checkout 4.4.0 → 7.0.1 and setup-uv 5.4.2 → 10.3.0 in both workflows. Each
  SHA was checked against its upstream tag before pinning.
- This replaces #8 and #9.

### Breaking changes checked

None apply here. checkout: node24 runtime (fine on GitHub-hosted runners),
credentials stored in a separate file (no step pushes), fork checkouts
blocked for `pull_request_target`/`workflow_run` (no workflow checks out
under those events). setup-uv: no auto-activated venv (`uv run --with` needs
none), `server-url` and the old manifest format removed (not used), cache
pruning off by default (a little more cache storage), and no automatic cache
on `release`, `pull_request_target` or `workflow_run` (these workflows run on
`push` and `pull_request` only).

### Side effect

Dependabot still proposes action updates, now as SHA changes. They never
auto-merge (auto-merge covers `uv` only), so each one gets a review. The SHA
pin removes the risk of a moved tag.

---

## 2026-10-21 — Raise the Python floor to 3.11 for Pillow 13 (v1.2.0)

### Why

Nine Pillow advisories were open (Dependabot alerts #19–#27), one critical:
a heap overflow in `ImagingJpegDecode`. All of them are fixed only in Pillow
13.0.0. Dependabot could not open a fix PR (`security_update_not_possible`,
latest resolvable 12.3.0). The cause was `requires-python = ">=3.10"`: Pillow
13 requires Python 3.11, so the resolver had to keep 12.x for 3.10.

The server decodes photos that users supply (`_heic_to_jpeg`). Malformed
image input is exactly what these advisories cover, so the risk is real here,
not theoretical.

### What changed

- `requires-python` is `>=3.11` and the minimum Pillow is `>=13`, in all five
  places that declare them: `pyproject.toml` and the PEP 723 headers in
  `homebox_mcp.py`, `server.py`, `heic2jpg.py` and
  `annotate_location_photos.py`.
- The CI matrix tests 3.11 and 3.13. Ruff targets `py311`.
- The `main: require CI` ruleset names the required test checks by their
  Python version, so it was updated from `test (3.10, …)` to
  `test (3.11, …)`. Without that, every PR waits forever on checks that no
  longer run.

### Alternatives rejected

- **Keep 3.10 with an environment marker** (`pillow>=13; python_version>="3.11"`)
  — 3.10 users would still install a vulnerable Pillow, and Python 3.10 is
  end-of-life this month. It keeps support for a dead interpreter at the cost
  of shipping known-vulnerable decoding.
- **Upper-bound Pillow (`<14`)** — not done. A cap on Pillow is what blocks
  the next security fix. The mcp cap exists because mcp breaks its API across
  majors. Pillow's API surface used here (`Image.open`, `convert`, `save`) is
  stable.

---

## 2026-10-11 — Auto-merge Dependabot patch and minor updates

### Why

Two Dependabot security PRs (#3 anyio, #4 pyjwt) sat open for 23 and 9 days
with 16 alerts behind them, two of them critical. Both changed only `uv.lock`
and both had green CI the whole time. The review they waited for added nothing
the CI run had not already checked. A human queue is the wrong gate for that
kind of change.

### What changed

- `.github/workflows/dependabot-auto-merge.yml` arms GitHub's native
  auto-merge on Dependabot `uv` PRs whose `update-type` is semver patch or
  minor. It does not merge anything itself.
- A repository ruleset on `main` requires the five CI checks (`lint` and the
  four `test (...)` jobs). That is what holds an armed PR until CI passes.
  Without it, `--auto` has nothing to wait for and merges at once.
- `.github/dependabot.yml` adds weekly version updates for `uv` and
  `github-actions`, with patch and minor grouped into one PR per ecosystem.
  Before this, only security updates existed, so updates arrived only after
  an alert had already fired.
- `publish.yml` actions are pinned by commit SHA instead of tag.

### Choices worth knowing

**Majors are never auto-merged.** The mcp 1.x → 2.x break (#1, #2) is the
reason: a major bump can need real work, not a click.

**GitHub Actions bumps are never auto-merged, only `uv`.** The same actions
run in `publish.yml`, which holds `id-token: write`: the PyPI trusted-publishing
credential. A compromised action release that auto-merged would run with the
power to publish homebox-mcp at the next tag. That is a path to users, so it
gets a human. The `tj-actions/changed-files` compromise (March 2025) is the
pattern: a trusted action's tags were moved to malicious code.

**`publish.yml` actions are pinned by SHA.** A tag is mutable, so `@v4` runs
whatever its owner points it at, with or without Dependabot. A SHA cannot
move. Dependabot proposes the pin updates, and per the rule above they are
reviewed by hand. `ci.yml` stays tag-pinned: its jobs hold only a read token.

**Allowlist, not "anything but major".** `fetch-metadata` can return an empty
`update-type`. An allowlist makes that case wait for a human instead of
merging.

**`pull_request_target`, not `pull_request`.** Dependabot-triggered
`pull_request` runs get a read-only token, which cannot enable auto-merge.
`pull_request_target` runs with a write token in the base-repo context. That
is only safe because the job never checks out or runs PR code. The workflow
comment says so, so a later edit does not add a checkout step by accident.
The job checks the PR author (`pull_request.user.login`), not `github.actor`,
which is whoever caused the latest event. It also requires the PR head to be
in this repo, since `pull_request_target` fires for fork PRs too.

**`fetch-metadata` is pinned by SHA**, unlike the tag-pinned actions in
`ci.yml`, because this job holds a write token. The `github-actions` ecosystem
keeps the pin current.

**A 3-day cooldown on version updates.** A new release must age three days
before Dependabot proposes it. Compromised or broken releases are usually
yanked within that window. Security updates ignore the cooldown, which is the
right way round.

**The ruleset has an admin bypass.** Direct pushes to `main` are the normal
workflow here and stay possible. The required checks gate PRs, not the
maintainer.

### Accepted risk

A malicious Python patch release that survives the cooldown and passes CI
would merge on its own. The blast radius is CI and the dev environment, not
users: `uv.lock` is not in the published wheel, and `publish.yml` runs only on
`v*` tags, with SHA-pinned actions that only change after review. A release
still needs a human to tag it.

### Side effect

A merge done with `GITHUB_TOKEN` does not trigger new workflow runs, so an
auto-merged PR produces no `push` CI run on `main`. CI already ran on the PR,
so nothing goes unchecked.

---

## 2026-09-15 — Migrate to mcp 2.x, require it outright (1.1.0)

Closes the follow-up opened by the 1.0.1 pin below.

### What the migration actually cost

Three lines in `homebox_mcp.py`: the `FastMCP` import, the `ToolError` import,
and the constructor. `ToolAnnotations` never moved. `@mcp.tool(annotations=…)`
and `mcp.run()` kept their signatures. The rest was test-side renaming, because
2.x made the pydantic models snake_case: `Tool.inputSchema` → `input_schema`,
`annotations.destructiveHint` → `destructive_hint`. The camelCase **wire**
aliases are unchanged, so nothing a client sees moved.

### Measured before deciding, not after

The issue's stated risk was that 2.x might generate different JSON Schema and
blow the ~7.5k-token tool-surface budget that the 2026-07-04 entry below spent
real effort on. That was checked rather than assumed: every registered tool was
dumped by wire alias under mcp 1.x, 2.0.0 and 2.2.0 and diffed.

All three are **byte-for-byte identical** — 39 tools, 32,485 characters, 70
`anyOf` nodes, 188 `title` keys. The budget did not move, so it did not
constrain the decision.

### Why require `>=2,<3` instead of supporting both

Supporting both majors would have been cheap in code — every API this server
touches is compatible, so a five-line `try/except ImportError` shim would have
done it. It was still rejected.

A compat shim that CI does not exercise on both sides is not compatibility, it
is an untested branch on the most load-bearing import in the module. Testing
both sides doubles the matrix to keep working an install path that barely
exists: `uvx` and `pipx` build isolated environments, so the only person helped
is someone vendoring this server into an environment already pinned to `mcp<2`.
That is a narrow enough case to answer with "pin homebox-mcp 1.0.1".

### A behavior change worth keeping

Under 1.x an unhandled exception reached the client with its message intact;
2.x masks it as `UnexpectedToolError`. Deliberate `ToolError` messages — the
Homebox status code and response body that `_tool_errors` raises, which the
2026-07-03 entry calls out as a property worth protecting — still arrive
verbatim. So the legible errors survive and the accidental disclosures stop.

### Two pins added, same reasoning as #1

`MCPServer` accepts a `version`, so `__version__` is now reported in the
`initialize` handshake. A user reporting "the server is broken" hands over the
exact release without being asked.

CI gained an mcp axis (declared floor 2.0.0 and newest allowed) plus an
assertion on the resolved major, so mcp 3.x lands as a red build rather than a
user's crash. Ruff got the same treatment for the same reason: the version was
unpinned and the rule set implicit, so ruff 0.16 widening its defaults turned
lint red with 111 findings in code nobody had touched. The rule set is now
explicit in `pyproject.toml` and the version pinned in the workflow. The
underlying lesson from #1 generalizes past `mcp` — **an unpinned input with an
implicit contract will eventually change on someone else's schedule.**

---

## 2026-09-15 — Pin `mcp<2` rather than migrate (1.0.1)

### What broke

Issue [#1](https://github.com/dgahagan/homebox-mcp/issues/1): `uvx
homebox-mcp` crashed for every new user. 1.0.0 shipped `mcp>=1.10` with no
upper bound, `mcp` 2.0.0 landed after that release, and 2.x removed
`mcp.server.fastmcp` — FastMCP is now `mcp.server.mcpserver.MCPServer`.
`homebox_mcp.py` imports `FastMCP` and `ToolError` from the old path, so the
process died at import, before any Homebox request. Clients just reported the
server as unavailable, which made it look like a config or auth problem.

### The decision

Ship the one-line pin as a patch release, not a 2.x migration.

- The break is total and affects every fresh install, so time-to-fix
  dominates. A pin is verifiable in minutes; a migration is not.
- The 2.x API changed more than the class name (tool registration, error
  types, context handling), so migrating touches all 39 tools and the test
  suite — that is a feature release with its own review, not a hotfix.
- `mcp` 1.x still works and is still resolvable, so the pin costs users
  nothing today beyond a slightly older transitive dependency.

### Why an upper bound is now permanent policy here

An unbounded major-version range on the one dependency that defines the
server's entire API surface is a latent break that fires on *someone else's*
release schedule, with no signal on our side. Every place the dependency set
appears — `pyproject.toml` and the PEP 723 headers in both `homebox_mcp.py`
and `server.py` — carries the bound, and all three must move together.

### Follow-up

Migration to the mcp 2.x API is tracked as its own issue. When it lands, the
bound moves to `>=2,<3` rather than being removed.

---

## 2026-07-04 — Context & tool-surface optimization (pre-1.0.0)

### Why now

An audit against current MCP best practices (tool consolidation, schema/token
cost, response efficiency) before tagging 1.0.0 — the last moment tool
removals are cheap, since 1.0.0 freezes the public surface.

### Measured baseline

42 tools ≈ **8,300 tokens** of schema+description context for clients that
eager-load MCP tools (Claude Desktop and most others). Claude Code defers MCP
schemas and loads them on demand, so it pays ~0 — the optimization is for the
rest of the ecosystem. Breakdown: ~3.2k descriptions, ~3.9k input schemas
(FastMCP's `Optional` → `anyOf[X, null]` + auto titles are inherently
verbose), ~0.2k output schemas.

### Changes (42 → 39 tools, ≈ 7,500 tokens)

| Change | Reasoning |
|---|---|
| **Removed `set_location_manifest`** | Strict subset of `set_location(description=…)`. Two tools for one write forces the model to choose between near-identical options — the classic overlap smell. |
| **Removed `attach_location_photo`** | Subset of `attach_document` (location fallback + `doc_type="photo"` + `primary=True`). The wayfinding-photo use case moved into `attach_document`'s docstring. |
| **Merged `set_primary_photos` + `create_thumbnails` → `finalize_photos`** | Always called as a pair, in that order; a tool boundary between them only created a way to forget the second call. |
| **`Literal` enums on choice params** (`mode`, `tags_mode`, `status`, `by`, `kind`) | Plain `str` params documented valid values in prose only; `Literal` puts real enums in the JSON schema so bad values are rejected before the call instead of erroring after. |
| **Null-stripping in responses** (`_compact`) | `get_item`/summaries returned every null field (`"soldTo": null, …`). Absence reads the same as null to a model; a sparse item dropped from 17 keys to 4. Compounds in recursive listings. |
| **Caps on unbounded outputs** | `location_contents(recursive=True)` gained `max_items=500` and `list_custom_fields(field=…)` gained `limit=200`, both with explicit `truncated` markers — a 1,000-item instance must not be able to blow out the caller's context silently. `field_index` deliberately stays uncapped: it exists for dedupe, and a truncated dedupe index is worse than a big one (documented in its docstring instead). |
| **Docstring dedupe** | "preserved via a full-body PUT (the 0.26 PUT-clears gotcha)" appeared in ~7 tool descriptions. The full explanation lives once (in `set_item` and the README gotchas); the others say "other fields are preserved." Tool descriptions are paid for in every eager-loading conversation. |

### Considered and deferred

- **Folding `set_warranty` / `set_identity` / `mark_sold` into `set_item`** —
  would drop 3 more tools (~750 tokens) and remove "which editor?" ambiguity,
  but `set_item` would grow to ~20 params (its own schema bloat + mis-call
  risk), and it breaks the `enrich-inventory` skill's `set_warranty` calls.
  The current split is semantically clean; revisit only if users report
  confusion.
- **Merging the four `delete_*` tools into one mode-switched tool** — rejected.
  Separate tools keep per-target `destructiveHint` annotations and distinct
  confirm semantics; collapsing them weakens the safety story for no
  meaningful token win.
- **Merging `qrcode` into `generate_label`** — kept separate; `qrcode` encodes
  arbitrary data (deep links), which is a different contract than entity
  labels. Marginal either way.
- **MCP resources/prompts** (e.g. location tree as a resource) — optional
  spec surface with little payoff for a tool-driven server; skipped.
- **Input-schema slimming** — the remaining ~3.7k tokens of input schema are
  mostly FastMCP's `anyOf`-nullable pattern and auto-generated `title` keys;
  not worth hand-hacking generated schemas to fix.

### What the audit confirmed was already right

Tool annotations on everything, confirm-gated deletes, exact-vs-fuzzy
identifier split, legible API errors, and files-not-payloads for CSV export
and attachment downloads.

---

## 2026-07-03 — v0.9 design decisions (summary; details in archive/REVIEW.md and archive/PLAN.md)

- **Single codebase, no personal fork** — personal conventions live in env
  config (`HOMEBOX_ALIAS_FIELD`, `HOMEBOX_LABEL_DIR`) and the caller's skills,
  not in server code, so the public repo and personal instance can't drift.
- **Generic `fields: dict` over named personal params** — custom-field typing
  by JSON value type; the item_id slug scheme became an optional convention.
- **Exact-match resolution for writes, fuzzy for reads** — a typo must not
  mutate the wrong item; ambiguity errors list candidates instead of guessing.
- **Confirm-gated deletes** (`confirm` = exact target name) + MCP
  `destructiveHint`.
- **`server.py` shim after the `homebox_mcp.py` rename** — keeps pre-rename
  MCP registrations working.
- **0.9.x for public shakeout** — 1.0.0 after the surface has had real users.
