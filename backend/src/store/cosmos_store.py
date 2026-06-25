"""Cosmos DB CoachStore — durable, keyless (managed identity).

Implements the same protocol/semantics as ``InMemoryCoachStore`` over three containers
(``sessions``, ``actions``, ``messages``) partitioned by ``/user_id``. The azure-cosmos SDK is
imported lazily so the offline suite runs without it. Authentication is keyless: managed identity
in deployment (``AZURE_CLIENT_ID``), else ``DefaultAzureCredential`` for local dev.

Queries always include the partition key (``user_id``); open-actions and recent-summaries queries
are bounded. Close is idempotent via a deterministic action id.
"""

from __future__ import annotations

import os

from .base import (
    Action,
    CoachStore,
    Message,
    Session,
    deterministic_action_id,
    _now,
)


class CosmosCoachStore(CoachStore):
    def __init__(self, endpoint: str | None = None, database: str | None = None) -> None:
        self.endpoint = endpoint or os.environ["COSMOS_ENDPOINT"]
        self.database_name = database or os.environ.get("COSMOS_DATABASE", "execcoach")
        self._client = None
        self._containers: dict = {}

    def _build_credential(self):
        client_id = os.environ.get("AZURE_CLIENT_ID")
        if client_id:
            from azure.identity import ManagedIdentityCredential

            return ManagedIdentityCredential(client_id=client_id)
        from azure.identity import DefaultAzureCredential

        return DefaultAzureCredential()

    def _container(self, name: str):
        if self._client is None:
            from azure.cosmos import CosmosClient

            self._client = CosmosClient(self.endpoint, credential=self._build_credential())
            self._db = self._client.get_database_client(self.database_name)
        if name not in self._containers:
            self._containers[name] = self._db.get_container_client(name)
        return self._containers[name]

    # --- sessions ----------------------------------------------------------------------

    def create_session(self, user_id, *, stance, mood, conversation_id) -> Session:
        session = Session(
            user_id=user_id, stance=stance, mood=mood, foundry_conversation_id=conversation_id
        )
        doc = session.to_dict()
        doc["id"] = session.session_id
        self._container("sessions").create_item(doc)
        return session

    def _read_session_doc(self, user_id, session_id) -> dict | None:
        from azure.cosmos import exceptions

        try:
            return self._container("sessions").read_item(item=session_id, partition_key=user_id)
        except exceptions.CosmosResourceNotFoundError:
            return None

    def get_session(self, user_id, session_id) -> Session | None:
        doc = self._read_session_doc(user_id, session_id)
        return _session_from_doc(doc) if doc else None

    def list_sessions(self, user_id, *, limit=50) -> list[Session]:
        query = "SELECT * FROM c WHERE c.user_id = @u ORDER BY c.seq DESC OFFSET 0 LIMIT @n"
        items = self._container("sessions").query_items(
            query=query,
            parameters=[{"name": "@u", "value": user_id}, {"name": "@n", "value": limit}],
            partition_key=user_id,
        )
        return [_session_from_doc(d) for d in items]

    # --- messages ----------------------------------------------------------------------

    def record_message(self, user_id, session_id, *, role, text, tags=None) -> None:
        doc = self._read_session_doc(user_id, session_id)
        if doc is None:
            raise KeyError("session not found")
        turn_index = doc.get("message_count", 0)
        message = Message(
            user_id=user_id, session_id=session_id, role=role, text=text,
            turn_index=turn_index, tags=tags or [],
        )
        mdoc = message.to_dict()
        mdoc["id"] = f"{session_id}-{turn_index}"
        self._container("messages").create_item(mdoc)
        doc["message_count"] = turn_index + 1
        self._container("sessions").replace_item(item=session_id, body=doc)

    def get_messages(self, user_id, session_id) -> list[Message]:
        query = "SELECT * FROM c WHERE c.user_id = @u AND c.session_id = @s ORDER BY c.turn_index ASC"
        items = self._container("messages").query_items(
            query=query,
            parameters=[{"name": "@u", "value": user_id}, {"name": "@s", "value": session_id}],
            partition_key=user_id,
        )
        return [
            Message(
                user_id=d["user_id"], session_id=d["session_id"], role=d["role"], text=d["text"],
                turn_index=d["turn_index"], created_at=d.get("created_at", 0.0), tags=d.get("tags", []),
            )
            for d in items
        ]

    # --- close / actions ---------------------------------------------------------------

    def close_session_once(self, user_id, session_id, *, commitment_text):
        doc = self._read_session_doc(user_id, session_id)
        if doc is None:
            raise KeyError("session not found")
        action_id = deterministic_action_id(session_id)
        if doc.get("close_status") == "closed" and doc.get("commitment_action_id"):
            existing = self._container("actions").read_item(
                item=doc["commitment_action_id"], partition_key=user_id
            )
            return _session_from_doc(doc), _action_from_doc(existing)

        action = Action(user_id=user_id, session_id=session_id, text=commitment_text, action_id=action_id)
        adoc = action.to_dict()
        adoc["id"] = action_id
        self._container("actions").upsert_item(adoc)

        doc["ended_at"] = _now()
        doc["close_status"] = "closed"
        doc["commitment_action_id"] = action_id
        self._container("sessions").replace_item(item=session_id, body=doc)
        return _session_from_doc(doc), action

    def close_session_no_commitment(self, user_id, session_id) -> Session:
        doc = self._read_session_doc(user_id, session_id)
        if doc is None:
            raise KeyError("session not found")
        if doc.get("close_status") != "closed":
            doc["ended_at"] = _now()
            doc["close_status"] = "closed"
            self._container("sessions").replace_item(item=session_id, body=doc)
        return _session_from_doc(doc)

    def update_summary(self, user_id, session_id, *, summary, title, status) -> None:
        doc = self._read_session_doc(user_id, session_id)
        if doc is None:
            return
        doc["summary"] = summary
        if title:
            doc["title"] = title
        doc["summary_status"] = status
        self._container("sessions").replace_item(item=session_id, body=doc)

    def list_open_actions(self, user_id, *, limit=5) -> list[Action]:
        query = (
            "SELECT * FROM c WHERE c.user_id = @u AND c.status = 'open' "
            "ORDER BY c.seq DESC OFFSET 0 LIMIT @n"
        )
        items = self._container("actions").query_items(
            query=query,
            parameters=[{"name": "@u", "value": user_id}, {"name": "@n", "value": limit}],
            partition_key=user_id,
        )
        return [_action_from_doc(d) for d in items]

    def list_recent_summaries(self, user_id, *, limit=3) -> list[str]:
        query = (
            "SELECT c.summary FROM c WHERE c.user_id = @u AND c.close_status = 'closed' "
            "AND IS_DEFINED(c.summary) AND c.summary != null ORDER BY c.seq DESC OFFSET 0 LIMIT @n"
        )
        items = self._container("sessions").query_items(
            query=query,
            parameters=[{"name": "@u", "value": user_id}, {"name": "@n", "value": limit}],
            partition_key=user_id,
        )
        return [d["summary"] for d in items if d.get("summary")]

    def mark_action_done(self, user_id, action_id) -> Action | None:
        from azure.cosmos import exceptions

        try:
            doc = self._container("actions").read_item(item=action_id, partition_key=user_id)
        except exceptions.CosmosResourceNotFoundError:
            return None
        doc["status"] = "done"
        doc["updated_at"] = _now()
        self._container("actions").replace_item(item=action_id, body=doc)
        return _action_from_doc(doc)

    def reset_user(self, user_id) -> None:
        for name in ("messages", "actions", "sessions"):
            container = self._container(name)
            ids = container.query_items(
                query="SELECT c.id FROM c WHERE c.user_id = @u",
                parameters=[{"name": "@u", "value": user_id}],
                partition_key=user_id,
            )
            for item in list(ids):
                container.delete_item(item=item["id"], partition_key=user_id)


def _session_from_doc(d: dict) -> Session:
    return Session(
        user_id=d["user_id"],
        session_id=d.get("session_id") or d["id"],
        foundry_conversation_id=d.get("foundry_conversation_id"),
        stance=d.get("stance", "mentor"),
        mood=d.get("mood", "balanced"),
        created_at=d.get("created_at", 0.0),
        ended_at=d.get("ended_at"),
        title=d.get("title", "Untitled session"),
        summary=d.get("summary"),
        summary_status=d.get("summary_status", "pending"),
        close_status=d.get("close_status", "open"),
        commitment_action_id=d.get("commitment_action_id"),
        message_count=d.get("message_count", 0),
        seq=d.get("seq", 0),
    )


def _action_from_doc(d: dict) -> Action:
    return Action(
        user_id=d["user_id"],
        session_id=d["session_id"],
        text=d["text"],
        action_id=d.get("action_id") or d["id"],
        status=d.get("status", "open"),
        created_at=d.get("created_at", 0.0),
        updated_at=d.get("updated_at", 0.0),
        seq=d.get("seq", 0),
    )
