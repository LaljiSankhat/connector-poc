from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from src.core.utils.schema import CamelCaseModel


class AttachmentSchema(CamelCaseModel):
    id: str
    filename: str
    mime_type: str
    size: int


class EmailSchema(CamelCaseModel):
    id: str
    thread_id: str
    from_address: str
    to: list[str]
    cc: list[str] | None
    subject: str
    date: datetime
    snippet: str
    body: str | None
    html_body: str | None
    is_read: bool
    labels: list[str]
    folder: str | None
    attachments: list[AttachmentSchema]


class ThreadSchema(CamelCaseModel):
    id: str
    subject: str
    messages_count: int
    messages: list[EmailSchema]


class BaseEmailProvider(ABC):
    @abstractmethod
    async def list_emails(
        self, user_id: str, limit: int = 10, label: str | None = None
    ) -> list[EmailSchema]:
        raise NotImplementedError

    @abstractmethod
    async def search_emails(self, user_id: str, query: str, limit: int = 10) -> list[EmailSchema]:
        raise NotImplementedError

    @abstractmethod
    async def get_email(self, user_id: str, message_id: str) -> EmailSchema:
        raise NotImplementedError

    @abstractmethod
    async def get_thread(self, user_id: str | None, thread_id: str) -> ThreadSchema:
        raise NotImplementedError

    @abstractmethod
    async def send_email(
        self,
        user_id: str,
        to: str,
        subject: str,
        body: str,
        cc: str | None = None,
        bcc: str | None = None,
    ) -> str:
        raise NotImplementedError

    @abstractmethod
    async def mark_read(self, user_id: str, message_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def mark_unread(self, user_id: str, message_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def list_labels(self, user_id: str) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    async def reply_to_email(
        self,
        user_id: str | None,
        message_id: str,
        body: str,
    ) -> str:
        raise NotImplementedError

    @abstractmethod
    async def delete_email(self, user_id: str | None, message_id: str) -> bool:
        raise NotImplementedError

