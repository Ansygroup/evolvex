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


def check_in(column: str, values: type[StrEnum]) -> str:
    listed = ", ".join(f"'{member.value}'" for member in values)
    return f"{column} IN ({listed})"
