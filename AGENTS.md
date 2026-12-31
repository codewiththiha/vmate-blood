This is a Blood package (`package.blood` + `.blood` files).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).

## Project notes (vmate-blood)
- Language: Blood v0.0.28 (pre-alpha, no back-compat guarantees). Package name `vmate_blood`, entry `vmate_blood.main`.
- Before writing any reusable helper: `blood pkg search <kw>` and `blood map --sig 'std.*<kw>*'`; do not guess std signatures.
- Naming: no stutter (`csv.parse` not `csv.parse_csv`); types `Error`/`Options`/`Config`; methods `as_`/`to_`/`into_`/`from_*`.
- Ownership: bare args borrow, `mut` is exclusive, `move` transfers ownership (written at call sites). No GC; `str`/`Vec<T>` are 24B inline; `Shared<T>`/`Channel<T>` for sharing.
- Security (see anomalyco/blood SECURITY.md): crypto/TLS is unaudited; never put production secrets in this repo or in untrusted `.blood/` caches; ownership checker has known gaps — prefer explicit `move`/`mut` at call sites.
- GUI (planned): `pkg/ui` native GPU windows (`ui.app.run`, `ui.View<Msg>`, `ui.Cmd`, `v.*` widgets), `pkg/tui` for terminal, `ui.web` for browser. Tests via `ui.FakeShell` / `ui.Window.headless`.
- CI is remote-only, defined on branch `gitlab-ci` (`.gitlab-ci.yml@codewiththiha/vmate-blood:gitlab-ci`, the branch's only file). The project `ci_config_path` points there, so do not commit a `.gitlab-ci.yml` stub to `main` or feature branches. Jobs target the assigned Mac runner only: `tags: [macos]` (thiha-2.local, darwin/arm64).
- Visual verification: none during the CLI port (no screenshot job). Headless screenshots via `blood-browser` belong to the later GUI phase; artifacts would be uploaded by CI, never committed. Treat the Mac runner as the console — no local Blood builds.

## Port status (2026-12-31)
- The vmate-cli 1.2.4 CLI port is complete: `src/main.blood` dispatches to `src/cli/commands/*` over `src/core/*`. The Rust `ui/*` modules are deferred to the GUI phase (console fallbacks in `src/cli/commands/connect.blood` / `all.blood`, plain table in `recent`).
- Service wiring laws learned the hard way: a layer's `needs` must be met by sibling layers in the same `provide { ... }` or by the enclosing `needs` (defaults do not count inside a block); the entry root cannot build a default layer that has `let`/`defer` steps or parameters from `needs` (e.g. `VpnTester.Live`) — `provide` it in `main` instead.
- `cli.parse` / `cli.parse_versioned` are pure: they never read the environment. Env fallbacks (`VMATE_DB`, `VMATE_OPENVPN_BIN`, `IPINFO_TOKEN`) are applied in `src/cli/settings.blood::from_cli`, not by the parser.
- `package.lock` is generated: after dependency edits run `blood pkg update` on the Mac runner and commit the result; hand-edited lock entries fail with a generic pins/caps/FFI rejection. Direct `Dep` edges need a `ref` pin in the lock and must not also appear in `grants`.
- Comment style gate (`scripts/check_style.py comments`, runs in CI): `///` file headers of 4+ lines, item docs attached directly above items, single-line `//` runs only.
