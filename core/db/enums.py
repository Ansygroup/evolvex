from enum import StrEnum


class SkillStatus(StrEnum):
    DISCOVERED = "discovered"
    RESEARCHING = "researching"
    CANDIDATE = "candidate"
    TESTING = "testing"
    STAGING = "staging"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    QUARANTINED = "quarantined"


class SourceKind(StrEnum):
    BOOK = "book"
    PAPER = "paper"
    GITHUB = "github"
    OFFICIAL_DOCS = "official_docs"
    EDUCATIONAL = "educational"
    WEB = "web"
    DATASET = "dataset"
    USER = "user"


class LicenseStatus(StrEnum):
    UNREVIEWED = "unreviewed"
    REVIEWED = "reviewed"
    RESTRICTED = "restricted"
    REJECTED = "rejected"


class KnowledgeType(StrEnum):
    CONCEPT = "concept"
    METHOD = "method"
    RULE = "rule"
    FACT = "fact"
    EXAMPLE = "example"


class ResearchLevel(StrEnum):
    DISCOVERY = "discovery"
    DEEP = "deep"
    GAP = "gap"


class TaskStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ApprovalKind(StrEnum):
    PERMISSION_CHANGE = "permission_change"
    PURCHASE = "purchase"
    EXTERNAL_PUBLISH = "external_publish"
    PROMOTION = "promotion"


class ActorKind(StrEnum):
    AGENT = "agent"
    HUMAN = "human"
    APPROVAL_SYSTEM = "approval_system"


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


def check_in(column: str, values: type[StrEnum]) -> str:
    listed = ", ".join(f"'{member.value}'" for member in values)
    return f"{column} IN ({listed})"
