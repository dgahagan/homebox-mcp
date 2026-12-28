# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning: [SemVer](https://semver.org/).

## [Unreleased]

### Added
- `attach_document(as_link=True)` stores an http(s) URL as a link
  attachment, the way Homebox's "add link" does, instead of downloading the
  file and uploading a copy. Opening the attachment in Homebox goes to the
  URL. A link can't be the primary image.

### Changed
- `create_item`, `set_item`, `set_location`, and `set_fields` now store
  `fields` values as text by default (a number is stringified, e.g. `54.0`
  becomes `"54.0"`; a boolean becomes `"true"`/`"false"`), instead of
  picking the custom-field type from the value's JSON type. Homebox's web
  UI only shows and edits a custom field's text value, so a field written
  as a real number or boolean round-tripped through the API but showed
  blank on the item page and couldn't be edited there. A field written
  with a number/bool value now reads back as a string.
  `set_fields(identifier, fields, typed=True)` keeps the old typed-by-JSON
  behavior for anyone who wants a real number/boolean field (and accepts
  it staying blank/uneditable in the web UI).

### Fixed
- `get_attachment` returns a link attachment's `url`. It failed with
  "Homebox API error 302", because Homebox answers a link with a redirect.

## [1.5.1] - 2026-11-10

### Fixed
- An archived item can be found by name or alias field. Homebox hides
  archived items from a listing, so `set_item("Old drill", archived=False)`
  found nothing and only the assetId worked. An active item still wins: an
  archived item is used only when no active item matches.
- `delete_location` counts archived items as contents. A location that held
  only archived items looked empty and was deleted without
  `confirm_nonempty=True`, which orphaned them.
- `field_index` includes archived items, so a dedupe before a bulk import
  sees their values.

## [1.5.0] - 2026-11-10

### Added
- `search_items(location=…)` restricts a search to a location and its
  sub-locations. It composes with `query` and `tags`.
- `search_items(include_archived=True)` includes archived items, which
  Homebox hides by default. They carry `archived: true`.
- `SECURITY.md`, issue forms and a pull request template.
- The README and `SECURITY.md` say how to verify a release's provenance
  attestation. Every release since 0.9.0 has one.
- Python 3.14 in the CI matrix.

