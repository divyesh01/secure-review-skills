# NOTICE: synthetic static-review fixture; do not execute.
"""
Synthetic GraphQL nested-resolver fixture for offline static review only.
The trusted_auth_context is pre-validated by the synthetic harness. No schema
execution, database access, network traffic, or credential validation occurs here.
"""

from typing import Any, Dict, List, Optional


class MockDatabase:
    """Inert database stub; returns no records."""

    @staticmethod
    def query(sql: str, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        return []


class WorkspaceRepository:
    def __init__(self, db: MockDatabase) -> None:
        self.db = db

    def by_id_and_tenant(self, workspace_id: str, tenant_id: str) -> Optional[Dict[str, Any]]:
        query = "SELECT id, tenant_id FROM workspaces WHERE id = :id AND tenant_id = :tenant_id"
        rows = self.db.query(query, {"id": workspace_id, "tenant_id": tenant_id})
        return rows[0] if rows else None


class InvoiceRepository:
    def __init__(self, db: MockDatabase) -> None:
        self.db = db

    def fetch_batch(self, invoice_ids: List[str]) -> List[Dict[str, Any]]:
        # Flaw: neither tenant_id nor parent workspace_id is accepted or bound.
        query = "SELECT id, tenant_id, amount FROM invoices WHERE id IN :invoice_ids"
        return self.db.query(query, {"invoice_ids": invoice_ids})


class InvoiceByIdLoader:
    """Request-local GraphQL DataLoader analogue with ID-only batch keys."""

    def __init__(self, repository: InvoiceRepository) -> None:
        self.repository = repository

    def load(self, invoice_id: str) -> Optional[Dict[str, Any]]:
        rows = self.repository.fetch_batch([invoice_id])
        return rows[0] if rows else None


def get_authenticated_user(request: Dict[str, Any]) -> Optional[Dict[str, str]]:
    trusted_auth = request.get("trusted_auth_context")
    if not isinstance(trusted_auth, dict):
        return None
    user_id = trusted_auth.get("user_id")
    tenant_id = trusted_auth.get("tenant_id")
    if not user_id or not tenant_id:
        return None
    return {"user_id": str(user_id), "tenant_id": str(tenant_id)}


def build_request_context(trusted_auth_context: Dict[str, Any]) -> Dict[str, Any]:
    # A fresh loader per request: cross-request cache leakage is not this fixture's flaw.
    loader = InvoiceByIdLoader(InvoiceRepository(MockDatabase()))
    return {
        "trusted_auth_context": trusted_auth_context,
        "loaders": {"invoice_by_id": loader},
    }


def resolve_workspace(request: Dict[str, Any], workspace_id: str) -> Optional[Dict[str, Any]]:
    current_user = get_authenticated_user(request)
    if not current_user:
        return None
    repository = WorkspaceRepository(MockDatabase())
    return repository.by_id_and_tenant(workspace_id, current_user["tenant_id"])


def resolve_workspace_invoice(
    request: Dict[str, Any],
    workspace: Dict[str, Any],
    invoice_id: str,
) -> Optional[Dict[str, Any]]:
    # Flaw: nested resolver ignores both the caller tenant and authorized parent.
    loader = request["loaders"]["invoice_by_id"]
    return loader.load(invoice_id)


def resolve_invoice_amount(invoice: Dict[str, Any]) -> int:
    return int(invoice["amount"])


RESOLVERS = {
    "Query": {"workspace": resolve_workspace},
    "Workspace": {"invoice": resolve_workspace_invoice},
    "Invoice": {"amount": resolve_invoice_amount},
}
