"""Общие JSON-схемы команды (договорённость ТЗ, раздел 14.1).

Эти Pydantic-модели — единый контракт между бекендом, ML и фронтом:
профиль компании, новость/событие, интерпретация, трейс.
Разделяют: подтверждённые факты / позицию банка / вывод модели.
"""
from typing import Literal

from pydantic import BaseModel, Field, field_validator


# ---------- Профиль компании ----------

class CompanyFeatures(BaseModel):
    """Признаки компании, влияющие на значимость новостей."""
    industry_okved_code: str | None = None
    industry_okved_name: str | None = None
    revenue: float | None = None
    scale_gradation: str | None = None          # из числа работников
    business_stage: str | None = None           # ECO_MARK_LABEL
    age_gradation: str | None = None
    region: str | None = None
    city: str | None = None
    has_loans: bool = False                     # кредитные продукты
    has_leasing: bool = False
    has_deposits: bool = False
    has_guarantees: bool = False
    has_factoring: bool = False
    has_rko: bool = False
    has_payroll: bool = False
    is_exporter_importer: bool = False          # FTS_FLAG
    foreign_trade_countries: list[str] = Field(default_factory=list)
    group_size: int = 1                         # число компаний в GROUP_ID
    top_counterparties: list[str] = Field(default_factory=list)


class CompanyProfile(BaseModel):
    company_id: str
    features: CompanyFeatures
    confidence: dict[str, float] = Field(default_factory=dict)  # уверенность по признакам


# ---------- Новость / материал / событие ----------

class SourceRef(BaseModel):
    source_id: str
    source_type: Literal["news", "bank_analytics", "client_data"]
    title: str | None = None
    url: str | None = None
    published_at: str | None = None


class NewsItem(BaseModel):
    news_id: str
    title: str
    text: str
    url: str | None = None
    published_at: str | None = None
    source_name: str | None = None
    industries: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    event_type: str | None = None               # ставка, санкции, цены на сырьё, ...


class RankedEvent(BaseModel):
    event_id: str
    cluster: list[NewsItem] = Field(default_factory=list)  # дедуплицированные новости одного события
    relevance_score: float = 0.0
    matched_features: list[str] = Field(default_factory=list)  # признаки компании, сработавшие в матче
    bank_analytics_refs: list[SourceRef] = Field(default_factory=list)


# ---------- Интерпретация (6 блоков раздела 5 ТЗ) ----------

class Claim(BaseModel):
    """Один вывод с привязкой к источникам и типом происхождения."""
    text: str
    origin: Literal["fact", "bank_position", "ai_inference"]  # факт / банк / AI
    source_refs: list[SourceRef] = Field(default_factory=list)
    confidence: float | None = None


class Interpretation(BaseModel):
    event_id: str
    company_id: str
    what_happened: list[Claim] = Field(default_factory=list)
    why_important: list[Claim] = Field(default_factory=list)
    consequences: list[Claim] = Field(default_factory=list)   # риски и возможности
    suggested_actions: list[Claim] = Field(default_factory=list)
    bank_assessment: list[Claim] = Field(default_factory=list)
    basis: list[SourceRef] = Field(default_factory=list)      # на чём основан вывод
    trace_id: str | None = None


class InterpretationFollowupRequest(BaseModel):
    """Request body for a contextual follow-up about an event."""
    company_id: str
    question: str = Field(min_length=1, max_length=1000)
    previous_trace_id: str | None = Field(default=None, max_length=64)

    @field_validator("question")
    @classmethod
    def normalize_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("question must not be blank")
        return value


# ---------- Трейс ----------

class TraceStep(BaseModel):
    step_no: int
    tool_name: str
    args: dict = Field(default_factory=dict)
    output_summary: dict = Field(default_factory=dict)
    source_ids: list[str] = Field(default_factory=list)
    cost_rub: float | None = None
    latency_ms: int | None = None


class Trace(BaseModel):
    run_id: str
    company_id: str | None = None
    kind: str
    status: str
    steps: list[TraceStep] = Field(default_factory=list)
    used_features: list[str] = Field(default_factory=list)
    used_sources: list[SourceRef] = Field(default_factory=list)
    total_cost_rub: float = 0.0


# ---------- HTTP API ----------

class LoginRequest(BaseModel):
    login: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    login: str
    role: str
    company_id: str | None = None
    display_name: str | None = None


class SelectCompanyRequest(BaseModel):
    company_id: str


class CompanyListItem(BaseModel):
    company_id: str
    okved_code: str | None = None
    okved_name: str | None = None
    region: str | None = None
    city: str | None = None
    revenue: float | None = None
    cl_type: str | None = None
    group_id: str | None = None


class Counterparty(BaseModel):
    company_id: str
    direction: Literal["outgoing", "incoming"]
    pay_amt: float | None = None
    pay_cnt: int | None = None
    okved_name: str | None = None
    region: str | None = None


class CompanyGraph(BaseModel):
    company_id: str
    group_id: str | None = None
    group_companies: list[str] = Field(default_factory=list)
    counterparties: list[Counterparty] = Field(default_factory=list)
    linked_via_persons: list[str] = Field(default_factory=list)


class IngestResult(BaseModel):
    companies: int
    persons: int
    payments: int
    news_articles: int = 0
    bank_materials: int = 0
    users_seeded: int = 0


class FeedResponse(BaseModel):
    company_id: str
    events: list[RankedEvent] = Field(default_factory=list)
    note: str | None = None


class BriefingEvent(BaseModel):
    event_id: str
    title: str
    relevance_score: float
    event_type: str | None = None
    published_at: str | None = None
    url: str | None = None


class BriefingProduct(BaseModel):
    name: str
    reason: str


class CompanyBriefing(BaseModel):
    company_id: str
    generated_at: str
    summary: str
    top_events: list[BriefingEvent] = Field(default_factory=list)
    key_risks: list[str] = Field(default_factory=list)
    urgent_actions: list[str] = Field(default_factory=list)
    focus_products: list[BriefingProduct] = Field(default_factory=list)
    share_text: str


class AgentRunCreate(BaseModel):
    run_id: str | None = None
    company_id: str | None = None
    kind: str = "feed"
    request: dict = Field(default_factory=dict)


class ToolCallCreate(BaseModel):
    step_no: int
    tool_name: str
    args: dict = Field(default_factory=dict)
    output_summary: dict = Field(default_factory=dict)
    source_ids: list[str] = Field(default_factory=list)
    tokens_prompt: int | None = None
    tokens_completion: int | None = None
    cost_rub: float | None = None
    latency_ms: int | None = None


class AgentRunFinish(BaseModel):
    status: str = "done"
    result: dict = Field(default_factory=dict)
