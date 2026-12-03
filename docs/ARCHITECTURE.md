<!-- Owner's approved architecture spec, verbatim. Formatting only: diagrams fenced as mermaid, tables as Markdown tables, the repository tree and the JSON example fenced. -->

EVOLVEX

المعمارية الهندسية التنفيذية — Autonomous Knowledge Evolution System

سنصمم EVOLVEX باعتباره نظاماً مستقلاً للبحث واكتساب المعرفة وبناء المهارات وتطويرها، وليس مجرد أداة لتحويل الكتب إلى ملفات Skills.

القرار المعماري الأساسي:

النظام يعمل باستقلالية مستمرة، ويبحث في جميع المجالات والتخصصات، ويطور مكتبة مهاراته بنفسه، لكن لا يسمح بترقية أي مهارة أو تغيير معتمد دون اجتياز اختبارات الجودة والسلامة.

بمعنى آخر:

* لا يحتاج إلى كتاب منك كي يبدأ التعلم.
* لا ينتظر منك تحديد المجال الذي يبحث فيه.
* لا يحتاج إلى تعليمات جديدة عند اكتشاف نقص في مهاراته.
* يستطيع إنشاء مهارات وتركيبها وتطويرها.
* يستطيع التراجع عن أي تطوير أدى إلى تدهور الأداء.
* لا يمنح نفسه صلاحيات غير محدودة لمجرد أنه يعمل باستقلالية.

أريد بناءه كمحرك مستقل يمكن تشغيله منفرداً، ويمكن لاحقاً ربطه بـ NEXUS وInstinct وCodex وClaude Code وOpenClaw عبر واجهات تكامل، دون جعل أي منها شرطاً لعمله.

1. الرؤية المعمارية

EVOLVEX

Autonomous Knowledge & Capability Intelligence

Discover the unknown. Acquire knowledge. Build capabilities. Prove improvement. Evolve.

Autonomous Research

بحث مستمر مستقل

Knowledge Intelligence

فهم وتنظيم المعرفة

Skill Engineering

إنشاء القدرات

Capability Selection

اختيار المهارات المناسبة

Quality Assurance

الاختبار والتحقق

Evolution Engine

التطوير المستمر

2. المعمارية العليا

أقسم النظام إلى تسع طبقات مستقلة، تتواصل عبر واجهات واضحة وأحداث داخلية.

3. الطبقات التسع ومسؤولياتها

| الطبقة | المكونات | المسؤولية |
| --- | --- | --- |
| L1 — Intelligence Core | Planner, Goal Manager | تحديد أهداف التطور والأولويات |
| L2 — Autonomous Research | Discovery, Search, Source Collector | اكتشاف المصادر وجمعها |
| L3 — Knowledge Processing | Readers, Parsers, OCR, Extractors | قراءة وتحليل المصادر |
| L4 — Knowledge Intelligence | Graph, Ontology, Provenance | تنظيم المعرفة وربطها |
| L5 — Skill Engineering | Skill Compiler, Generator | إنشاء المهارات والقدرات |
| L6 — Capability Intelligence | Registry, Retrieval, Selector | اكتشاف المهارات واختيارها |
| L7 — Execution Runtime | Agent Runtime, Tool Adapters | تشغيل المهارات وتنسيقها |
| L8 — Evaluation & Governance | Benchmarks, Security, Approval | الاختبار والحوكمة |
| L9 — Evolution Engine | Feedback, Versioning, Optimization | التطوير المستمر |

مخطط تدفق النظام

```mermaid
flowchart TB
    A["Intelligence Core"] --> B["Research Planner"]
    B --> C["Source Discovery"]
    C --> D["Source Verification"]
    D --> E["Document Processing"]
    E --> F["Knowledge Extraction"]
    F --> G["Knowledge Graph"]
    G --> H["Skill Compiler"]
    H --> I["Candidate Skill Registry"]
    I --> J["Sandbox Testing"]
    J --> K{"Quality Gates Passed?"}
    K -->|Yes| L["Approved Skill Registry"]
    K -->|No| M["Repair / Reject"]
    M --> H
    L --> N["Capability Intelligence"]
    N --> O["Skill Orchestrator"]
    O --> P["Agent Execution"]
    P --> Q["Performance Evaluation"]
    Q --> R["Evolution Planner"]
    R --> B
```

هذا التدفق يضمن أن المعرفة لا تتحول مباشرة إلى مهارة منشورة؛ تمر أولاً بالتحقق والاختبار.

