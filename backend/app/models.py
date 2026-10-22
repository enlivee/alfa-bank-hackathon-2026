"""ORM-модели: данные кейса + пользователи + трассировка."""
import enum
from datetime import datetime

from sqlalchemy import (BigInteger, DateTime, Enum, Float, ForeignKey, Index,
                        Integer, String, Text, func)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


# ---------- Данные кейса ----------

class Company(Base):
    __tablename__ = "companies"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # SYNTHETIC_U
    org_type: Mapped[str | None] = mapped_column(String(64))
    okfs_name: Mapped[str | None] = mapped_column(String(128))
    company_age_gradation: Mapped[str | None] = mapped_column(String(64))
    eco_mark_label: Mapped[str | None] = mapped_column(String(64))  # стадия бизнеса
    okved_code: Mapped[str | None] = mapped_column(String(16), index=True)
    okved_name: Mapped[str | None] = mapped_column(Text)
    negative_mark: Mapped[str | None] = mapped_column(String(16))
    workers_fns_gradation: Mapped[str | None] = mapped_column(String(64))
    workers_spark_gradation: Mapped[str | None] = mapped_column(String(64))
    cl_type: Mapped[str | None] = mapped_column(String(32))  # действующий/потенциальный
    prod_rko: Mapped[str | None] = mapped_column(String(8))
    prod_gar: Mapped[str | None] = mapped_column(String(8))
    prod_loa: Mapped[str | None] = mapped_column(String(8))  # кредитные продукты
    prod_lea: Mapped[str | None] = mapped_column(String(8))
    prod_dep: Mapped[str | None] = mapped_column(String(8))
    prod_zpp: Mapped[str | None] = mapped_column(String(8))
    factoring_mark: Mapped[str | None] = mapped_column(String(8))
    fts_flag: Mapped[str | None] = mapped_column(String(8))
    fts_country: Mapped[str | None] = mapped_column(String(128))  # ВЭД-страна
    revenue: Mapped[float | None] = mapped_column(Float)
    group_id: Mapped[str | None] = mapped_column(String(64), index=True)
    city: Mapped[str | None] = mapped_column(String(128))
    region: Mapped[str | None] = mapped_column(String(128), index=True)


class Person(Base):
    """Связь физлица с компанией. Один SYNTHETIC_F может относиться к нескольким юрлицам."""
    __tablename__ = "persons"
    __table_args__ = (Index("ix_persons_person", "id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # SYNTHETIC_F
    company_id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    city_name: Mapped[str | None] = mapped_column(String(128))
    rc_name: Mapped[str | None] = mapped_column(String(128))


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (Index("ix_payments_pair", "payer_id", "beneficiary_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payer_id: Mapped[str] = mapped_column(String(64), index=True)
    beneficiary_id: Mapped[str] = mapped_column(String(64), index=True)
    pay_amt: Mapped[float | None] = mapped_column(Float)
    pay_cnt: Mapped[int | None] = mapped_column(BigInteger)


# ---------- Пользователи и роли (сервис для людей, не юрлиц) ----------

class Role(str, enum.Enum):
    owner = "owner"              # собственник
    ceo = "ceo"
    cfo = "cfo"                  # финдиректор
    chief_accountant = "chief_accountant"
    treasurer = "treasurer"      # казначей
    c_level = "c_level"
    other = "other"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    login: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    display_name: Mapped[str | None] = mapped_column(String(256))
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.other)
    company_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("companies.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


# ---------- Трассировка / журналирование (критерии 11–12, безопасность) ----------

class AgentRun(Base):
    """Один прогон агентной логики (инсайт/ответ на вопрос)."""
    __tablename__ = "agent_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # uuid
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"))
    company_id: Mapped[str | None] = mapped_column(String(64), index=True)
    kind: Mapped[str] = mapped_column(String(32))  # feed | interpretation | chat
    status: Mapped[str] = mapped_column(String(32), default="running")  # running|done|error
    request: Mapped[dict | None] = mapped_column(JSONB)
    result: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)

    steps: Mapped[list["ToolCall"]] = relationship(back_populates="run")


class ToolCall(Base):
    """Журнал обращений агента к инструментам и LLM — основа трассировки."""
    __tablename__ = "tool_calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64), ForeignKey("agent_runs.id"), index=True)
    step_no: Mapped[int] = mapped_column(Integer)
    tool_name: Mapped[str] = mapped_column(String(64))  # search_news, get_company_profile, llm, ...
    args: Mapped[dict | None] = mapped_column(JSONB)
    output_summary: Mapped[dict | None] = mapped_column(JSONB)  # укрупнённо, без чувствительных данных
    source_ids: Mapped[list | None] = mapped_column(JSONB)  # id новостей/материалов, повлиявших на вывод
    tokens_prompt: Mapped[int | None] = mapped_column(Integer)
    tokens_completion: Mapped[int | None] = mapped_column(Integer)
    cost_rub: Mapped[float | None] = mapped_column(Float)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    run: Mapped[AgentRun] = relationship(back_populates="steps")


class AuditLog(Base):
    """Журнал действий пользователей (вход, смена клиента, ingest)."""
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(Integer, index=True)
    action: Mapped[str] = mapped_column(String(64), index=True)
    resource: Mapped[str | None] = mapped_column(String(256))
    extra: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


# ---------- Источники для бекендера 2 (заготовки таблиц) ----------

class NewsArticle(Base):
    __tablename__ = "news_articles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[str | None] = mapped_column(String(64), index=True)
    source_name: Mapped[str | None] = mapped_column(String(256))
    industries: Mapped[list | None] = mapped_column(JSONB)
    topics: Mapped[list | None] = mapped_column(JSONB)
    event_type: Mapped[str | None] = mapped_column(String(128), index=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class BankMaterial(Base):
    __tablename__ = "bank_materials"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    origin_file: Mapped[str | None] = mapped_column(String(512))
    published_at: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
