"""Template catalog + the fully-built Invoice Approval demonstration project.

The demo is assembled deterministically (no model) so it is always available offline and
showcases every concept type: AI Worker, deterministic Skill, Rule, Human approval,
Knowledge, and Outputs.
"""

from __future__ import annotations

from ..models.enums import (
    ConnectionKind,
    Framework,
    KnowledgeSource,
    ManagerMode,
    OutputFormat,
    OutputProfile,
    RiskTier,
    TriggerKind,
    WorkerType,
)
from ..models.spec import (
    Brain,
    Connection,
    Decision,
    Human,
    IOContract,
    Knowledge,
    Manager,
    Meta,
    Output,
    ProjectSpec,
    RequirementSpec,
    Rule,
    Skill,
    Technology,
    Trigger,
    Worker,
)
from ..projects.repository import slugify
from ..projects.service import _layered_layout
from ..validation.validator import validate_spec

TEMPLATE_CATALOG = [
    {"key": "invoice-approval", "name": "Invoice Approval System",
     "summary": "Extract invoice fields, validate the vendor, gate large amounts behind finance approval, persist, and generate an audit report.",
     "concepts": 8, "highlights": ["AI Worker", "Rule", "Human approval", "Deterministic Skill"], "featured": True},
    {"key": "resume-screener", "name": "Resume Screener",
     "summary": "Upload resumes and a job description; AI scores each candidate, ranks them, and a recruiter approves the shortlist before exporting a CSV.",
     "concepts": 6, "highlights": ["File upload", "AI scoring", "Human approval", "CSV export"], "featured": True},
    {"key": "receipt-scanner", "name": "Receipt Scanner",
     "summary": "Upload receipt photos; a local vision model extracts vendor/amount/date, high-value receipts go to finance approval, and an expense ledger CSV is exported.",
     "concepts": 6, "highlights": ["Vision AI", "Image upload", "Rule", "Human approval"], "featured": True},
    {"key": "research-assistant", "name": "Research Assistant",
     "summary": "Plan a query, search sources, synthesize a cited answer.",
     "concepts": 5, "highlights": ["AI Worker", "Web search Skill", "Knowledge"]},
    {"key": "document-qa", "name": "Document Q&A",
     "summary": "Answer questions grounded in uploaded documents with citations.",
     "concepts": 4, "highlights": ["Knowledge", "AI Worker"]},
    {"key": "customer-support", "name": "Customer Support",
     "summary": "Classify a ticket, retrieve docs, draft a reply, human-approve before send.",
     "concepts": 7, "highlights": ["Rule", "Human approval", "Knowledge"]},
    {"key": "sql-analyst", "name": "SQL Analyst",
     "summary": "Turn a question into SQL, run it read-only, explain the result.",
     "concepts": 5, "highlights": ["Hybrid Worker", "SQL Skill"]},
    {"key": "content-team", "name": "Content Creation Team",
     "summary": "Outline, draft, edit, and fact-check with a coordinating manager.",
     "concepts": 6, "highlights": ["Manager", "Parallel Workers"]},
    {"key": "code-review", "name": "Code Review System",
     "summary": "Diff intake, static checks, AI review, severity ranking.",
     "concepts": 6, "highlights": ["Deterministic Skill", "AI Worker"]},
    {"key": "proposal-generator", "name": "Proposal Generator",
     "summary": "Read an RFP, draft sections, assemble a document.",
     "concepts": 6, "highlights": ["Knowledge", "DOCX Output"]},
    {"key": "agri-assistant", "name": "Local Agriculture Assistant",
     "summary": "Answer farming questions locally with retrieval and simple rules.",
     "concepts": 5, "highlights": ["Knowledge", "Rule"]},
    {"key": "human-approval", "name": "Human Approval Workflow",
     "summary": "A minimal template demonstrating a pause-for-human step and resume.",
     "concepts": 4, "highlights": ["Human approval", "Trigger"]},
]