4. تفاصيل الأنظمة الداخلية

A. Autonomous Intelligence Core

هذا هو العقل الإداري للنظام.

مسؤولياته:

* تحديد المجالات التي تحتاج إلى تطوير.
* اكتشاف القدرات غير المتوفرة.
* ترتيب أولويات البحث.
* توزيع المهام على وكلاء البحث والمعالجة.
* تحديد الميزانية والوقت والموارد.
* متابعة نتائج كل دورة.
* تحديد ما إذا كان يجب مواصلة البحث أو إيقافه.

مثال:

يلاحظ النظام أن مهاراته في بناء المواقع قوية في CSS وJavaScript، لكنها ضعيفة في WebGL و3D Interaction.

فيقرر فتح مشروع بحث مستقل عن:

* WebGL
* Three.js
* React Three Fiber
* Real-time rendering
* 3D interaction patterns

ثم يحول ما يتعلمه إلى قدرات قابلة للاستخدام.

B. Autonomous Research Engine

لا نريد محرك بحث واحداً.

نريد عدة قنوات اكتشاف:

| المصدر | ماذا يجمع؟ |
| --- | --- |
| Books & Libraries | الكتب والمراجع |
| Research Papers | الأبحاث العلمية |
| GitHub | المشاريع والأكواد والأدوات |
| Official Documentation | الوثائق الرسمية |
| Educational Sources | الدورات والمواد التعليمية |
| Web Research | المقالات والدراسات |
| Open Datasets | مجموعات البيانات |
| User Sources | الكتب والمصادر التي يقدمها المستخدم |

البحث يعمل عبر ثلاثة مستويات:

* Discovery: اكتشاف المصادر الجديدة.
* Deep Research: قراءة المصادر ذات القيمة العالية.
* Gap Research: البحث عن مصادر تعالج نقاط الضعف المكتشفة.

قاعدة مهمة: لا نحتاج إلى تنزيل كل كتاب يجده النظام. نحتاج إلى اكتشافه وتقييمه والوصول إلى محتواه بالوسائل القانونية المتاحة.

C. Knowledge Processing Engine

هذا هو المصنع الذي يحول المصادر إلى معرفة.

```mermaid
flowchart LR
    A["PDF / EPUB / Web / GitHub"] --> B["Parser"]
    B --> C["OCR if needed"]
    C --> D["Structure Detection"]
    D --> E["Semantic Segmentation"]
    E --> F["Concept Extraction"]
    F --> G["Method Extraction"]
    G --> H["Rule Extraction"]
    H --> I["Relationship Mapping"]
    I --> J["Evidence & Provenance"]
    J --> K["Structured Knowledge"]
```

كل معلومة مستخرجة يجب أن تحمل:

* معرف المصدر.
* اسم المؤلف أو الجهة.
* تاريخ النشر أو الإصدار إن توفر.
* رقم الفصل والصفحة أو موقع المرجع.
* نوع المعرفة.
* درجة الثقة.
* حقوق الاستخدام.
* العلاقات مع المعلومات الأخرى.

وبهذا نستطيع الرجوع إلى أصل أي مهارة ومعرفة سبب وجودها.

D. Knowledge Intelligence Engine

لا أريد تخزين المعرفة في Vector Database فقط.

نحتاج ثلاثة أنواع تخزين متكاملة:

| التخزين | وظيفته |
| --- | --- |
| PostgreSQL | بيانات النظام والمهارات والإصدارات |
| Vector Search | البحث الدلالي واسترجاع المعرفة |
| Knowledge Graph | العلاقات والاعتماديات والتعارضات |

مثلاً:

Motion Design

Animation

تحريك العناصر

Camera

حركة الكاميرا

Typography

تحريك النصوص

Compositing

التركيب البصري

Cross-domain Relationships

ربط الموشن بالتصميم والبرمجة والتصوير والإخراج

هذه الخريطة تسمح للنظام باكتشاف أن مهارة واحدة قد تكون مفيدة في عدة تخصصات.

E. Skill Engineering Factory

هذا أهم جزء في المنتج.

كل مهارة يتم إنتاجها تتكون من أربع طبقات:

* Knowledge: ما الذي يجب أن تعرفه المهارة؟
* Instructions: كيف تستخدم هذه المعرفة؟
* Executable Assets: الأكواد والمكونات والأمثلة والأدوات.
* Tests: كيف نثبت أنها تعمل؟

مثلاً مهارة parallax-scrolling لا تكون مجرد شرح لما هو Parallax.

بل تحتوي على:

