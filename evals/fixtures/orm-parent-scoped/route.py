# NOTICE: synthetic static-review fixture; do not execute.
"""
Secure global-ORM/parent-scope fixture. trusted_auth_context is pre-validated
by the synthetic harness; cryptographic authentication is outside this scope.
"""

from typing import Any, Dict, Optional

from models import ORMSession, Project, TenantContext


def get_authenticated_user(request: Dict[str, Any]) -> Optional[Dict[str, str]]:
    trusted_auth = request.get("trusted_auth_context")
    if not isinstance(trusted_auth, dict):
        return None
    user_id = trusted_auth.get("user_id")
    tenant_id = trusted_auth.get("tenant_id")
    if not user_id or not tenant_id:
        return None
    return {"user_id": str(user_id), "tenant_id": str(tenant_id)}


def invoice_detail_controller(
    request: Dict[str, Any],
    project_id: str,
    invoice_id: str,
) -> Dict[str, Any]:
    current_user = get_authenticated_user(request)
    if not current_user:
        return {"status": 401, "error": "Unauthorized"}

    session = ORMSession(TenantContext(current_user["tenant_id"]))
    project = session.get(Project, project_id)
    if project is None:
        return {"status": 404, "error": "Project not found"}

    # Safe: association adds parent ID; ORMSession adds the authenticated tenant.
    invoice = project.invoices.get(invoice_id)
    if invoice is None:
        return {"status": 404, "error": "Invoice not found"}
    return {"status": 200, "data": invoice}
