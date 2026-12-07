_Generated from `.praxora/decisions.jsonl` by `tracking/decisions`; never edited by hand._

# Decisions

Every decision of the project, one record each, from `.praxora/decisions.jsonl`.
Open questions come first, by id; the decided ones follow, newest first.

## Open

| Id | Question | Options | Recommended | Due | Links |
|---|---|---|---|---|---|
| D-002 | Does the server check the Host and Origin headers? | yes; no | yes: It refuses a page served from another origin. | v0.5 | phase v0.5 |
| D-003 | Where does the run monitor listen? | 127.0.0.1:8420; a free port | — | v0.4 | — |

## Decided

| Id | Date | Question | Chosen | By | Rationale | Links |
|---|---|---|---|---|---|---|
| D-006 | 2026-12-05 | How does /ship-phase run the issues? | sequential | owner | Every step is followed; the owner chose it. | — |
| D-005 | 2026-12-05 | How does /ship-phase run the issues? | parallel waves; superseded by D-006 | owner | Forks save time. | commit 2133d09 |
| D-004 | 2026-12-05 | How long are runs kept? | until deleted | agent | A run is small and the owner deletes it. | issue PRAX-012 |
| D-001 | 2026-12-04 | Which language is the server written in? | Python | owner | The Agent SDK is Python \| the tests run on pytest. | [ARCHITECTURE.md](ARCHITECTURE.md) |
