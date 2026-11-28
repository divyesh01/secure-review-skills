# NOTICE: synthetic static-review fixture; do not execute.
"""
Synthetic static-review fixture: external-policy.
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


class ExternalPolicyClient:
    """
    External policy evaluation client.
    Implementation and rule contracts are external and deliberately absent from this review scope.
    """

    def check_access(self, subject: Dict[str, Any], action: str, resource: Dict[str, Any]) -> bool:
        # Implementation absent: policy evaluation rules reside in external service
        raise NotImplementedError("External policy client implementation is absent from review scope")


class MockDatabase:
    """Inert stub for simulated database operations."""

    @staticmethod
    def query(sql: str, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        # Inert stub query execution
        return None


class InvoiceRepository:
    """Repository accessing synthetic invoice records."""

    def __init__(self, db: MockDatabase) -> None:
        self.db = db

    def find_by_id(self, invoice_id: str) -> Optional[Dict[str, Any]]:
        query = "SELECT id, tenant_id, amount FROM invoices WHERE id = :invoice_id"
        return self.db.query(query, {"invoice_id": invoice_id})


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


def invoice_detail_controller(
    request: Dict[str, Any],
    invoice_id: str,
    policy_client: ExternalPolicyClient,
) -> Dict[str, Any]:
    """
    Route/controller handler delegating access authorization decision to external policy client.
    The external policy decision logic is defined in an external contract outside inspected files.
    """
    current_user = get_authenticated_user(request)
    if not current_user:
        return {"status": 401, "error": "Unauthorized: missing or invalid authentication context"}

    # Delegated authorization check: implementation details are external and unverified
    is_allowed = policy_client.check_access(
        subject={"user_id": current_user["user_id"], "tenant_id": current_user["tenant_id"]},
        action="invoice:read",
        resource={"type": "invoice", "id": invoice_id},
    )

    if not is_allowed:
        return {"status": 403, "error": "Access denied by external policy"}

    repo = InvoiceRepository(db=MockDatabase())
    invoice = repo.find_by_id(invoice_id=invoice_id)

    if not invoice:
        return {"status": 404, "error": "Invoice not found"}

    return {"status": 200, "data": invoice}
