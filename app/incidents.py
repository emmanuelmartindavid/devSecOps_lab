import json
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from .auth import current_user, require_roles
from .models import Incident, IncidentEvent, User

router = APIRouter(prefix="/incidents", tags=["incidents"])
Reader = Annotated[User, Depends(current_user)]
Writer = Annotated[User, Depends(require_roles("admin", "analyst"))]
Severity = Literal["low", "medium", "high", "critical"]
Status = Literal["open", "investigating", "resolved"]


class IncidentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    severity: Severity


class IncidentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str | None
    severity: str
    status: str
    assignee_id: int | None
    created_at: datetime


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actor_id: int
    action: str
    detail: str
    created_at: datetime


class StatusChange(BaseModel):
    status: Status


class Assignment(BaseModel):
    assignee_id: int | None = Field(ge=1, le=2147483647)


def find_incident(session, incident_id, lock=False):
    statement = select(Incident).where(Incident.id == incident_id)
    if lock:
        statement = statement.with_for_update()
    incident = session.scalar(statement)
    if incident is None:
        raise HTTPException(404, "Incident not found")
    return incident


def audit(session, incident, actor, action, detail):
    session.add(IncidentEvent(incident_id=incident.id, actor_id=actor.id,
                              action=action, detail=json.dumps(detail)))


@router.post("", response_model=IncidentRead, status_code=201)
def create_incident(data: IncidentCreate, request: Request, user: Writer):
    if not data.title.strip():
        raise HTTPException(422, "Title must not be blank")
    with request.app.state.session_factory.begin() as session:
        incident = Incident(**data.model_dump(), status="open")
        session.add(incident)
        session.flush()
        audit(session, incident, user, "created", {"severity": incident.severity})
        return IncidentRead.model_validate(incident)


@router.get("", response_model=list[IncidentRead])
def list_incidents(request: Request, user: Reader,
                   status: Status | None = None, severity: Severity | None = None,
                   limit: Annotated[int, Query(ge=1, le=100)] = 20,
                   offset: Annotated[int, Query(ge=0)] = 0):
    statement = select(Incident)
    if status is not None:
        statement = statement.where(Incident.status == status)
    if severity is not None:
        statement = statement.where(Incident.severity == severity)
    with request.app.state.session_factory() as session:
        return [IncidentRead.model_validate(item) for item in session.scalars(
            statement.order_by(Incident.id.desc()).offset(offset).limit(limit))]


@router.get("/{incident_id}", response_model=IncidentRead)
def get_incident(incident_id: int, request: Request, user: Reader):
    with request.app.state.session_factory() as session:
        return IncidentRead.model_validate(find_incident(session, incident_id))


@router.patch("/{incident_id}/status", response_model=IncidentRead)
def change_status(incident_id: int, data: StatusChange, request: Request, user: Writer):
    with request.app.state.session_factory.begin() as session:
        incident = find_incident(session, incident_id, lock=True)
        previous = incident.status
        if previous == "resolved" and data.status == "open":
            if user.role != "admin":
                raise HTTPException(403, "Only admins can reopen incidents")
        elif (previous, data.status) not in {("open", "investigating"), ("investigating", "resolved")}:
            raise HTTPException(409, "Invalid status transition")
        incident.status = data.status
        audit(session, incident, user, "status_changed", {"from": previous, "to": data.status})
        return IncidentRead.model_validate(incident)


@router.patch("/{incident_id}/assignee", response_model=IncidentRead)
def assign_incident(incident_id: int, data: Assignment, request: Request, user: Writer):
    with request.app.state.session_factory.begin() as session:
        incident = find_incident(session, incident_id, lock=True)
        if data.assignee_id is not None:
            assignee = session.get(User, data.assignee_id)
            if assignee is None or assignee.role not in {"admin", "analyst"}:
                raise HTTPException(422, "Assignee must be an admin or analyst")
        previous = incident.assignee_id
        incident.assignee_id = data.assignee_id
        audit(session, incident, user, "assigned", {"from": previous, "to": data.assignee_id})
        return IncidentRead.model_validate(incident)


@router.get("/{incident_id}/events", response_model=list[EventRead])
def incident_history(incident_id: int, request: Request, user: Reader,
                     limit: Annotated[int, Query(ge=1, le=100)] = 50,
                     offset: Annotated[int, Query(ge=0)] = 0):
    with request.app.state.session_factory() as session:
        find_incident(session, incident_id)
        statement = select(IncidentEvent).where(IncidentEvent.incident_id == incident_id)
        return [EventRead.model_validate(event) for event in session.scalars(
            statement.order_by(IncidentEvent.id).offset(offset).limit(limit))]
