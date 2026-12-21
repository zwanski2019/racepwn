# Changelog

All notable changes to racepwn. Dates are from the git history.

## Unreleased

### Added
- `pyproject.toml`: install with `pipx install git+https://github.com/zwanski2019/racepwn` and run `racepwn` (dependency: `h2>=4,<5`).
- `examples/race-lab`: a local, deliberately racy HTTP/2 endpoint to try the tool safely.
- Terminal demo (`assets/demo.svg`) recorded against that lab.
- CI smoke test (compile, syntax lint, `racepwn --help` on Python 3.9, 3.11, 3.13).
- CONTRIBUTING.md, SECURITY.md, issue and PR templates.

### Changed
- README restructured: install, usage with flag table, how it works, reading results.

## 2026-12-17
- README: qualified race and timing interpretations; community onboarding notes (#1).

## 2026-12-14
- Added the MIT license.

## 2026-05-22
- First public version: single-file HTTP/2 single-packet race harness (`racepwn.py`) with last-byte synchronization, response distribution table, arrival-window metrics and JSON report.
