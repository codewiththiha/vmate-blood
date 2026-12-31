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
