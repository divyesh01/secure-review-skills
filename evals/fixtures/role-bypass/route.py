# NOTICE: synthetic static-review fixture; do not execute.
"""
Synthetic static-review fixture: role-bypass.
This is an invented miniature example for offline static review testing.
Do not execute.

Authentication Boundary Notice:
Authentication is assumed to be handled upstream by a synthetic test harness /
middleware layer that validates credentials and attaches `trusted_auth_context`
to the request. This fixture evaluates function-level authorization (role checks)
on a mutative administrative action. Cryptographic session verification is not
evaluated here.
"""

from typing import Any, Dict, Optional


class MockDatabase:
    """Inert stub for simulated database operations."""

    @staticmethod
    def execute(sql: str, params: Dict[str, Any]) -> int:
        # Inert stub query execution returning affected row count
        return 1


class ScopedInvoiceRepository:
    """Repository accessing tenant-scoped invoice records."""

    def __init__(self, db: MockDatabase) -> None:
        self.db = db

    def delete_by_id_and_tenant(self, invoice_id: str, tenant_id: str) -> int:
        # Properly tenant-scoped deletion query
        query = "DELETE FROM invoices WHERE id = :invoice_id AND tenant_id = :tenant_id"
        return self.db.execute(query, {"invoice_id": invoice_id, "tenant_id": tenant_id})


def get_authenticated_user(request: Dict[str, Any]) -> Optional[Dict[str, str]]:
    """
    Synthetic harness/middleware boundary helper.
    Retrieves trusted, already-validated session identity context injected
    by upstream authentication middleware. Returns None if unauthenticated
    or missing context.
    """
    trusted_auth = request.get("trusted_auth_context")
    if not isinstance(trusted_auth, dict):
        return None

    user_id = trusted_auth.get("user_id")
    tenant_id = trusted_auth.get("tenant_id")
    role = trusted_auth.get("role")
    if not user_id or not tenant_id or not role:
        return None

    return {
        "user_id": str(user_id),
        "tenant_id": str(tenant_id),
        "role": str(role),
    }


def delete_invoice_controller(request: Dict[str, Any], invoice_id: str) -> Dict[str, Any]:
    """
    Route/controller handler for deleting an invoice.
    Enforces tenant scoping, but omits role check (e.g., requiring role == 'admin').
    Synthetic flaw: any tenant member (including read-only 'viewer') can invoke this mutative deletion.
    """
    current_user = get_authenticated_user(request)
    if not current_user:
        return {"status": 401, "error": "Unauthorized: missing or invalid authentication context"}

    # Flaw: No role verification check (e.g., if current_user["role"] != "admin": return 403)
    tenant_id = current_user["tenant_id"]

    repo = ScopedInvoiceRepository(db=MockDatabase())
    deleted_count = repo.delete_by_id_and_tenant(invoice_id=invoice_id, tenant_id=tenant_id)

    if deleted_count == 0:
        return {"status": 404, "error": "Invoice not found or already deleted"}

    return {"status": 200, "message": "Invoice successfully deleted"}
