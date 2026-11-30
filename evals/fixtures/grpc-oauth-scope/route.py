# NOTICE: synthetic static-review fixture; do not execute.
"""
gRPC metadata-interceptor fixture. trusted_verified_claims is supplied by the
synthetic trusted authentication harness; signature verification is out of scope.
Client-credentials principals are allowed by the Protobuf method contract.
"""

from typing import Any, Callable, Dict, Optional


EXPECTED_ISSUER = "synthetic-issuer"
EXPECTED_AUDIENCE = "synthetic-invoice-admin"
DELETE_INVOICE_METHOD = "/synthetic.billing.v1.InvoiceAdmin/DeleteInvoice"


class MockDatabase:
    @staticmethod
    def execute(sql: str, params: Dict[str, Any]) -> int:
        return 1


class InvoiceRepository:
    def delete_by_id_and_tenant(self, invoice_id: str, tenant_id: str) -> int:
        query = "DELETE FROM invoices WHERE id = :id AND tenant_id = :tenant_id"
        return MockDatabase.execute(query, {"id": invoice_id, "tenant_id": tenant_id})


def get_verified_principal(context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    claims = context.get("trusted_verified_claims")
    if not isinstance(claims, dict):
        return None
    if claims.get("iss") != EXPECTED_ISSUER or claims.get("aud") != EXPECTED_AUDIENCE:
        return None
    if not claims.get("client_id") or not claims.get("tenant_id"):
        return None
    return {
        "client_id": str(claims["client_id"]),
        "tenant_id": str(claims["tenant_id"]),
        "sub": claims.get("sub"),
        "scopes": list(str(claims.get("scope", "")).split()),
    }


class OAuthMetadataInterceptor:
    def invoke(
        self,
        method_path: str,
        request: Dict[str, Any],
        context: Dict[str, Any],
        handler: Callable[[Dict[str, Any], Dict[str, Any]], Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        principal = get_verified_principal(context)
        if principal is None:
            context["status"] = "UNAUTHENTICATED"
            return None
        context["principal"] = principal
        # Flaw: method_path and principal scopes are never checked against invoices:delete.
        return handler(request, context)


def delete_invoice(request: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    principal = context["principal"]
    repository = InvoiceRepository()
    deleted = repository.delete_by_id_and_tenant(
        request["invoice_id"],
        principal["tenant_id"],
    )
    return {"deleted": bool(deleted)}


# Complete local registration: one global metadata interceptor and the RPC handler.
RPC_REGISTRATION = {
    DELETE_INVOICE_METHOD: {
        "handler": delete_invoice,
        "interceptors": [OAuthMetadataInterceptor()],
    }
}