def build_template(key: str) -> ProjectSpec:
    if key == "invoice-approval":
        return _invoice_approval()
    if key == "resume-screener":
        return _resume_screener()
    if key == "receipt-scanner":
        return _receipt_scanner()
    raise ValueError(f"Template '{key}' is not yet available as a full build.")


def _receipt_scanner() -> ProjectSpec:
    spec = ProjectSpec(
        meta=Meta(
            name="Receipt Scanner",
            slug=slugify("Receipt Scanner"),
            tagline="Read receipt photos with a local vision model and export an expense ledger",
            description=(
                "Upload receipt images. A local vision model (moondream) reads each photo and "
                "extracts vendor, amount and date; receipts over ₹100 go to finance for approval; "
                "the ledger is written to a CSV in Downloads."
            ),
        ),
        requirement=RequirementSpec(
            raw=(
                "Build a local receipt scanner. Accept receipt photos, use a vision model to extract "
                "vendor, amount and date from each, ask finance to approve when the amount is high, "
                "and export an expense ledger as CSV."
            ),
            goal="Extract structured fields from receipt photos and export an approved expense ledger.",
            users=["employee", "finance"],
            inputs=["receipt images"],
            outputs=["expense ledger CSV"],
            business_rules=["receipts over 100 require finance approval"],
            human_approvals=["finance approves high-value receipts"],
            persistence=["expense ledger"],
            deployment="backend-api",
            constraints={"local_only": True, "security": ["images never leave the machine"]},
        ),
        technology=Technology(
            framework=Framework.STATE_MACHINE,
            framework_reason="Vision extraction, an amount threshold branch, and a human approval pause.",
            stack=["fastapi", "pydantic", "sqlite", "ollama"],
            output_profile=OutputProfile.BACKEND_API,
        ),
    )

    trigger = Trigger(name="receipt_upload", display_name="Receipt Upload",
                      description="Upload one or more receipt photos.", kind=TriggerKind.FILE_UPLOAD)
    manager = Manager(name="orchestrator", display_name="Orchestrator",
                      description="Coordinates extraction, the amount check, approval and export.",
                      mode=ManagerMode.DETERMINISTIC, strategy="state-machine")
    extractor = Worker(
        name="receipt_extractor", display_name="Receipt Extraction Worker",
        description="A local vision model reads each receipt image and extracts fields.",
        responsibility="Extract vendor, amount and date from each receipt image.",
        goal="For each receipt photo, return {vendor, amount, date}.",
        category="extraction", worker_type=WorkerType.AI,
        brain=Brain(system_instruction="You read receipt images and extract structured fields accurately."),
    )
    amount_rule = Rule(name="amount_threshold", display_name="Amount > ₹100?",
                       description="High-value receipts require finance approval.",
                       expression="max_amount > 100")
    finance = Human(name="finance_approval", display_name="Finance Approval",
                    description="Finance approves high-value receipts before they hit the ledger.",
                    actions=["approve", "reject", "request revision"])
    ledger = Output(name="expense_ledger", display_name="Expense Ledger",
                    description="The exported expense ledger.", format=OutputFormat.CSV)

    spec.concepts.triggers = [trigger]
    spec.concepts.managers = [manager]
    spec.concepts.workers = [extractor]
    spec.concepts.rules = [amount_rule]
    spec.concepts.humans = [finance]
    spec.concepts.outputs = [ledger]

    def c(src, tgt, kind=ConnectionKind.FLOW, label=None):
        return Connection(source=src.id, target=tgt.id, kind=kind, label=label)

    amount_rule.branch_true = finance.id
    amount_rule.branch_false = ledger.id
    finance.resume_target = ledger.id
    spec.connections = [
        c(trigger, manager),
        c(manager, extractor),
        c(extractor, amount_rule),
        c(amount_rule, finance, ConnectionKind.APPROVAL, "max > 100"),
        c(amount_rule, ledger, ConnectionKind.FLOW, "≤ 100"),
        c(finance, ledger, ConnectionKind.FLOW, "approved"),
    ]
    spec.decisions = [
        Decision(topic="Extraction", decision="Local vision model (moondream) reads receipt images",
                 reason="Reading a photo requires image understanding; it stays fully on-device."),
        Decision(topic="Amount check", decision="Deterministic Rule on the aggregate amount",
                 reason="A threshold comparison must not depend on a language model."),
        Decision(topic="High-value receipts", decision="Finance approval before the ledger",
                 reason="Expenses over the threshold need a human sign-off."),
    ]
    _layered_layout(spec)
    spec.validation = validate_spec(spec)
    return spec