### Fixed
- `get_item` returns `description`, `insured`, `archived` and
  `warrantyDetails` ([#25](https://github.com/dgahagan/homebox-mcp/pull/25),
  thanks @LoPromise), and the sold fields `soldDate`, `soldTo`, `soldPrice`
  and `soldNotes`. The write tools could set all of them, but no read tool
  returned them.
- The test setup no longer lets a developer's `.env` supply
  `HOMEBOX_LABEL_DIR`, which made label tests write outside the repository.

### Changed
- Every tool now has at least one test (148 tests, up from 78), run against
  an in-memory Homebox whose PUT clears omitted fields as the real one does.
- `docs/PLAN.md` and `docs/REVIEW.md` moved to `docs/archive/`. Both are
  complete.
- The PyPI classifier is `Development Status :: 5 - Production/Stable`.

## [1.4.0] - 2026-10-25

### Changed
- `create_item(location=…)` can create an item **inside another item**
  ([#18](https://github.com/dgahagan/homebox-mcp/issues/18)). `location`
  resolves exactly as `move_item`'s destination does: a strict assetId, then
  a location by name or path (as before), then an item by exact name or
  path. `set_location` and `create_location` still accept only a location as
  the parent: Homebox drops a location placed under an item from the
  location tree.

### Fixed
- `move_item` refuses a location
  ([#19](https://github.com/dgahagan/homebox-mcp/issues/19)). A location's
  assetId resolved to the location, so `move_item` could move it under an
  item. Homebox then drops it from the location tree, and it can no longer be
  found by name. Use `set_location(parent=…)` to move a location.

## [1.3.0] - 2026-10-25

### Changed
- `move_item` can move an item **into another item** (e.g. a lens into a
  camera bag) ([#6](https://github.com/dgahagan/homebox-mcp/issues/6)).
  Homebox 0.26 lets any entity be a parent. `location` still resolves to a
  location first, exactly as before; only when no location matches is it
  matched against items by exact name, narrowed by a path such as
  `Office/Camera Bag`. An item can also be given by its assetId in the
  `000-012` form. Items are not matched by alias field or description. A
  name that matches more than one item is refused, as is moving an item into
  itself or into an item it contains.

### Fixed
- An identifier is read as an assetId only in the full `000-012` form
  ([#14](https://github.com/dgahagan/homebox-mcp/issues/14)). Homebox reads
  `12` and `1-2` as asset `000-012` too, so an item named or aliased `12`
  could not be reached, and a write to it went to whatever entity had asset
  `000-012` — on one real instance, a location. This applies to every tool
  that takes an `identifier`.

## [1.2.0] - 2026-10-21

### Security
- Requires **Pillow 13** (`pillow>=13`). Pillow 12.x has nine open advisories
  fixed only in 13.0.0, one critical (heap overflow in `ImagingJpegDecode`).
  The server decodes user-supplied photos (HEIC conversion), so this is a
  real attack surface. The companion scripts `heic2jpg.py` and
  `annotate_location_photos.py` get the same bump.

### Changed (BREAKING for Python 3.10)
- The minimum Python is now **3.11** (`requires-python = ">=3.11"`). Pillow 13
  dropped Python 3.10, and Python 3.10 reaches end-of-life in October 2026.
  On Python 3.10, stay on `homebox-mcp==1.1.0`. `uvx` picks a suitable
  interpreter itself, so most installs need no action.
- No change to the tool surface.

## [1.1.0] - 2026-09-15

### Changed (BREAKING for environments pinned to mcp 1.x)
- Migrated to the **mcp 2.x SDK**; the requirement is now `mcp>=2,<3`
  ([#2](https://github.com/dgahagan/homebox-mcp/issues/2)). `FastMCP` became
  `MCPServer` (`mcp.server.mcpserver`) and `ToolError` moved to
  `mcp.server.mcpserver.exceptions`. `uvx`/`pipx` installs are isolated and
  need no action; only an environment already pinned to `mcp<2` is affected.
- **No client-visible change to the tool surface.** All 39 tools emit
  byte-identical wire schemas under mcp 1.x, 2.0.0 and 2.2.0 — same tool
  count, same descriptions, same `inputSchema`/`outputSchema`, same
  annotations. The ~7.5k-token schema budget from 1.0.0 is unchanged.

### Added
- The server now reports its version in the MCP `initialize` handshake
  (`homebox 1.1.0`), so a client can name the exact release in a bug report.
- CI runs the suite against both the declared mcp floor (2.0.0) and the
  newest allowed release, and asserts the resolved major — a future mcp 3.x
  shows up as a red build instead of a user's broken install.

### Fixed
- Unexpected exceptions no longer leak their message to MCP clients. Under
  mcp 1.x an unhandled error was surfaced verbatim; 2.x masks it as
  `UnexpectedToolError`. Deliberate `ToolError` messages — the Homebox status
  code and response body raised by `_tool_errors` — still reach the client
  unchanged.
- `ruff` is pinned in CI and the lint rule set is now declared explicitly in
  `pyproject.toml`. Lint had gone red with 111 findings in unchanged code
  after ruff 0.16 widened its defaults.

## [1.0.1] - 2026-09-15

### Fixed
- Pin `mcp>=1.10,<2`. The 1.0.0 release left the dependency unbounded, so
  `uvx homebox-mcp` resolved `mcp` 2.x, where `mcp.server.fastmcp` no longer
  exists (FastMCP was renamed `MCPServer`). The server died at import with
  `ModuleNotFoundError: No module named 'mcp.server.fastmcp'` before reaching
  the Homebox API, and MCP clients reported it as unavailable
  ([#1](https://github.com/dgahagan/homebox-mcp/issues/1)). Migration to the
  mcp 2.x API is tracked separately.

### Security
- Bump `cryptography` 49.0.0 → 50.0.1 in `uv.lock` (GHSA-g6cj-pr64-35w5, a
  Bleichenbacher oracle in PKCS#7 `EnvelopedData` decryption). Development and
  CI only — `cryptography` is a transitive dependency via `mcp` → `pyjwt`, the
  lockfile is not used by `uvx`/`pip` installs, and no code path here decrypts
  PKCS#7.

## [1.0.0] - 2026-07-05

### Changed (BREAKING) — context/tool-surface optimization (see docs/DECISIONS.md)
- Removed `set_location_manifest` (use `set_location(description=…)`) and
  `attach_location_photo` (use `attach_document(…, doc_type="photo",
  primary=True)` with a location name).
- Merged `set_primary_photos` + `create_thumbnails` into `finalize_photos()`.
- `list_custom_fields(field=…)` now returns `{total, values}` capped by
  `limit` (default 200) with a `truncated` marker.

### Changed
- Choice params (`mode`, `tags_mode`, `status`, `by`, `kind`) are typed as
  enums in the tool schemas — invalid values are rejected before the call.
- Responses omit null fields (a sparse `get_item` drops from 17 keys to 4);
  `location_contents(recursive=True)` caps at `max_items` (default 500) with
  an explicit truncation marker.
- Tool descriptions deduplicated (~10% smaller schema surface for
  eager-loading MCP clients: 42 tools/~8.3k tokens → 39 tools/~7.5k).

### Added
- Maintenance log: `log_maintenance`, `list_maintenance` (per-item or
  inventory-wide, scheduled/completed/both), `set_maintenance` (e.g. mark a
  scheduled entry completed), `delete_maintenance` (confirm-gated).
- Reporting: `inventory_stats` (totals / by-location / by-tag /
  purchase-price-over-time), `export_csv` (full-inventory CSV backup),
  `list_custom_fields` (discover field names and values in use).
- Sold lifecycle: `mark_sold` (price/buyer/date/notes, `clear=True` to
  un-sell).
- `duplicate_item` (copies custom fields by default; attachments/maintenance
  opt-in; documented alias-field dedupe caveat).

## [0.9.1] - 2026-07-03

### Added
- `server.json` + `mcp-name` marker in the README for the official MCP
  registry listing (registry ownership validation reads the PyPI README).

## [0.9.0] - 2026-07-03

### Changed (BREAKING)
- `create_item`: personal named params (`item_id`, `category`, `dossier`,
  `resale_value`, `value_asof`, `value_source`) replaced by a generic
  `fields: dict` — each value's JSON type picks the custom-field type
  (string → text, number → number [integer-coerced], boolean → boolean).
- `set_value` replaced by generic `set_fields(identifier, fields)` (same typed
  mapping, upsert semantics).
- `existing_item_ids()` replaced by `field_index(field_name?)` — a
  `{field_value: assetId}` index over any custom field, defaulting to
  `$HOMEBOX_ALIAS_FIELD`.
- Write tools (`set_warranty`, `set_fields`, `set_identity`, `set_tags`,
  `attach_document`) now require an exact identifier (assetId, alias field, or
  name); fuzzy matches are refused and multiple exact matches error with the
  candidates listed, so a typo can no longer mutate the wrong item. Read tools
  (`get_item`, `generate_label`) keep the fuzzy fallback.
- `set_location`'s `fields` values are typed by JSON type (was text-only).

### Added
- `move_item(identifier, location)` — move an item via partial PATCH.
- `set_item(...)` — general item editor (rename, description, notes, quantity,
  purchase info, insured/archived, custom fields); quantity-only edits use
  PATCH.
- Confirm-gated delete tools: `delete_item`, `delete_location` (refuses
  non-empty unless `confirm_nonempty=True`; sub-locations cascade, items are
  orphaned), `delete_tag`, `delete_attachment` — `confirm` must equal the
  target's exact name; all carry the MCP `destructiveHint` annotation.
- Attachment management: `list_attachments` (ids/types/titles),
  `get_attachment` (download to a local path), `rename_attachment`
  (title/type/primary).
- `search_items` accepts `tags` (tag names) and/or `query`.
- MCP tool annotations (`readOnlyHint`/`idempotentHint`/`destructiveHint`) on
  all tools.
- `HOMEBOX_ALIAS_FIELD` env var: name one custom field as a stable item
  identifier (items resolve by it; summaries surface it). Previously the
  `item_id` field name was hard-coded.
- `HOMEBOX_LABEL_DIR` env var: where `generate_label`/`qrcode` save output
  (default: current directory; previously a hard-coded personal path).
- `warranties_expiring`: `after` bound (defaults to today, so already-expired
  warranties are excluded by default) and `lifetime=True` to list
  lifetime-warranty items.
- Locations can be referenced by `/`-separated path (e.g. `Garage/Shelf 1`)
  everywhere a location name is accepted; ambiguous bare names now error with
  the matching paths listed instead of silently using the first match.
- Version guard: tools fail with a clear message against pre-0.26 Homebox.
- `__version__` on the server module.
- This changelog.
- Packaging: `pyproject.toml` (PyPI name `homebox-mcp`, console script
  `homebox-mcp`); the module renamed `server.py` → `homebox_mcp.py` with a
  `server.py` compatibility shim so existing MCP registrations keep working.
- Test suite (pytest + respx, fully mocked) and GitHub Actions CI
  (tests on Python 3.10/3.13, ruff) + PyPI trusted-publishing workflow.
- README overhauled for public release; CONTRIBUTING.md added.

### Fixed
- `location_contents` never listed sub-locations on Homebox 0.26.2:
  `GET /entities` returns non-location entities only, so location children
  were invisible to `parentIds` queries (latent upstream-behavior bug).
  Sub-locations now come from the entity tree; `delete_location`'s emptiness
  check counts both kinds.
- `location_contents(recursive=True)` now finds items nested inside items
  (0.26 unified entities — e.g. lenses inside a camera bag).
- `set_tags` uses partial PATCH instead of the GET→preserve→PUT cycle.
- Pagination: entity listings over one page (200 entities) were silently
  truncated, breaking search/dedupe/warranty sweeps on large inventories.
- API failures now surface as legible tool errors (HTTP status + Homebox's
  response body) instead of raw tracebacks.
- `create_item` date args are RFC3339-normalized like `set_warranty`'s.
- `create_location` duplicate check is per-parent, so the same tote/shelf name
  can exist under different parents.

### Changed
- Default branch renamed `master` → `main`.
- `.env.example` documents all supported environment variables.

[Unreleased]: https://github.com/dgahagan/homebox-mcp/compare/v1.5.1...HEAD
[1.5.1]: https://github.com/dgahagan/homebox-mcp/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/dgahagan/homebox-mcp/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/dgahagan/homebox-mcp/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/dgahagan/homebox-mcp/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/dgahagan/homebox-mcp/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/dgahagan/homebox-mcp/compare/v1.0.1...v1.1.0
[1.0.1]: https://github.com/dgahagan/homebox-mcp/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/dgahagan/homebox-mcp/compare/v0.9.1...v1.0.0
[0.9.1]: https://github.com/dgahagan/homebox-mcp/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/dgahagan/homebox-mcp/releases/tag/v0.9.0
