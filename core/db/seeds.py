from typing import NamedTuple


class RoleSeed(NamedTuple):
    id: int
    key: str
    name: str
    purpose_en: str
    purpose_ar: str


AGENT_ROLES: tuple[RoleSeed, ...] = (
    RoleSeed(1, "director", "Director", "Manages evolution goals", "إدارة أهداف التطور"),
    RoleSeed(2, "gap_analyst", "Gap Analyst", "Finds capability gaps", "اكتشاف النواقص"),
    RoleSeed(3, "domain_scout", "Domain Scout", "Explores domains", "استكشاف التخصصات"),
    RoleSeed(4, "source_hunter", "Source Hunter", "Finds sources", "العثور على المصادر"),
    RoleSeed(5, "source_auditor", "Source Auditor", "Audits sources", "تدقيق المصادر"),
    RoleSeed(6, "reader", "Reader", "Reads and analyses content", "قراءة وتحليل المحتوى"),
    RoleSeed(
        7, "knowledge_extractor", "Knowledge Extractor", "Extracts knowledge", "استخراج المعرفة"
    ),
    RoleSeed(
        8, "graph_builder", "Graph Builder", "Builds the knowledge graph", "بناء خريطة المعرفة"
    ),
    RoleSeed(9, "skill_architect", "Skill Architect", "Designs skills", "تصميم المهارات"),
    RoleSeed(
        10, "skill_builder", "Skill Builder", "Builds skills and code", "إنشاء المهارات والأكواد"
    ),
    RoleSeed(
        11, "capability_selector", "Capability Selector", "Selects capabilities", "اختيار القدرات"
    ),
    RoleSeed(12, "experimenter", "Experimenter", "Runs experiments", "إجراء التجارب"),
    RoleSeed(
        13,
        "quality_guardian",
        "Quality Guardian",
        "Tests quality and safety",
        "اختبار الجودة والأمان",
    ),
    RoleSeed(
        14,
        "evolution_manager",
        "Evolution Manager",
        "Manages versions and evolution",
        "إدارة الإصدارات والتطور",
    ),
)