def _resume_screener() -> ProjectSpec:
    spec = ProjectSpec(
        meta=Meta(
            name="Resume Screener",
            slug=slugify("Resume Screener"),
            tagline="Score and rank candidates against a job description, locally",
            description=(
                "Upload resume files and a job description. An AI worker scores each candidate "
                "0-100 with a verdict, a deterministic worker ranks them, a recruiter approves the "
                "shortlist, and the ranked list is written to a CSV in Downloads."
            ),
        ),
        requirement=RequirementSpec(
            raw=(
                "Build a local resume-screening tool. Accept multiple resume files and a job "
                "description. Score each candidate against the job description, rank them, let a "
                "recruiter review the shortlist, and export a ranked CSV."
            ),
            goal="Score, rank and shortlist candidates against a job description.",
            users=["recruiter", "hiring manager"],
            inputs=["resume files", "job description"],
            outputs=["ranked candidate CSV"],
            business_rules=["shortlist candidates scoring >= 70"],
            human_approvals=["recruiter approves the shortlist"],
            persistence=["ranked results"],
            deployment="backend-api",
            constraints={"local_only": True},
        ),
        technology=Technology(
            framework=Framework.STATE_MACHINE,
            framework_reason="A short linear pipeline with one human approval before export.",
            stack=["fastapi", "pydantic", "sqlite", "ollama"],
            output_profile=OutputProfile.BACKEND_API,
        ),
    )

    trigger = Trigger(name="resume_upload", display_name="Resume Upload",
                      description="Recruiter uploads resume files (PDF/TXT) and a job description.",
                      kind=TriggerKind.FILE_UPLOAD)
    manager = Manager(name="orchestrator", display_name="Orchestrator",
                      description="Coordinates scoring, ranking, review and export.",
                      mode=ManagerMode.DETERMINISTIC, strategy="sequential")
    scorer = Worker(
        name="candidate_scorer", display_name="Candidate Scorer",
        description="Scores each resume 0-100 against the job description with a one-line verdict.",
        responsibility="Score and screen each candidate against the job description.",
        goal="For each resume, return a fit score (0-100) and a short verdict.",
        category="evaluation", worker_type=WorkerType.AI,
        brain=Brain(system_instruction="You are a fair, concise technical recruiter. Score candidates "
                    "against the job description and justify briefly."),
    )
    ranker = Worker(
        name="ranker", display_name="Ranker",
        description="Ranks candidates by score, highest first.",
        responsibility="Rank scored candidates and mark the shortlist.",
        goal="Sort candidates by score and assign a rank.",
        category="transformation", worker_type=WorkerType.DETERMINISTIC,
    )
    review = Human(name="recruiter_review", display_name="Recruiter Review",
                   description="Recruiter approves or adjusts the shortlist before export.",
                   actions=["approve", "reject", "request revision"])
    output = Output(name="ranked_candidates", display_name="Ranked Candidates",
                    description="The ranked candidate list.", format=OutputFormat.CSV)

    spec.concepts.triggers = [trigger]
    spec.concepts.managers = [manager]
    spec.concepts.workers = [scorer, ranker]
    spec.concepts.humans = [review]
    spec.concepts.outputs = [output]

    def c(src, tgt, kind=ConnectionKind.FLOW, label=None):
        return Connection(source=src.id, target=tgt.id, kind=kind, label=label)

    review.resume_target = output.id
    spec.connections = [
        c(trigger, manager),
        c(manager, scorer),
        c(scorer, ranker),
        c(ranker, review, ConnectionKind.APPROVAL, "shortlist"),
        c(review, output, ConnectionKind.FLOW, "approved"),
    ]
    spec.decisions = [
        Decision(topic="Scoring", decision="AI worker scores each candidate against the JD",
                 reason="Judging fit requires language understanding of the resume and role."),
        Decision(topic="Ranking", decision="Deterministic sort by score",
                 reason="Ordering by a numeric score is deterministic — no LLM needed."),
        Decision(topic="Shortlist", decision="Recruiter approves before export",
                 reason="Hiring decisions need a human in the loop."),
    ]
    _layered_layout(spec)
    spec.validation = validate_spec(spec)
    return spec


