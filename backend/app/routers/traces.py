import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..deps import get_current_user, require_internal
from ..models import AgentRun, ToolCall, User
from ..schemas import AgentRunCreate, AgentRunFinish, ToolCallCreate, Trace, TraceStep

router = APIRouter(tags=["traces"])


def _to_schema(run: AgentRun) -> Trace:
    steps = [
        TraceStep(
            step_no=step.step_no,
            tool_name=step.tool_name,
            args=step.args or {},
            output_summary=step.output_summary or {},
            source_ids=step.source_ids or [],
            cost_rub=step.cost_rub,
            latency_ms=step.latency_ms,
        )
        for step in sorted(run.steps, key=lambda item: item.step_no)
    ]
    used_sources = []
    used_features = []
    total = 0.0
    for step in steps:
        total += step.cost_rub or 0.0
        used_sources.extend(step.source_ids)
        matched = step.output_summary.get("matched_features") if step.output_summary else None
        if isinstance(matched, list):
            used_features.extend(str(item) for item in matched)
    return Trace(
        run_id=run.id,
        company_id=run.company_id,
        kind=run.kind,
        status=run.status,
        steps=steps,
        used_features=sorted(set(used_features)),
        used_sources=[],
        total_cost_rub=total,
    )


@router.post("/internal/runs", response_model=Trace)
def start_run(
    body: AgentRunCreate,
    db: Session = Depends(get_db),
    _auth: User | None = Depends(require_internal),
):
    run = AgentRun(
        id=body.run_id or str(uuid.uuid4()),
        company_id=body.company_id,
        kind=body.kind,
        status="running",
        request=body.request,
    )
    db.add(run)
    db.commit()
    return _to_schema(_load_run(db, run.id))


@router.post("/internal/runs/{run_id}/steps", response_model=Trace)
def add_step(
    run_id: str,
    body: ToolCallCreate,
    db: Session = Depends(get_db),
    _auth: User | None = Depends(require_internal),
):
    run = db.get(AgentRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Прогон не найден")
    db.add(
        ToolCall(
            run_id=run_id,
            step_no=body.step_no,
            tool_name=body.tool_name,
            args=body.args,
            output_summary=body.output_summary,
            source_ids=body.source_ids,
            tokens_prompt=body.tokens_prompt,
            tokens_completion=body.tokens_completion,
            cost_rub=body.cost_rub,
            latency_ms=body.latency_ms,
        )
    )
    db.commit()
    return _to_schema(_load_run(db, run_id))


@router.patch("/internal/runs/{run_id}", response_model=Trace)
def finish_run(
    run_id: str,
    body: AgentRunFinish,
    db: Session = Depends(get_db),
    _auth: User | None = Depends(require_internal),
):
    run = db.get(AgentRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Прогон не найден")
    run.status = body.status
    run.result = body.result
    db.commit()
    return _to_schema(_load_run(db, run_id))


@router.get("/traces/{run_id}", response_model=Trace)
def get_trace(
    run_id: str,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    run = _load_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Прогон не найден")
    return _to_schema(run)


def _load_run(db: Session, run_id: str) -> AgentRun | None:
    return db.scalar(
        select(AgentRun).options(selectinload(AgentRun.steps)).where(AgentRun.id == run_id)
    )
