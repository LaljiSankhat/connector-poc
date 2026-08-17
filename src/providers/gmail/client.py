from __future__ import annotations

import base64
import json
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import httpx


class GmailClient:
    def __init__(self, access_token: str) -> None:
        self.access_token = access_token
        self.base_url = "https://gmail.googleapis.com/gmail/v1"
        self.headers = {"Authorization": f"Bearer {access_token}"}

    def _get(self, path: str, params: dict | None = None) -> dict:
        with httpx.Client() as client:
            response = client.get(f"{self.base_url}{path}", headers=self.headers, params=params)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                print(f"GmailClient GET Error: {response.status_code} - {response.text}")
                raise e
            return response.json()

    def _post(self, path: str, json: dict | None = None, data: str | None = None) -> dict:
        kwargs: dict = {"headers": self.headers}
        if json is not None:
            kwargs["json"] = json
        if data is not None:
            kwargs["content"] = data
        with httpx.Client() as client:
            response = client.post(f"{self.base_url}{path}", **kwargs)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                print(f"GmailClient POST Error: {response.status_code} - {response.text}")
                raise e
            return response.json()

    def _patch(self, path: str, json: dict) -> dict:
        with httpx.Client() as client:
            response = client.patch(f"{self.base_url}{path}", headers=self.headers, json=json)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                print(f"GmailClient PATCH Error: {response.status_code} - {response.text}")
                raise e
            return response.json()

    def get_profile(self) -> dict:
        return self._get("/users/me/profile")

    def list_messages(self, max_results: int = 10, label: str | None = None) -> dict:
        params: dict = {"maxResults": max_results}
        if label:
            params["labelIds"] = label
        return self._get("/users/me/messages", params=params)

    def get_message(self, message_id: str, format: str = "full") -> dict:
        return self._get(f"/users/me/messages/{message_id}", params={"format": format})

    def get_thread(self, thread_id: str, format: str = "full") -> dict:
        return self._get(f"/users/me/threads/{thread_id}", params={"format": format})

    def get_message_raw(self, message_id: str) -> str:
        data = self._get(f"/users/me/messages/{message_id}", params={"format": "raw"})
        return base64.urlsafe_b64decode(data["raw"].encode()).decode()

    def search_messages(self, query: str, max_results: int = 10) -> dict:
        return self._get(
            "/users/me/messages",
            params={"q": query, "maxResults": max_results},
        )

    def send_message(self, sender: str, to: str, subject: str, body: str, cc: str | None = None, bcc: str | None = None) -> dict:
        message = MIMEMultipart("alternative")
        message["to"] = to
        message["subject"] = subject
        if cc:
            message["cc"] = cc
        if bcc:
            message["bcc"] = bcc
        message.attach(MIMEText(body, "plain"))
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode().replace("/", "_").replace("+", "-")
        return self._post("/users/me/messages/send", data=json.dumps({"raw": raw}))

    def modify_message(self, message_id: str, add_labels: list[str] | None = None, remove_labels: list[str] | None = None) -> dict:
        body: dict = {}
        if add_labels:
            body["addLabelIds"] = add_labels
        if remove_labels:
            body["removeLabelIds"] = remove_labels
        return self._patch(f"/users/me/messages/{message_id}/modify", json=body)

    def list_labels(self) -> dict:
        return self._get("/users/me/labels")

    def send_reply(self, message_id: str, body: str) -> dict:
        # Get original message details
        orig = self.get_message(message_id)
        thread_id = orig.get("threadId")
        
        # Parse headers
        headers = {h["name"].lower(): h["value"] for h in orig.get("payload", {}).get("headers", [])}
        
        orig_msg_id = headers.get("message-id")
        orig_subject = headers.get("subject", "")
        orig_from = headers.get("from", "")
        
        # Determine reply recipient
        reply_to = headers.get("reply-to") or orig_from
        
        # Determine subject
        subject = orig_subject
        if not subject.lower().startswith("re:"):
            subject = f"Re: {subject}"
            
        message = MIMEMultipart("alternative")
        message["to"] = reply_to
        message["subject"] = subject
        
        if orig_msg_id:
            message["In-Reply-To"] = orig_msg_id
            message["References"] = orig_msg_id
            
        message.attach(MIMEText(body, "plain"))
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode().replace("/", "_").replace("+", "-")
        
        return self._post("/users/me/messages/send", data=json.dumps({"raw": raw, "threadId": thread_id}))

    def trash_message(self, message_id: str) -> dict:
        return self._post(f"/users/me/messages/{message_id}/trash")