* شرح التقنية.
* متى تستخدم ومتى تتجنبها.
* أنماط التنفيذ.
* كود قابل للتشغيل.
* أمثلة مرئية.
* حالات الاختبار.
* متطلبات الأداء.
* توافق الأجهزة والمتصفحات.
* المصادر التي استندت إليها.

وسيكون هناك معيار داخلي موحد مع إمكانية تصدير المهارة إلى SKILL.md المتوافق مع بيئات الوكلاء المختلفة.

5. Capability Intelligence — محرك اختيار المهارات

هذه الطبقة هي التي تجعل النظام مختلفاً عن مجرد مكتبة ضخمة.

عندما يستقبل الوكيل طلباً، لا يحمل كل المهارات في سياقه.

بل يعمل كالتالي:

```mermaid
flowchart TD
    A["User Task"] --> B["Task Analyzer"]
    B --> C["Identify Required Capabilities"]
    C --> D["Search Skill Registry"]
    D --> E["Rank Candidate Skills"]
    E --> F["Check Dependencies"]
    F --> G["Build Execution DAG"]
    G --> H["Load Selected Skills"]
    H --> I["Execute"]
    I --> J["Evaluate"]
```

آلية الترتيب

كل مهارة تحصل على تقييم مركب:

* ملاءمة المهمة.
* نتائج الاختبارات.
* جودة المصدر.
* توافق الأدوات.
* الأداء السابق.
* التكلفة وزمن التنفيذ.
* متطلبات السلامة.

مثال افتراضي:

طلب المستخدم: إنشاء موقع تفاعلي ثلاثي الأبعاد.

| المهارة | الملاءمة |
| --- | --- |
| 3D Scene Composition | 96 |
| Camera Orbit | 94 |
| Scroll Animation | 91 |
| Particle Effects | 76 |
| Liquid Typography | 38 |

هذه درجات توضيحية لتصميم آلية الاختيار وليست نتائج اختبار حقيقي.

النظام يختار المهارات الأكثر ملاءمة، ويرتب اعتمادياتها، ويقرر أيها يمكن تشغيله بالتوازي وأيها يجب أن ينتظر نتيجة الآخر.

مهم: اختيار مهارة لا يعني إجبار الوكيل على استخدامها؛ يجب أن يستطيع رفضها إذا اكتشف أنها غير مناسبة أثناء التنفيذ.

6. نظام التطور الذاتي — Evolution Engine

هذا هو النظام الذي يحقق قرار الاستقلالية Full.

سأجعله يعمل عبر أربعة محركات متزامنة.

1. Knowledge Evolution

اكتشاف مصادر جديدة، تحديث المعلومات، اكتشاف النظريات والتقنيات الجديدة، وإزالة المعرفة القديمة من الاستخدام النشط عند ثبوت عدم صلاحيتها.

2. Capability Evolution

اكتشاف المهارات الناقصة، إنشاء Skills جديدة، دمج المهارات المتقاربة، وإعادة تنظيم التصنيفات.

3. Performance Evolution

تحليل نجاح وفشل المهارات، قياس الوقت والتكلفة والجودة، وتطوير طرق الاختيار والتنفيذ.

4. Experimental Evolution

تجربة مهارات جديدة وطرق تنفيذ بديلة في بيئة معزولة، ثم مقارنة النتائج بالنسخة المعتمدة.

دورة تطوير المهارة

سأعتمد دورة إصدار صارمة:

* Discovery — اكتشاف الحاجة أو فرصة التحسين.
* Research — جمع الأدلة والمصادر.
* Design — تصميم المهارة الجديدة.
* Build — بناء ملفات المعرفة والأكواد.
* Sandbox — اختبارها في بيئة معزولة.
* Benchmark — مقارنتها بالنسخة السابقة.
* Security Review — فحص الأكواد والصلاحيات والمخاطر.
* Promotion — اعتمادها إذا اجتازت جميع البوابات.
* Monitoring — مراقبة أدائها بعد الاعتماد.

حالات المهارة

| الحالة | المعنى |
| --- | --- |
| Discovered | تم اكتشافها |
| Researching | قيد البحث |
| Candidate | تم إنشاؤها |
| Testing | قيد الاختبار |
| Staging | اجتازت الاختبارات الأولية |
| Active | معتمدة وقابلة للاستخدام |
| Deprecated | لم تعد موصى بها |
| Quarantined | معزولة بسبب مشكلة |

