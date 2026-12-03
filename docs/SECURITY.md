# Security and governance (Phase 0)

This page describes what the code enforces today. Anything not listed here is not enforced yet.

## Principle

A skill's content never grants permission. Instructions, `permissions` fields or any other text inside a skill are data. What an actor may do comes only from the runtime policy in `core/policy_engine/permissions.py` (`RUNTIME_POLICY`). The `agent_roles.permissions` column in the database is descriptive and is not read for authorization.

SKILL.md export (`engines/skill_compiler`) never writes the specification's experimental `allowed-tools` field, and the validator rejects files that contain it: a skill folder cannot carry tool permissions into or out of EVOLVEX.

## Actors

| Actor kind | Who | May do |
| --- | --- | --- |
| `agent` | One of the 14 seeded roles | Only what `RUNTIME_POLICY` lists for its role |
| `human` | A person | Everything except `skill.activate`; the only actor that can decide approvals |
| `approval_system` | The promotion step of the approval system | Only `staging -> active` |

Reserved permissions: `approval.decide`, `permission.change`, `purchase` and `external.publish` are human-only; `skill.activate` belongs to the approval system only. A policy that gives any agent role a reserved permission is refused at load time (`validate_policy`).

There is no authentication yet: the actor kind and name are taken from the request. This makes the rules visible and testable; it does not prove who is calling.

## Skill states

| From | Allowed to |
| --- | --- |
| discovered | researching, quarantined |
| researching | candidate, discovered, quarantined |
| candidate | testing, researching, quarantined |
| testing | staging, candidate, quarantined |
| staging | active (approval system only), testing, quarantined |
| active | deprecated, quarantined |
| deprecated | quarantined |
| quarantined | testing (human only) |

- A new skill version can only start as discovered, researching or candidate.
- Any actor except the approval system may quarantine a version.
- A deprecated version is never reactivated; a fix is a new version.

## Promotion to active

1. A promotion approval is requested for a version in `staging`.
2. A human approves or rejects it. Agents cannot decide, and nobody can decide their own request.
3. The approval system checks the gates:
   - Benchmark: every recorded run of the version beats its benchmark's fixed baseline, and at least one run exists.
   - Security review: not built yet, so it reports `not_built` and promotion is refused with that reason.
4. Only when every gate passes does the approval system set the version to `active`.

## Database guards (migration 0003)

These hold even if the API is bypassed and SQL is run directly:

- A trigger on `skill_versions` refuses any insert outside the starting states and any status change not in the table above.
- Setting a version to `active` needs an approved, unused `promotion` approval for that exact version, decided by a human. The trigger marks the approval as used, so one approval activates one version once.
- Approved or rejected approvals must record `decided_by_kind = 'human'`.
- A trigger on `approvals` refuses deletes, rewriting the request, changing a decision after it is made, and reusing a consumed promotion approval.
- The audit log is append-only (migration 0001).

Known limits: the table owner or a superuser can disable triggers, and anyone with direct write access can insert an approval row that claims a human decided it. Separate database roles for the API, workers and migrations come in a later slice. The quarantine-release rule (human only) is enforced in the policy engine, not in the database, because the database does not know who is acting.

## Loop guards (slice 6)

Evolution cycles run on a Celery worker (Redis broker). Every limit below is enforced in code (`core/orchestration/guards.py`) and covered by tests that fail if the check is removed. A tripped guard ends the cycle as `failed` with the guard name and limit in `result`, and writes a `guard.tripped` audit entry.

| Guard | Default | Cap | Where |
| --- | --- | --- | --- |
| Iterations per cycle | 10 | 50 | checked before every step; the database also refuses `iterations_used` above `max_iterations` |
| Wall-clock time per cycle | 300 s | 3600 s | checked before every step; Celery `soft_time_limit` = timeout and `time_limit` = timeout + 30 s on the worker |
| Research tasks a cycle may queue (budget) | 10 | 100 | checked after every step |
| Research depth | 5 | - | `POST /research/start` and any step that queues research |
| Queued research tasks | 100 | - | same |
| Active cycles | 1 | - | code check plus a unique partial index on `evolution_cycles` |

Limits: the time and iteration checks run between steps, so a single slow step is only stopped by the worker's Celery time limit, and the budget check can be overshot by one step's worth before it trips. The cycle step is a stub (`engine: not_built`) until the research engine exists; it never promotes a skill and never grants a permission. Cycles run as the actor `worker`.

## Defences still to build

From the architecture doc, not yet implemented: prompt-injection filtering of sources, scanning external skill code, secret-leak checks, tamper-proof test results, and resource limits beyond the research queue caps and the cycle loop guards above.