def _invoice_approval() -> ProjectSpec:
    spec = ProjectSpec(
        meta=Meta(
            name="Invoice Approval System",
            slug=slugify("Invoice Approval System"),
            tagline="Local invoice processing with finance approval and audit trail",
            description=(
                "Accepts PDF invoices, extracts fields, validates the vendor, gates amounts "
                "over ₹50,000 behind finance approval, persists results, and generates an audit report."
            ),
        ),
        requirement=RequirementSpec(
            raw=(
                "Build a local invoice-processing application that accepts PDF invoices, extracts "
                "invoice fields, validates the vendor, checks the amount, asks finance for approval "
                "when the value exceeds ₹50,000, stores the result, and generates an audit report."
            ),
            goal="Process PDF invoices and route high-value ones through finance approval.",
            users=["finance analyst", "accounts payable"],
            inputs=["PDF invoice"],
            outputs=["audit report", "persisted invoice record"],
            business_rules=["amount > 50000 requires finance approval"],
            data_sources=["vendor master"],
            integrations=["ERP (optional)"],
            constraints={"local_only": True, "security": ["no external upload of invoices"]},
            human_approvals=["finance approval above ₹50,000"],
            persistence=["invoice results", "audit log"],
            deployment="backend-api",
        ),
        technology=Technology(
            framework=Framework.STATE_MACHINE,
            framework_reason=(
                "The flow branches on an amount threshold and pauses for a human approval before "
                "persistence — a small state machine handles the branch + pause + resume cleanly "
                "without the weight of a full graph framework."
            ),
            stack=["fastapi", "pydantic", "sqlite", "ollama"],
            output_profile=OutputProfile.BACKEND_API,
        ),
    )

    trigger = Trigger(name="invoice_upload", display_name="Invoice Upload",
                      description="A finance user uploads a PDF invoice.",
                      kind=TriggerKind.FILE_UPLOAD)
    manager = Manager(name="orchestrator", display_name="Orchestrator",
                      description="Coordinates extraction, validation, approval and reporting.",
                      mode=ManagerMode.DETERMINISTIC, strategy="state-machine")

    pdf_skill = Skill(name="pdf_parse", display_name="PDF Parse",
                      capability="Extract text/layout from a PDF invoice.",
                      risk=RiskTier.LOW, dry_run_supported=False)
    vendor_skill = Skill(name="vendor_lookup", display_name="Vendor Validation",
                         capability="Check the extracted vendor against the vendor master (read-only).",
                         risk=RiskTier.LOW)
    erp_skill = Skill(name="erp_update", display_name="ERP Update",
                      capability="Write the approved invoice to the ERP system.",
                      risk=RiskTier.HIGH, requires_approval=True, dry_run_supported=True)

    vendor_master = Knowledge(name="vendor_master", display_name="Vendor Master",
                              description="Approved vendors and their identifiers.",
                              source=KnowledgeSource.DB, citations=False)

    extractor = Worker(
        name="invoice_extractor", display_name="Invoice Extraction Worker",
        description="Turns a raw PDF into structured, validated invoice fields.",
        responsibility="Extract vendor, amount, date and line items from a PDF invoice.",
        goal="Given a PDF path, return {vendor, amount, currency, date, line_items} as JSON.",
        category="extraction", worker_type=WorkerType.AI,
        brain=Brain(system_instruction="Extract structured invoice fields from PDF text. Return strict JSON."),
        skills=[pdf_skill.id],
        outputs=IOContract(format="json", validation="strict",
                           schema={"type": "object", "required": ["vendor", "amount"]}),
    )
    vendor_worker = Worker(
        name="vendor_validator", display_name="Vendor Validation Worker",
        description="Confirms the vendor exists and is active.",
        responsibility="Validate the extracted vendor against the vendor master.",
        goal="Return {valid: bool, vendor_id, reason}.",
        category="validation", worker_type=WorkerType.HYBRID,
        brain=Brain(system_instruction="Match the vendor name to the master list; flag mismatches."),
        skills=[vendor_skill.id], knowledge=[vendor_master.id],
    )
    persist_worker = Worker(
        name="persistence", display_name="Persistence Worker",
        description="Stores the invoice result and decision.",
        responsibility="Persist the invoice record and approval decision to the database.",
        goal="Write a durable record; return the stored id.",
        category="persistence", worker_type=WorkerType.DETERMINISTIC,
    )
    audit_worker = Worker(
        name="audit_reporter", display_name="Audit Report Worker",
        description="Generates a human-readable audit report of the decision trail.",
        responsibility="Produce an audit report summarizing extraction, validation and approval.",
        goal="Return a markdown audit report.",
        category="reporting", worker_type=WorkerType.AI,
        brain=Brain(system_instruction="Summarize the invoice decision trail into a clear audit report."),
    )

    amount_rule = Rule(name="amount_threshold", display_name="Amount > ₹50,000?",
                       description="High-value invoices require finance approval.",
                       expression="amount > 50000")
    finance = Human(name="finance_approval", display_name="Finance Approval",
                    description="Finance approves or rejects high-value invoices.",
                    actions=["approve", "reject", "request revision"])

    audit_output = Output(name="audit_report", display_name="Audit Report",
                          description="The generated audit report.", format=OutputFormat.MARKDOWN)
    record_output = Output(name="invoice_record", display_name="Invoice Record",
                           description="The persisted invoice + decision.", format=OutputFormat.DB)

    spec.concepts.triggers = [trigger]
    spec.concepts.managers = [manager]
    spec.concepts.skills = [pdf_skill, vendor_skill, erp_skill]
    spec.concepts.knowledge = [vendor_master]
    spec.concepts.workers = [extractor, vendor_worker, persist_worker, audit_worker]
    spec.concepts.rules = [amount_rule]
    spec.concepts.humans = [finance]
    spec.concepts.outputs = [audit_output, record_output]

    # Wire the flow.
    def c(src, tgt, kind=ConnectionKind.FLOW, label=None):
        return Connection(source=src.id, target=tgt.id, kind=kind, label=label)

    amount_rule.branch_true = finance.id
    amount_rule.branch_false = persist_worker.id
    finance.resume_target = persist_worker.id

    spec.connections = [
        c(trigger, manager),
        c(manager, extractor),
        c(extractor, vendor_worker),
        c(vendor_worker, amount_rule),
        c(amount_rule, finance, ConnectionKind.APPROVAL, "amount > 50000"),
        c(amount_rule, persist_worker, ConnectionKind.FLOW, "≤ 50000"),
        c(finance, persist_worker, ConnectionKind.FLOW, "approved"),
        c(persist_worker, audit_worker),
        c(persist_worker, record_output),
        c(audit_worker, audit_output),
    ]

    spec.decisions = [
        Decision(topic="Amount check", decision="Implemented as a deterministic Rule",
                 reason="A threshold comparison must not depend on a language model."),
        Decision(topic="Finance approval", decision="Human approval before persistence",
                 reason="High-value invoices carry financial risk and need human sign-off."),
        Decision(topic="ERP update", decision="High-risk Skill, disabled by default, approval required",
                 reason="Writing to an external system is an irreversible external mutation."),
        Decision(topic="Vendor validation", decision="Deterministic lookup, not an AI Worker",
                 reason="Matching against a known list is a database lookup, not reasoning."),
    ]

    _layered_layout(spec)
    spec.validation = validate_spec(spec)
    return spec