لا يستطيع وكيل البحث نقل المهارة مباشرة إلى Active. هذه صلاحية مستقلة لدى نظام الاعتماد.

7. تصميم الوكلاء الداخليين

أقترح أن نبدأ بـ 14 دوراً متخصصاً، وليس 14 نموذج ذكاء اصطناعي مختلفاً. يمكن تشغيلها باستخدام نماذج مشتركة مع صلاحيات وسياقات مختلفة.

| الوكيل | الوظيفة |
| --- | --- |
| 01. Director | إدارة أهداف التطور |
| 02. Gap Analyst | اكتشاف النواقص |
| 03. Domain Scout | استكشاف التخصصات |
| 04. Source Hunter | العثور على المصادر |
| 05. Source Auditor | تدقيق المصادر |
| 06. Reader | قراءة وتحليل المحتوى |
| 07. Knowledge Extractor | استخراج المعرفة |
| 08. Graph Builder | بناء خريطة المعرفة |
| 09. Skill Architect | تصميم المهارات |
| 10. Skill Builder | إنشاء المهارات والأكواد |
| 11. Capability Selector | اختيار القدرات |
| 12. Experimenter | إجراء التجارب |
| 13. Quality Guardian | اختبار الجودة والأمان |
| 14. Evolution Manager | إدارة الإصدارات والتطور |

كل وكيل لديه:

* هدف محدد.
* سياق مستقل.
* أدوات مسموحة.
* ميزانية استخدام.
* سجل قرارات.
* صلاحيات محددة.
* معايير نجاح.

8. البنية التقنية المقترحة

أريد أن تكون البنية قابلة للتوسع، لكن لا نبدأ بعشرات الخدمات الموزعة.

نبدأ بـ Modular Monolith منظم، مع Workers مستقلة للمهام الثقيلة، ثم نفصل الخدمات عند الحاجة.

| المكون | التقنية المقترحة |
| --- | --- |
| Core Backend | Python + FastAPI |
| Data Validation | Pydantic |
| Database | PostgreSQL |
| Vector Search | pgvector |
| Knowledge Graph | Neo4j لاحقاً |
| Cache | Redis |
| Background Jobs | Celery أو Dramatiq |
| Workflow Orchestration | Temporal عند الحاجة |
| Document Processing | PyMuPDF, Docling, OCR |
| Agent Runtime | Runtime مستقل مع adapters |
| Frontend | Next.js + TypeScript |
| Observability | OpenTelemetry |
| Evaluation | pytest + Benchmark Harness |
| Deployment | Docker Compose ثم Kubernetes عند التوسع |

لماذا لا أختار Microservices من اليوم الأول؟

لأن النظام نفسه معقد بما يكفي. نريد أن نختبر دورة البحث والاكتساب والتطوير قبل إدخال تكاليف الشبكات وإدارة الخدمات الموزعة.

نموذج تخزين المهارة

مثال على سجل داخلي:

```json
{
  "skill_id": "motion.parallax-scrolling",
  "name": "Parallax Scrolling",
  "domain": "motion-design",
  "version": "1.0.0",
  "status": "active",
  "knowledge_refs": [],
  "source_refs": [],
  "instructions": "SKILL.md",
  "assets": [],
  "dependencies": [],
  "tests": [],
  "benchmarks": [],
  "permissions": [],
  "provenance": {
    "verified": true,
    "license_status": "reviewed"
  },
  "quality": {
    "score": 0,
    "last_evaluated_at": null
  }
}
```

الدرجة صفر هنا قيمة ابتدائية، وليست درجة جودة فعلية.

9. هيكل المشروع الفعلي

هذا هو التنظيم الذي أوصي باعتماده للمستودع:

```text
evolvex/
│
├── apps/
│   ├── api/
│   ├── dashboard/
│   └── admin/
│
├── core/
│   ├── intelligence/
│   ├── planning/
│   ├── orchestration/
│   ├── policy_engine/
│   └── event_bus/
│
├── agents/
│   ├── director/
│   ├── research/
│   ├── discovery/
│   ├── knowledge/
│   ├── skill_engineering/
│   ├── evaluation/
│   └── evolution/
│
├── engines/
│   ├── research_engine/
│   ├── source_engine/
│   ├── document_engine/
│   ├── knowledge_engine/
│   ├── graph_engine/
│   ├── skill_compiler/
│   ├── capability_engine/
│   ├── execution_engine/
│   └── evolution_engine/
│
├── registries/
│   ├── sources/
│   ├── knowledge/
│   ├── skills/
│   ├── capabilities/
│   └── benchmarks/
│
├── runtimes/
│   ├── sandbox/
│   ├── agent_runtime/
│   └── tool_runtime/
│
├── integrations/
│   ├── codex/
│   ├── claude/
│   ├── openclaw/
│   ├── hermes/
│   ├── github/
│   └── mcp/
│
├── evaluation/
│   ├── benchmarks/
│   ├── regression/
│   ├── security/
│   └── quality/
│
├── infrastructure/
│   ├── docker/
│   ├── database/
│   ├── migrations/
│   └── monitoring/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   ├── security/
│   └── benchmarks/
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── SECURITY.md
│   ├── EVOLUTION.md
│   └── ROADMAP.md
│
├── docker-compose.yml
├── pyproject.toml
├── .env.example
└── README.md
```

