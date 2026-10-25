"""Единый интерфейс агентных инструментов (Agent Tools Interface).

Реализует инструменты:
- search_news (поиск по внешним новостям)
- search_bank_analytics (поиск по аналитике Альфа-Банка)
- get_company_profile (профиль компании с признаками)
- get_counterparties (граф контрагентов и платежей компании)

Поддерживает экспорт спецификаций для LLM (OpenAI Function Calling) и автоматическое
логирование каждого вызова в таблицу tool_calls (критерии 11-12 ТЗ хакатона).
"""

from __future__ import annotations

import logging
import time
from typing import Any

from sqlalchemy.orm import Session

from ..models import ToolCall
from .graph import build_company_graph
from .profile import build_company_profile
from .search import search_bank_analytics, search_news

logger = logging.getLogger(__name__)

# Спецификации инструментов в формате OpenAI Function Calling для ИИ-агента
AGENT_TOOLS_SPEC = [
    {
        "type": "function",
        "function": {
            "name": "search_news",
            "description": "Поиск по базе актуальных внешних новостей с фильтрацией по отрасли и темам.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Ключевые слова для поиска (например, 'ключевая ставка', 'экспорт стали')",
                    },
                    "industry": {
                        "type": "string",
                        "description": "Отрасль компании (например, 'Металлургия', 'Сельское хозяйство')",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Количество результатов (по умолчанию 5)",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_bank_analytics",
            "description": "Поиск экспертной позиции и рекомендаций в отчетах Центра макроэкономических исследований Альфа-Банка.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Тема или вопрос (например, 'прогноз ставки 14%', 'доходности бондов', 'рынок труда')",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Количество выдержек (по умолчанию 3)",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_company_profile",
            "description": "Получение полного профиля компании: ОКВЭД, выручка, масштаб, закредитованность, ВЭД и страны торговли.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company_id": {
                        "type": "string",
                        "description": "Идентификатор компании (например, 'U_STEEL_01')",
                    },
                },
                "required": ["company_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_counterparties",
            "description": "Получение ключевых контрагентов компании из графа платежей, объемов транзакций и связанных компаний группы.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company_id": {
                        "type": "string",
                        "description": "Идентификатор компании",
                    },
                },
                "required": ["company_id"],
            },
        },
    },
]


def get_agent_tools_spec() -> list[dict[str, Any]]:
    """Возвращает перечень инструментов в формате OpenAI Function Calling."""
    return AGENT_TOOLS_SPEC


def execute_tool(
    db: Session,
    tool_name: str,
    args: dict[str, Any],
    run_id: str | None = None,
    step_no: int = 1,
) -> dict[str, Any]:
    """Единая точка вызова инструментов с замером задержки и трассировкой в БД."""
    start_time = time.perf_counter()
    result: Any = None
    source_ids: list[str] = []

    try:
        if tool_name == "search_news":
            query = args.get("query", "")
            industry = args.get("industry")
            limit = int(args.get("limit") or 5)
            news_items = search_news(db, query=query, industry=industry, limit=limit)
            source_ids = [item["id"] for item in news_items]
            result = news_items

        elif tool_name == "search_bank_analytics":
            query = args.get("query", "")
            limit = int(args.get("limit") or 3)
            bank_items = search_bank_analytics(db, query=query, limit=limit)
            source_ids = [item["id"] for item in bank_items]
            result = bank_items

        elif tool_name == "get_company_profile":
            company_id = args.get("company_id", "")
            profile = build_company_profile(db, company_id)
            result = profile.model_dump() if profile else {"error": "Компания не найдена"}

        elif tool_name == "get_counterparties":
            company_id = args.get("company_id", "")
            graph = build_company_graph(db, company_id)
            result = graph.model_dump() if graph else {"error": "Граф компании не найден"}

        else:
            result = {"error": f"Неизвестный инструмент: {tool_name}"}

    except Exception as exc:
        logger.error("Ошибка при выполнении инструмента %s: %s", tool_name, exc)
        result = {"error": str(exc)}

    latency_ms = int((time.perf_counter() - start_time) * 1000)

    # Логирование в таблицу tool_calls для трассировки агента (критерий 11-12 ТЗ)
    if run_id:
        try:
            tool_call = ToolCall(
                run_id=run_id,
                step_no=step_no,
                tool_name=tool_name,
                args=args,
                output_summary={"items_count": len(result) if isinstance(result, list) else 1},
                source_ids=source_ids,
                latency_ms=latency_ms,
            )
            db.add(tool_call)
            db.commit()
        except Exception as exc:
            logger.warning("Не удалось сохранить ToolCall в БД: %s", exc)

    return {
        "tool_name": tool_name,
        "result": result,
        "latency_ms": latency_ms,
        "source_ids": source_ids,
    }
