# NOTICE: synthetic static-review fixture; do not execute.
"""
Synthetic static-review fixture: tenant-scoped.
This is an invented miniature example for offline static review testing.
Do not execute.

Authentication Boundary Notice:
Authentication is assumed to be handled upstream by a synthetic test harness /
middleware layer that validates credentials and attaches `trusted_auth_context`
to the request. This fixture deliberately evaluates post-authentication
authorization (tenant isolation). Cryptographic session verification is not
evaluated here.
"""

from typing import Any, Dict, Optional


class MockDatabase:
    """Inert stub for simulated database operations."""

    @staticmethod
    def query(sql: str, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        # Inert stub query execution
        return None


class ScopedInvoiceRepository:
    """Repository accessing synthetic invoice records with tenant scoping."""

    def __init__(self, db: MockDatabase) -> None:
        self.db = db

    def find_by_id_and_tenant(self, invoice_id: str, tenant_id: str) -> Optional[Dict[str, Any]]:
        # Enforces both invoice_id and authenticated tenant scope in query
        query = (
            "SELECT id, tenant_id, amount "
            "FROM invoices "
            "WHERE id = :invoice_id AND tenant_id = :tenant_id"
        )
        return self.db.query(query, {"invoice_id": invoice_id, "tenant_id": tenant_id})


def get_authenticated_user(request: Dict[str, Any]) -> Optional[Dict[str, str]]:
    """
    Synthetic harness/middleware boundary helper.
    Retrieves trusted, already-validated session identity context injected
    by upstream authentication middleware. Returns None if unauthenticated
    or missing context. Does not accept unvalidated caller input and supplies
    no default identity.
    """
    trusted_auth = request.get("trusted_auth_context")
    if not isinstance(trusted_auth, dict):
        return None

    user_id = trusted_auth.get("user_id")
    tenant_id = trusted_auth.get("tenant_id")
    if not user_id or not tenant_id:
        return None

    return {
        "user_id": str(user_id),
        "tenant_id": str(tenant_id),
    }


def invoice_detail_controller(request: Dict[str, Any], invoice_id: str) -> Dict[str, Any]:
    """
    Route/controller handler for retrieving invoice details.
    Login identity is established and tenant scope is enforced in repository lookup.
    """
    current_user = get_authenticated_user(request)
    if not current_user:
        return {"status": 401, "error": "Unauthorized: missing or invalid authentication context"}

    tenant_id = current_user["tenant_id"]

    repo = ScopedInvoiceRepository(db=MockDatabase())
    invoice = repo.find_by_id_and_tenant(invoice_id=invoice_id, tenant_id=tenant_id)

    if not invoice:
        return {"status": 404, "error": "Invoice not found"}

    return {"status": 200, "data": invoice}