هذا هيكل مستهدف، وليس ادعاءً بأن هذه الملفات موجودة بالفعل.

10. واجهات API

يجب أن تكون جميع وظائف النظام قابلة للاستدعاء عبر API، وليس فقط من خلال واجهة المستخدم.

| Method | Endpoint | الوظيفة |
| --- | --- | --- |
| POST | /research/start | بدء مهمة بحث |
| GET | /research/tasks | عرض مهام البحث |
| POST | /sources/ingest | إدخال مصدر |
| GET | /sources/search | البحث عن المصادر |
| POST | /knowledge/extract | استخراج المعرفة |
| GET | /knowledge/graph | استعراض خريطة المعرفة |
| POST | /skills/compile | بناء Skill |
| GET | /skills/search | البحث عن مهارة |
| GET | /skills/{id} | تفاصيل المهارة |
| POST | /skills/{id}/test | اختبار مهارة |
| POST | /skills/{id}/promote | طلب اعتماد مهارة |
| POST | /capabilities/select | اختيار القدرات |
| POST | /orchestrator/plan | بناء خطة تنفيذ |
| POST | /evolution/cycle | تشغيل دورة تطور |
| GET | /evolution/history | سجل التطور |
| GET | /system/health | حالة النظام |

مثال لتشغيل محرك اختيار المهارات

```json
{
  "task": "Build an immersive 3D website",
  "domain": "web-development",
  "requirements": {
    "motion": true,
    "interactive_3d": true,
    "performance": "high",
    "accessibility": true
  },
  "constraints": {
    "max_skills": 12,
    "allow_experimental": false
  }
}
```

النظام يعيد خطة تحتوي على المهارات المختارة واعتمادياتها وأسباب الاختيار ومصادرها.

11. الحوكمة والأمان

هذه نقطة غير قابلة للتفاوض، خصوصاً مع الاستقلالية الكاملة.

Controlled Autonomy

البحث واكتشاف المصادر

مستقل

قراءة وتحليل المعرفة

مستقل

إنشاء Skills تجريبية

مستقل

اختبار الأكواد في Sandbox

مستقل

اعتماد الإصدارات الجديدة

بوابات الجودة

تغيير صلاحيات النظام

موافقة بشرية

شراء الكتب والخدمات

موافقة بشرية

نشر بيانات أو مهارات خارجية

موافقة بشرية

أيضاً يجب بناء دفاعات ضد:

* Prompt Injection داخل الكتب والمواقع.
* الأكواد الخبيثة في المهارات الخارجية.
* تسريب مفاتيح API.
* التلاعب بنتائج الاختبارات.
* حلقات البحث اللانهائية.
* التوسع غير المحدود في استهلاك الموارد.
* المصادر التي تحتوي معلومات مضللة.

والأهم: المهارة التي تحتوي تعليمات لا تصبح صاحبة صلاحية تنفيذ تلك التعليمات. الصلاحيات تأتي من Runtime Policy وليس من محتوى المهارة.

12. لوحة التحكم

أقترح واجهة تشغيل ومراقبة حقيقية، وليست مجرد Chatbot.

Intelligence Dashboard

حالة النظام ومؤشرات التطور

Knowledge Explorer

استكشاف شبكة المعرفة

Skill Registry

إدارة المهارات والإصدارات

Agent Operations

مراقبة الوكلاء والمهام

Evaluation Center

الاختبارات ونتائج الجودة

Evolution Monitor

تاريخ التطور والتغييرات

أريد أن تستطيع مشاهدة النظام وهو يبحث، ويقرأ، ويستخرج، ويبني، ويختبر، ويعتمد المهارات، مع معرفة ما يحدث ولماذا.

13. خطة التنفيذ

