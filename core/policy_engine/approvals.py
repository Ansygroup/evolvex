import uuid
from dataclasses import asdict
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.db import audit
from core.db.enums import ActorKind, ApprovalKind, ApprovalStatus, SkillStatus
from core.db.models import Approval, Skill, SkillVersion
from core.policy_engine import gates
from core.policy_engine.permissions import AGENT_ROLE_KEYS, Permission, authorize
from core.policy_engine.schemas import DecisionIn, GateOut, PromotionOutcome, PromotionRequest
from core.policy_engine.states import Actor, check_transition

APPROVAL_SYSTEM = Actor(ActorKind.APPROVAL_SYSTEM, "approval_system")


class ApprovalError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _staging_version(session: Session, skill_id: str, version: str | None) -> SkillVersion:
    skill = session.scalar(select(Skill).where(Skill.skill_id == skill_id))
    if skill is None:
        raise ApprovalError(404, "skill not found")
    query = select(SkillVersion).where(SkillVersion.skill_id == skill.id)
    if version is not None:
        found = session.scalar(query.where(SkillVersion.version == version))
        if found is None:
            raise ApprovalError(404, "version not found")
    else:
        staged = session.scalars(
            query.where(SkillVersion.status == SkillStatus.STAGING.value)
        ).all()
        if len(staged) != 1:
            raise ApprovalError(409, "name the version: exactly one staging version is needed")
        found = staged[0]
    if found.status != SkillStatus.STAGING.value:
        raise ApprovalError(409, f"only staging versions can be promoted, not {found.status}")
    return found


def request_promotion(session: Session, skill_id: str, data: PromotionRequest) -> Approval:
    actor = Actor(ActorKind(data.requested_by_kind), data.requested_by)
    allowed = authorize(actor, Permission.PROMOTION_REQUEST)
    if not allowed.allowed:
        raise ApprovalError(403, allowed.reason)
    version = _staging_version(session, skill_id, data.version)
    open_request = session.scalar(
        select(Approval.id).where(
            Approval.kind == ApprovalKind.PROMOTION.value,
            Approval.subject_id == str(version.id),
            Approval.consumed_at.is_(None),
            Approval.status.in_([ApprovalStatus.PENDING.value, ApprovalStatus.APPROVED.value]),
        )
    )
    if open_request is not None:
        raise ApprovalError(409, "a promotion request for this version is already open")
    approval = Approval(
        kind=ApprovalKind.PROMOTION.value,
        subject_type="skill_version",
        subject_id=str(version.id),
        payload={"skill_id": skill_id, "version": version.version},
        reason=data.reason,
        requested_by=data.requested_by,
        requested_by_kind=actor.kind.value,
    )
    session.add(approval)
    session.flush()
    audit.record(
        session,
        actor=data.requested_by,
        action="promotion.requested",
        subject_type="approval",
        subject_id=str(approval.id),
        details={"skill_id": skill_id, "version": version.version},
    )
    session.commit()
    session.refresh(approval)
    return approval


def _promote(session: Session, approval: Approval) -> PromotionOutcome:
    version = session.get(SkillVersion, uuid.UUID(approval.subject_id))
    if version is None or version.status != SkillStatus.STAGING.value:
        return PromotionOutcome(applied=False, reason="version is no longer in staging", gates=[])
    results = gates.promotion_gates(session, version.id)
    gate_out = [GateOut(name=g.name, status=g.status, reason=g.reason) for g in results]
    if not gates.all_passed(results):
        reason = "; ".join(
            f"{g.name}: {g.reason}" for g in results if g.status is not gates.GateStatus.PASSED
        )
        outcome = PromotionOutcome(applied=False, reason=f"refused: {reason}", gates=gate_out)
        action = "promotion.refused"
    else:
        decision = check_transition(APPROVAL_SYSTEM, SkillStatus.STAGING, SkillStatus.ACTIVE)
        if not decision.allowed:
            return PromotionOutcome(applied=False, reason=decision.reason, gates=gate_out)
        version.status = SkillStatus.ACTIVE.value
        session.flush()
        outcome = PromotionOutcome(applied=True, reason="all gates passed", gates=gate_out)
        action = "skill.activated"
    audit.record(
        session,
        actor=APPROVAL_SYSTEM.name,
        action=action,
        subject_type="skill_version",
        subject_id=str(version.id),
        details={"approval_id": str(approval.id), "gates": [asdict(g) for g in results]},
    )
    return outcome


def decide(
    session: Session, approval_id: uuid.UUID, data: DecisionIn
) -> tuple[Approval, PromotionOutcome | None]:
    approval = session.get(Approval, approval_id, with_for_update=True)
    if approval is None:
        raise ApprovalError(404, "approval not found")
    actor = Actor(data.actor_kind, data.decided_by)
    allowed = authorize(actor, Permission.APPROVAL_DECIDE)
    if not allowed.allowed or data.decided_by in AGENT_ROLE_KEYS:
        raise ApprovalError(403, "only a human can decide approvals")
    if approval.status != ApprovalStatus.PENDING.value:
        raise ApprovalError(409, f"approval is already {approval.status}")
    if data.decided_by == approval.requested_by:
        raise ApprovalError(403, "nobody can decide their own request")
    approval.status = data.decision.value
    approval.decided_by = data.decided_by
    approval.decided_by_kind = ActorKind.HUMAN.value
    approval.decided_at = datetime.now(UTC)
    approval.reason = data.reason or approval.reason
    session.flush()
    audit.record(
        session,
        actor=data.decided_by,
        action=f"approval.{data.decision.value}",
        subject_type="approval",
        subject_id=str(approval.id),
        details={"kind": approval.kind},
    )
    outcome = None
    if approval.status == ApprovalStatus.APPROVED.value and approval.kind == "promotion":
        outcome = _promote(session, approval)
    session.commit()
    session.refresh(approval)
    return approval, outcome


def list_approvals(
    session: Session,
    *,
    status: ApprovalStatus | None,
    kind: ApprovalKind | None,
    limit: int,
    offset: int,
) -> tuple[list[Approval], int]:
    conditions = []
    if status is not None:
        conditions.append(Approval.status == status.value)
    if kind is not None:
        conditions.append(Approval.kind == kind.value)
    total = session.scalar(select(func.count()).select_from(Approval).where(*conditions)) or 0
    rows = session.scalars(
        select(Approval)
        .where(*conditions)
        .order_by(Approval.created_at.desc(), Approval.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return list(rows), total
