from collections.abc import Mapping
from enum import StrEnum

from core.db.enums import ActorKind
from core.db.seeds import AGENT_ROLES
from core.policy_engine.states import Actor, Decision


class Permission(StrEnum):
    RESEARCH_QUEUE = "research.queue"
    SOURCE_REGISTER = "source.register"
    SKILL_DRAFT = "skill.draft"
    SKILL_TEST = "skill.test"
    SKILL_QUARANTINE = "skill.quarantine"
    PROMOTION_REQUEST = "promotion.request"
    SKILL_ACTIVATE = "skill.activate"
    APPROVAL_DECIDE = "approval.decide"
    PERMISSION_CHANGE = "permission.change"
    PURCHASE = "purchase"
    EXTERNAL_PUBLISH = "external.publish"


P = Permission
HUMAN_ONLY: frozenset[Permission] = frozenset(
    {P.APPROVAL_DECIDE, P.PERMISSION_CHANGE, P.PURCHASE, P.EXTERNAL_PUBLISH}
)
APPROVAL_SYSTEM_ONLY: frozenset[Permission] = frozenset({P.SKILL_ACTIVATE})

RUNTIME_POLICY: Mapping[str, frozenset[Permission]] = {
    "director": frozenset({P.RESEARCH_QUEUE}),
    "gap_analyst": frozenset({P.RESEARCH_QUEUE}),
    "domain_scout": frozenset({P.RESEARCH_QUEUE}),
    "source_hunter": frozenset({P.SOURCE_REGISTER}),
    "source_auditor": frozenset(),
    "reader": frozenset(),
    "knowledge_extractor": frozenset(),
    "graph_builder": frozenset(),
    "skill_architect": frozenset({P.SKILL_DRAFT}),
    "skill_builder": frozenset({P.SKILL_DRAFT}),
    "capability_selector": frozenset(),
    "experimenter": frozenset({P.SKILL_TEST}),
    "quality_guardian": frozenset({P.SKILL_TEST, P.SKILL_QUARANTINE}),
    "evolution_manager": frozenset({P.PROMOTION_REQUEST}),
}

AGENT_ROLE_KEYS: frozenset[str] = frozenset(role.key for role in AGENT_ROLES)


class PolicyError(Exception):
    pass


def validate_policy(policy: Mapping[str, frozenset[Permission]]) -> None:
    if set(policy) != AGENT_ROLE_KEYS:
        raise PolicyError("runtime policy must list exactly the seeded agent roles")
    for role, granted in policy.items():
        reserved = granted & (HUMAN_ONLY | APPROVAL_SYSTEM_ONLY)
        if reserved:
            names = ", ".join(sorted(reserved))
            raise PolicyError(f"agent role {role} cannot hold reserved permissions: {names}")


def effective_permissions(
    actor: Actor, policy: Mapping[str, frozenset[Permission]] = RUNTIME_POLICY
) -> frozenset[Permission]:
    validate_policy(policy)
    if actor.kind is ActorKind.HUMAN:
        return frozenset(Permission) - APPROVAL_SYSTEM_ONLY
    if actor.kind is ActorKind.APPROVAL_SYSTEM:
        return APPROVAL_SYSTEM_ONLY
    return policy.get(actor.name, frozenset())


def authorize(
    actor: Actor,
    permission: Permission,
    policy: Mapping[str, frozenset[Permission]] = RUNTIME_POLICY,
) -> Decision:
    if permission in effective_permissions(actor, policy):
        return Decision(True, f"{actor.kind} {actor.name} holds {permission}")
    return Decision(False, f"{actor.kind} {actor.name} does not hold {permission}")
