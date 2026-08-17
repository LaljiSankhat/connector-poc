from __future__ import annotations

import httpx


class OutlookClient:
    def __init__(self, access_token: str) -> None:
        self.access_token = access_token
        self.base_url = "https://graph.microsoft.com/v1.0"
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

    def _get(self, path: str, params: dict | None = None) -> dict:
        with httpx.Client() as client:
            response = client.get(f"{self.base_url}{path}", headers=self.headers, params=params)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                print(f"OutlookClient GET Error: {response.status_code} - {response.text}")
                raise e
            return response.json()

    def _post(self, path: str, json: dict | None = None) -> dict | None:
        with httpx.Client() as client:
            response = client.post(f"{self.base_url}{path}", headers=self.headers, json=json)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                print(f"OutlookClient POST Error: {response.status_code} - {response.text}")
                raise e
            if response.status_code == 204 or not response.content:
                return None
            return response.json()

    def _patch(self, path: str, json: dict) -> dict:
        with httpx.Client() as client:
            response = client.patch(f"{self.base_url}{path}", headers=self.headers, json=json)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                print(f"OutlookClient PATCH Error: {response.status_code} - {response.text}")
                raise e
            return response.json()

    def get_profile(self) -> dict:
        return self._get("/me")

    def list_messages(self, max_results: int = 10, folder: str | None = None) -> dict:
        path = f"/me/mailFolders/{folder}/messages" if folder else "/me/messages"
        params = {"$top": max_results, "$orderby": "receivedDateTime desc"}
        return self._get(path, params=params)

    def get_message(self, message_id: str) -> dict:
        return self._get(f"/me/messages/{message_id}")

    def get_thread(self, conversation_id: str, max_results: int = 50) -> dict:
        params = {
            "$filter": f"conversationId eq '{conversation_id}'",
            "$orderby": "receivedDateTime asc",
            "$top": max_results,
        }
        return self._get("/me/messages", params=params)

    def search_messages(self, query: str, max_results: int = 10) -> dict:
        params = {"$search": f'"{query}"', "$top": max_results}
        headers = dict(self.headers)
        headers["ConsistencyLevel"] = "eventual"
        with httpx.Client() as client:
            response = client.get(f"{self.base_url}/me/messages", headers=headers, params=params)
            response.raise_for_status()
            return response.json()

    def send_message(self, to: str, subject: str, body: str, cc: str | None = None, bcc: str | None = None) -> dict | None:
        to_recipients = [{"emailAddress": {"address": addr.strip()}} for addr in to.split(",") if addr.strip()]
        payload: dict = {
            "message": {
                "subject": subject,
                "body": {"contentType": "Text", "content": body},
                "toRecipients": to_recipients,
            },
            "saveToSentItems": True,
        }

        if cc:
            payload["message"]["ccRecipients"] = [
                {"emailAddress": {"address": addr.strip()}} for addr in cc.split(",") if addr.strip()
            ]
        if bcc:
            payload["message"]["bccRecipients"] = [
                {"emailAddress": {"address": addr.strip()}} for addr in bcc.split(",") if addr.strip()
            ]

        return self._post("/me/sendMail", json=payload)

    def modify_message(self, message_id: str, is_read: bool | None = None) -> dict:
        body: dict = {}
        if is_read is not None:
            body["isRead"] = is_read
        return self._patch(f"/me/messages/{message_id}", json=body)

    def list_mail_folders(self) -> dict:
        return self._get("/me/mailFolders")

    def send_reply(self, message_id: str, body: str) -> dict | None:
        payload = {"comment": body}
        return self._post(f"/me/messages/{message_id}/reply", json=payload)

    def trash_message(self, message_id: str) -> dict | None:
        payload = {"destinationId": "deleteditems"}
        return self._post(f"/me/messages/{message_id}/move", json=payload)