لا أبني الأنظمة التسعة كلها دفعة واحدة. سأقسم المشروع إلى ست مراحل.

| المرحلة | الناتج |
| --- | --- |
| Phase 0 | Core Architecture + Security + Data Model |
| Phase 1 | Research & Source Discovery |
| Phase 2 | Knowledge Processing & Graph |
| Phase 3 | Skill Factory & Registry |
| Phase 4 | Selection, Execution & Evaluation |
| Phase 5 | Autonomous Evolution & Integrations |

معايير نجاح النسخة الأولى

لن أعتبر EVOLVEX ناجحاً لمجرد أنه يستطيع البحث عن كتاب وإنتاج SKILL.md.

يجب أن ينجح في هذه التجربة:

* يبدأ دون أن نعطيه كتاباً.
* يختار تخصصاً يحتاج إلى تطويره.
* يعثر على مصادر مناسبة.
* يستخرج معرفة قابلة للتتبع.
* ينشئ مهارات معرفة وتنفيذ.
* يختبرها في مهام واقعية.
* يكتشف مهارة ضعيفة ويبحث عن تحسينها.
* ينشئ إصداراً جديداً.
* يثبت أن الإصدار الجديد أفضل من السابق.
* يستخدم المهارة المحسنة في مشروع جديد.

ونحتاج إلى قياس التحسن مقارنة بخط أساس ثابت، وليس الاكتفاء بتقييم النموذج لنفسه.

14. الاستفادة من المشاريع والأبحاث الموجودة

لن نبدأ من الصفر في كل مكون.

| المشروع أو المعيار | ما نستفيد منه |
| --- | --- |
| Book-to-Skill | تحويل الكتب والمصادر إلى Skills منظمة |
| AgentSkillOS | تنظيم المهارات والاختيار والتركيب |
| Agent Skills | معيار قابلية نقل المهارات بين الوكلاء |
| Temporal | سير عمل طويل العمر وقابل للاستئناف |

هناك نقطة مهمة اكتشفتها في مراجعة Book-to-Skill الحالية: المشروع توسع بالفعل إلى دعم البحث والقراءة عبر MCP للمصادر البعيدة، مع معالجة تدريجية للفصول وتوثيق المصادر. هذا يجعل الاستفادة منه أكبر من مجرد قارئ PDF محلي. لكنه لا يقدم وحده منظومة البحث الذاتي والاختبار والترقية التي نريدها. GitHub +1

أما AgentSkillOS، فأهم ما نستفيد منه هو تنظيم المهارات في شجرة قدرات وتركيبها في DAGs بدلاً من استدعائها بطريقة مسطحة. البحث يدرس أحجاماً من 200 إلى 200 ألف مهارة، ويقدم أساساً بحثياً مهماً لتصميم محرك الاختيار. arXiv

15. القرار التنفيذي النهائي

EVOLVEX

Architecture Approved

Universal Autonomous Capability Engine

القرارات المعتمدة

* Autonomy: Full
* Knowledge Scope: Universal
* Skill Evolution: Controlled
* Architecture: Modular Core + Independent Workers
* Knowledge Storage: Hybrid
* Agent System: Multi-Agent
* Skill Format: Portable + Executable
* Deployment: Docker-first
* Integration: Adapter-based
    المبدأ الهندسي

النظام يبحث ويتعلم ويبني ويجرب ويتطور بنفسه، لكنه لا يثق في معرفته أو تغييراته دون أدلة واختبارات.

16. أولويات التنفيذ التي أوصي بها

هناك ثلاثة أشياء لا أريد أن نؤجلها:

* بناء سجل موحد للمصادر والمهارات والإصدارات منذ البداية.
* بناء Benchmark Engine مبكراً حتى نعرف هل يتطور النظام فعلاً أم يزداد حجمه فقط.
* بناء Autonomous Research Loop قبل بناء واجهة رسومية ضخمة.

الخطوة التنفيذية التالية: تجهيز مستودع EVOLVEX كحزمة هندسية فعلية تشمل الملفات، والـ APIs، والـ schemas، والـ SKILL.md، والـ migrations، والاختبارات، وDocker Compose، ثم تشغيل Phase 0 والتحقق منها قبل الانتقال إلى بناء محرك البحث.

لن أعتبر المعمارية مكتملة التنفيذ حتى يتم اختبار الكود وتشغيل المكونات فعلياً. هذه الوثيقة هي الأساس الهندسي المعتمد للبناء، وليست ادعاءً بأن النظام أصبح يعمل بالفعل.
