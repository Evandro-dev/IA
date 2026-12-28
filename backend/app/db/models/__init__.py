"""Import all aggregates before using Base.metadata, including in Alembic."""

from app.db.base import Base
from app.db.models.accounts import Account, Email, Profile
from app.db.models.audit import Audit
from app.db.models.conversations import Conversation, Message
from app.db.models.deletion import AccountDeletion
from app.db.models.identities import ExternalIdentity
from app.db.models.mail import Attempt, MailEvent, Outbox
from app.db.models.memory import Memory, Summary
from app.db.models.projects import Project
from app.db.models.recovery import RecoveryEmail
from app.db.models.registration import Acceptance, Challenge, PendingSignup
from app.db.models.resources import Resource
from app.db.models.runs import Run
from app.db.models.sessions import Session
from app.db.models.tasks import Task

metadata = Base.metadata

__all__ = [
    "Acceptance",
    "Account",
    "AccountDeletion",
    "Attempt",
    "Audit",
    "Challenge",
    "Conversation",
    "Email",
    "ExternalIdentity",
    "MailEvent",
    "Memory",
    "Message",
    "Outbox",
    "PendingSignup",
    "Profile",
    "Project",
    "RecoveryEmail",
    "Resource",
    "Run",
    "Session",
    "Summary",
    "Task",
    "metadata",
]
