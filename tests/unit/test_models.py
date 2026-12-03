import importlib.util
from pathlib import Path
from types import ModuleType

from pgvector.sqlalchemy import Vector

from core.db.base import EMBEDDING_DIMENSION
from core.db.enums import (
    ApprovalKind,
    ApprovalStatus,
    KnowledgeType,
    LicenseStatus,
    ResearchLevel,
    SkillStatus,
    SourceKind,
    TaskStatus,
)
from core.db.models import Base, Embedding, SkillVersion
from core.db.seeds import AGENT_ROLES

VERSIONS = Path(__file__).resolve().parents[2] / "infrastructure" / "migrations" / "versions"


def _migration(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, VERSIONS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_all_tables_are_registered() -> None:
    assert set(Base.metadata.tables) == {
        "sources",
        "knowledge_items",
        "embeddings",
        "skills",
        "skill_versions",
        "audit_log",
        "benchmarks",
        "benchmark_runs",
        "research_tasks",
        "approvals",
        "agent_roles",
        "evolution_cycles",
    }


def test_skill_states_follow_the_architecture_doc_in_order() -> None:
    assert [state.value for state in SkillStatus] == [
        "discovered",
        "researching",
        "candidate",
        "testing",
        "staging",
        "active",
        "deprecated",
        "quarantined",
    ]


def test_human_approval_kinds() -> None:
    assert {kind.value for kind in ApprovalKind} == {
        "permission_change",
        "purchase",
        "external_publish",
        "promotion",
    }


def test_new_skill_versions_start_unverified_with_zero_score() -> None:
    columns = SkillVersion.__table__.c
    assert columns.status.server_default.arg == "discovered"
    assert "0" in str(columns.quality_score.server_default.arg)
    assert columns.last_evaluated_at.nullable
    assert '"verified": false' in str(columns.provenance.server_default.arg)


def test_embedding_dimension_is_one_named_constant() -> None:
    vector_type = Embedding.__table__.c.vector.type
    assert isinstance(vector_type, Vector)
    assert vector_type.dim == EMBEDDING_DIMENSION
    assert _migration("0001_registry").EMBEDDING_DIMENSION == EMBEDDING_DIMENSION


def test_migrations_freeze_the_same_values_as_the_enums() -> None:
    first = _migration("0001_registry")
    second = _migration("0002_governance")
    pairs = [
        (first.SKILL_STATUSES, SkillStatus),
        (first.SOURCE_KINDS, SourceKind),
        (first.LICENSE_STATUSES, LicenseStatus),
        (first.KNOWLEDGE_TYPES, KnowledgeType),
        (second.RESEARCH_LEVELS, ResearchLevel),
        (second.TASK_STATUSES, TaskStatus),
        (second.APPROVAL_KINDS, ApprovalKind),
        (second.APPROVAL_STATUSES, ApprovalStatus),
    ]
    for frozen, enum in pairs:
        assert tuple(frozen) == tuple(member.value for member in enum)
    assert tuple(second.AGENT_ROLES) == tuple(tuple(role) for role in AGENT_ROLES)


def test_fourteen_agent_roles_from_the_doc() -> None:
    assert [role.id for role in AGENT_ROLES] == list(range(1, 15))
    assert [role.name for role in AGENT_ROLES] == [
        "Director",
        "Gap Analyst",
        "Domain Scout",
        "Source Hunter",
        "Source Auditor",
        "Reader",
        "Knowledge Extractor",
        "Graph Builder",
        "Skill Architect",
        "Skill Builder",
        "Capability Selector",
        "Experimenter",
        "Quality Guardian",
        "Evolution Manager",
    ]
