from collections.abc import Mapping
from dataclasses import dataclass

from core.db.enums import ActorKind, SkillStatus

S = SkillStatus

TRANSITIONS: Mapping[SkillStatus, frozenset[SkillStatus]] = {
    S.DISCOVERED: frozenset({S.RESEARCHING, S.QUARANTINED}),
    S.RESEARCHING: frozenset({S.CANDIDATE, S.DISCOVERED, S.QUARANTINED}),
    S.CANDIDATE: frozenset({S.TESTING, S.RESEARCHING, S.QUARANTINED}),
    S.TESTING: frozenset({S.STAGING, S.CANDIDATE, S.QUARANTINED}),
    S.STAGING: frozenset({S.ACTIVE, S.TESTING, S.QUARANTINED}),
    S.ACTIVE: frozenset({S.DEPRECATED, S.QUARANTINED}),
    S.DEPRECATED: frozenset({S.QUARANTINED}),
    S.QUARANTINED: frozenset({S.TESTING}),
}

INITIAL_STATES: frozenset[SkillStatus] = frozenset({S.DISCOVERED, S.RESEARCHING, S.CANDIDATE})


@dataclass(frozen=True)
class Actor:
    kind: ActorKind
    name: str


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


def allowed_pairs() -> list[str]:
    return sorted(
        f"{source}>{target}" for source, targets in TRANSITIONS.items() for target in targets
    )


def check_transition(actor: Actor, current: SkillStatus, target: SkillStatus) -> Decision:
    if target not in TRANSITIONS[current]:
        return Decision(False, f"{current} -> {target} is not an allowed transition")
    if target is S.ACTIVE:
        if actor.kind is not ActorKind.APPROVAL_SYSTEM:
            return Decision(False, "only the approval system can make a skill version active")
        return Decision(True, "staging -> active by the approval system")
    if actor.kind is ActorKind.APPROVAL_SYSTEM:
        return Decision(False, "the approval system only performs promotions to active")
    if current is S.QUARANTINED and actor.kind is not ActorKind.HUMAN:
        return Decision(False, "only a human can release a quarantined skill version")
    return Decision(True, f"{current} -> {target} is allowed")
