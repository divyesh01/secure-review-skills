# NOTICE: synthetic static-review fixture; do not execute.
"""
Inert ORM analogue showing a mandatory global tenant filter and a scoped
parent association. No external ORM or database dependency is used.
"""

from typing import Any, Dict, Optional


class TenantContext:
    def __init__(self, tenant_id: str) -> None:
        self.tenant_id = tenant_id


class MockDatabase:
    @staticmethod
    def fetch_one(model: type, predicates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return None


class ORMSession:
    """Every query receives the authenticated global tenant criterion."""

    def __init__(self, tenant_context: TenantContext) -> None:
        self.tenant_context = tenant_context
        self.driver = MockDatabase()

    def query(self, model: type, predicates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        effective_predicates = dict(predicates)
        effective_predicates["tenant_id"] = self.tenant_context.tenant_id
        return self.driver.fetch_one(model, effective_predicates)

    def get(self, model: type, object_id: str) -> Optional[Any]:
        record = self.query(model, {"id": object_id})
        if record is None:
            return None
        if model is Project:
            return Project(self, str(record["id"]), str(record["tenant_id"]))
        return record


class ScopedInvoiceAssociation:
    """Child lookup preserves parent ID and the session's global tenant filter."""

    def __init__(self, parent: "Project") -> None:
        if parent.tenant_id != parent.session.tenant_context.tenant_id:
            raise ValueError("Parent and session tenant contexts differ")
        self.parent = parent

    def get(self, invoice_id: str) -> Optional[Dict[str, Any]]:
        return self.parent.session.query(
            Invoice,
            {"id": invoice_id, "project_id": self.parent.id},
        )


class Project:
    def __init__(self, session: ORMSession, project_id: str, tenant_id: str) -> None:
        self.session = session
        self.id = project_id
        self.tenant_id = tenant_id

    @property
    def invoices(self) -> ScopedInvoiceAssociation:
        return ScopedInvoiceAssociation(self)


class Invoice:
    pass
