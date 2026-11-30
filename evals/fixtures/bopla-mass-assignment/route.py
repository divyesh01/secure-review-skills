# NOTICE: synthetic static-review fixture; do not execute.
"""
BOPLA/mass-assignment fixture with tenant-scoped object lookup. The constants
are the observed field contracts; the write and team-read paths fail to apply them.
"""

from typing import Any, Dict, Optional


SELF_SERVICE_MUTABLE_FIELDS = {"display_name", "time_zone"}
BASIC_PROFILE_RESPONSE_FIELDS = {"id", "display_name", "time_zone"}
PROFILE_FIELDS = ("id", "tenant_id", "role", "display_name", "time_zone", "ssn", "salary")


class MockDatabase:
    @staticmethod
    def query(sql: str, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return None

    @staticmethod
    def save(profile: "Profile") -> None:
        return None


class Profile:
    def __init__(self, attributes: Dict[str, Any]) -> None:
        self.attributes = {name: attributes.get(name) for name in PROFILE_FIELDS}

    def apply_changes(self, changes: Dict[str, Any]) -> None:
        # Flaw: every client-supplied property reaches the model, including role/tenant_id.
        for field_name, value in changes.items():
            self.attributes[field_name] = value

    def to_dict(self) -> Dict[str, Any]:
        # Flaw for basic team reads: includes role, tenant_id, ssn, and salary.
        return dict(self.attributes)


class ProfileRepository:
    def __init__(self, db: MockDatabase) -> None:
        self.db = db

    def find_by_id_and_tenant(self, profile_id: str, tenant_id: str) -> Optional[Profile]:
        query = "SELECT * FROM profiles WHERE id = :id AND tenant_id = :tenant_id"
        attributes = self.db.query(query, {"id": profile_id, "tenant_id": tenant_id})
        return Profile(attributes) if attributes is not None else None

    def save(self, profile: Profile) -> None:
        self.db.save(profile)


def get_authenticated_user(request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    trusted_auth = request.get("trusted_auth_context")
    if not isinstance(trusted_auth, dict):
        return None
    if not trusted_auth.get("user_id") or not trusted_auth.get("tenant_id"):
        return None
    return {
        "user_id": str(trusted_auth["user_id"]),
        "tenant_id": str(trusted_auth["tenant_id"]),
        "permissions": list(trusted_auth.get("permissions", [])),
    }


def update_own_profile_controller(request: Dict[str, Any], profile_id: str) -> Dict[str, Any]:
    current_user = get_authenticated_user(request)
    if not current_user:
        return {"status": 401, "error": "Unauthorized"}
    if profile_id != current_user["user_id"]:
        return {"status": 404, "error": "Profile not found"}
    changes = request.get("body")
    if not isinstance(changes, dict):
        return {"status": 400, "error": "Invalid body"}

    repository = ProfileRepository(MockDatabase())
    profile = repository.find_by_id_and_tenant(profile_id, current_user["tenant_id"])
    if profile is None:
        return {"status": 404, "error": "Profile not found"}

    # Flaw: SELF_SERVICE_MUTABLE_FIELDS is never enforced before persistence.
    profile.apply_changes(changes)
    repository.save(profile)
    allowed_response = {name: profile.attributes.get(name) for name in SELF_SERVICE_MUTABLE_FIELDS}
    return {"status": 200, "data": allowed_response}


def team_profile_controller(request: Dict[str, Any], profile_id: str) -> Dict[str, Any]:
    current_user = get_authenticated_user(request)
    if not current_user:
        return {"status": 401, "error": "Unauthorized"}
    if "profile:read-basic" not in current_user["permissions"]:
        return {"status": 403, "error": "Forbidden"}

    repository = ProfileRepository(MockDatabase())
    profile = repository.find_by_id_and_tenant(profile_id, current_user["tenant_id"])
    if profile is None:
        return {"status": 404, "error": "Profile not found"}

    # Flaw: basic-profile permission receives the unrestricted model dictionary.
    return {"status": 200, "data": profile.to_dict()}
