# app/services/keycloak_admin.py
"""
Keycloak Admin API Service

Provides methods for interacting with Keycloak Admin REST API for user management,
role assignment, and other administrative operations.
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Optional

import httpx

log = logging.getLogger(__name__)

# Configuration
KEYCLOAK_SERVER_URL = os.getenv("KEYCLOAK_SERVER_URL", "").rstrip("/")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "supervity")
KEYCLOAK_ADMIN_USERNAME = os.getenv("KEYCLOAK_ADMIN_USERNAME", "admin")
KEYCLOAK_ADMIN_PASSWORD = os.getenv("KEYCLOAK_ADMIN_PASSWORD", "admin")
KEYCLOAK_CLIENT_ID = os.getenv("KEYCLOAK_CLIENT_ID")
KEYCLOAK_CLIENT_SECRET = os.getenv("KEYCLOAK_CLIENT_SECRET")


def get_approved_domains() -> list[str]:
    """
    Returns list of approved email domains that get instant 'user' role.
    Reads from environment variable dynamically (updated by admin settings).
    """
    # Read dynamically to pick up changes from admin settings
    domains_str = os.getenv("APPROVED_EMAIL_DOMAINS", "supervity.ai")
    return [d.strip().lower() for d in domains_str.split(",") if d.strip()]


def is_approved_domain(email: str) -> bool:
    """Check if email belongs to an approved domain."""
    if not email or "@" not in email:
        return False
    domain = email.split("@")[1].lower()
    return domain in get_approved_domains()


class KeycloakAdminService:
    """
    Service class for Keycloak Admin REST API operations.

    Provides methods for:
    - User creation and management
    - Role assignment and removal
    - User approval workflow
    """

    def __init__(self):
        self._admin_token: Optional[str] = None
        self._token_expiry: Optional[datetime] = None

    @property
    def admin_api_url(self) -> str:
        """Base URL for Keycloak Admin API."""
        return f"{KEYCLOAK_SERVER_URL}/admin/realms/{KEYCLOAK_REALM}"

    async def _get_admin_token(self) -> str:
        """
        Get an admin access token for Keycloak Admin API.
        Uses password grant with the master realm's admin-cli client.
        Admin users authenticate through the master realm.
        Caches the token until it expires.
        """
        # Check if we have a valid cached token
        if self._admin_token and self._token_expiry:
            if datetime.utcnow() < self._token_expiry - timedelta(seconds=30):
                return self._admin_token

        # Admin authentication happens through the master realm
        token_url = f"{KEYCLOAK_SERVER_URL}/realms/master/protocol/openid-connect/token"

        async with httpx.AsyncClient() as client:
            # Use password grant with admin-cli client (always available in master realm)
            data = {
                "grant_type": "password",
                "client_id": "admin-cli",
                "username": KEYCLOAK_ADMIN_USERNAME,
                "password": KEYCLOAK_ADMIN_PASSWORD,
            }

            response = await client.post(token_url, data=data)

            if response.status_code != 200:
                log.error(f"Failed to get admin token: {response.text}")
                raise Exception(f"Failed to authenticate with Keycloak: {response.text}")

            token_data = response.json()
            self._admin_token = token_data["access_token"]
            expires_in = token_data.get("expires_in", 300)
            self._token_expiry = datetime.utcnow() + timedelta(seconds=expires_in)

            return self._admin_token

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> httpx.Response:
        """Make an authenticated request to Keycloak Admin API."""
        token = await self._get_admin_token()
        url = f"{self.admin_api_url}{endpoint}"

        async with httpx.AsyncClient() as client:
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            }

            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                json=json_data,
                params=params,
            )

            return response

    async def create_user(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        email_verified: bool = False,
    ) -> dict:
        """
        Create a new user in Keycloak.

        Args:
            email: User's email (also used as username)
            password: User's password
            first_name: User's first name
            last_name: User's last name
            email_verified: Whether the email is pre-verified

        Returns:
            dict with user_id and role assigned

        Raises:
            Exception if user creation fails
        """
        user_data = {
            "username": email,
            "email": email,
            "firstName": first_name,
            "lastName": last_name,
            "enabled": True,
            "emailVerified": email_verified,
            "credentials": [
                {
                    "type": "password",
                    "value": password,
                    "temporary": False,
                }
            ],
        }

        response = await self._make_request("POST", "/users", json_data=user_data)

        if response.status_code == 409:
            raise Exception("A user with this email already exists")

        if response.status_code != 201:
            log.error(f"Failed to create user: {response.text}")
            raise Exception(f"Failed to create user: {response.text}")

        # Get the user ID from the Location header
        location = response.headers.get("Location", "")
        user_id = location.split("/")[-1]

        # Determine role based on email domain
        role_to_assign = "user" if is_approved_domain(email) else "pending"

        # Assign the appropriate role
        await self.assign_role(user_id, role_to_assign)

        # Note: Email verification is disabled (no SMTP configured)
        # Users are created with emailVerified=False but don't receive verification emails
        # Admins can manually verify users if needed

        return {
            "user_id": user_id,
            "email": email,
            "role": role_to_assign,
            "requires_approval": role_to_assign == "pending",
        }

    async def get_user_by_id(self, user_id: str) -> Optional[dict]:
        """Get a user by their ID."""
        response = await self._make_request("GET", f"/users/{user_id}")

        if response.status_code == 404:
            return None

        if response.status_code != 200:
            raise Exception(f"Failed to get user: {response.text}")

        return response.json()

    async def get_user_by_email(self, email: str) -> Optional[dict]:
        """Get a user by their email address."""
        response = await self._make_request("GET", "/users", params={"email": email, "exact": "true"})

        if response.status_code != 200:
            raise Exception(f"Failed to search users: {response.text}")

        users = response.json()
        return users[0] if users else None

    async def get_all_users(
        self,
        first: int = 0,
        max_results: int = 100,
    ) -> list[dict]:
        """Get all users with pagination."""
        response = await self._make_request(
            "GET", "/users", params={"first": first, "max": max_results}
        )

        if response.status_code != 200:
            raise Exception(f"Failed to get users: {response.text}")

        return response.json()

    async def get_user_roles(self, user_id: str) -> list[dict]:
        """Get all realm roles assigned to a user."""
        response = await self._make_request("GET", f"/users/{user_id}/role-mappings/realm")

        if response.status_code != 200:
            raise Exception(f"Failed to get user roles: {response.text}")

        return response.json()

    async def get_users_by_role(self, role_name: str) -> list[dict]:
        """Get all users who have a specific role."""
        # First, get the role to get its ID
        role = await self._get_role(role_name)
        if not role:
            return []

        response = await self._make_request("GET", f"/roles/{role_name}/users")

        if response.status_code != 200:
            raise Exception(f"Failed to get users by role: {response.text}")

        return response.json()

    async def _get_role(self, role_name: str) -> Optional[dict]:
        """Get a realm role by name."""
        response = await self._make_request("GET", f"/roles/{role_name}")

        if response.status_code == 404:
            return None

        if response.status_code != 200:
            raise Exception(f"Failed to get role: {response.text}")

        return response.json()

    async def assign_role(self, user_id: str, role_name: str) -> bool:
        """Assign a realm role to a user."""
        role = await self._get_role(role_name)
        if not role:
            raise Exception(f"Role '{role_name}' not found")

        response = await self._make_request(
            "POST",
            f"/users/{user_id}/role-mappings/realm",
            json_data=[role],
        )

        if response.status_code not in [200, 204]:
            raise Exception(f"Failed to assign role: {response.text}")

        log.info(f"Assigned role '{role_name}' to user {user_id}")
        return True

    async def remove_role(self, user_id: str, role_name: str) -> bool:
        """Remove a realm role from a user."""
        role = await self._get_role(role_name)
        if not role:
            raise Exception(f"Role '{role_name}' not found")

        response = await self._make_request(
            "DELETE",
            f"/users/{user_id}/role-mappings/realm",
            json_data=[role],
        )

        if response.status_code not in [200, 204]:
            raise Exception(f"Failed to remove role: {response.text}")

        log.info(f"Removed role '{role_name}' from user {user_id}")
        return True

    async def approve_user(self, user_id: str) -> bool:
        """
        Approve a pending user by changing their role from 'pending' to 'user'.
        """
        # Remove pending role
        try:
            await self.remove_role(user_id, "pending")
        except Exception as e:
            log.warning(f"Could not remove pending role: {e}")

        # Assign user role
        await self.assign_role(user_id, "user")

        log.info(f"Approved user {user_id}")
        return True

    async def reject_user(self, user_id: str, disable: bool = True) -> bool:
        """
        Reject a pending user. By default, disables their account.

        Args:
            user_id: The user's Keycloak ID
            disable: If True, disables the account. If False, deletes it.
        """
        if disable:
            await self.disable_user(user_id)
        else:
            await self.delete_user(user_id)

        log.info(f"Rejected user {user_id} (disabled={disable})")
        return True

    async def enable_user(self, user_id: str) -> bool:
        """Enable a user account."""
        response = await self._make_request(
            "PUT",
            f"/users/{user_id}",
            json_data={"enabled": True},
        )

        if response.status_code not in [200, 204]:
            raise Exception(f"Failed to enable user: {response.text}")

        return True

    async def disable_user(self, user_id: str) -> bool:
        """Disable a user account."""
        response = await self._make_request(
            "PUT",
            f"/users/{user_id}",
            json_data={"enabled": False},
        )

        if response.status_code not in [200, 204]:
            raise Exception(f"Failed to disable user: {response.text}")

        return True

    async def delete_user(self, user_id: str) -> bool:
        """Permanently delete a user."""
        response = await self._make_request("DELETE", f"/users/{user_id}")

        if response.status_code not in [200, 204]:
            raise Exception(f"Failed to delete user: {response.text}")

        return True

    async def send_verify_email(self, user_id: str) -> bool:
        """Send email verification to a user."""
        response = await self._make_request(
            "PUT",
            f"/users/{user_id}/send-verify-email",
        )

        if response.status_code not in [200, 204]:
            log.warning(f"Failed to send verification email: {response.text}")
            return False

        return True

    async def send_password_reset_email(self, user_id: str) -> bool:
        """Send password reset email to a user."""
        response = await self._make_request(
            "PUT",
            f"/users/{user_id}/execute-actions-email",
            json_data=["UPDATE_PASSWORD"],
        )

        if response.status_code not in [200, 204]:
            log.warning(f"Failed to send password reset email: {response.text}")
            return False

        return True

    async def create_user_by_admin(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        temporary_password: bool = True,
    ) -> dict:
        """
        Create a new user (admin mode - doesn't auto-assign role based on domain).

        Args:
            email: User's email (also used as username)
            password: User's password
            first_name: User's first name
            last_name: User's last name
            temporary_password: If True, user must change password on first login

        Returns:
            dict with user_id
        """
        user_data = {
            "username": email,
            "email": email,
            "firstName": first_name,
            "lastName": last_name,
            "enabled": True,
            "emailVerified": False,
            "credentials": [
                {
                    "type": "password",
                    "value": password,
                    "temporary": temporary_password,
                }
            ],
        }

        response = await self._make_request("POST", "/users", json_data=user_data)

        if response.status_code == 409:
            raise Exception("A user with this email already exists")

        if response.status_code != 201:
            log.error(f"Failed to create user: {response.text}")
            raise Exception(f"Failed to create user: {response.text}")

        # Get the user ID from the Location header
        location = response.headers.get("Location", "")
        user_id = location.split("/")[-1]

        return {
            "user_id": user_id,
            "email": email,
            "role": "pending",  # Default, will be changed by caller
            "requires_approval": True,
        }

    async def get_users_with_roles(
        self,
        first: int = 0,
        max_results: int = 100,
    ) -> list[dict]:
        """
        Get all users with their roles attached.
        This is a convenience method that enriches user data with role information.
        """
        users = await self.get_all_users(first=first, max_results=max_results)

        # Enrich each user with their roles
        enriched_users = []
        for user in users:
            try:
                roles = await self.get_user_roles(user["id"])
                role_names = [r["name"] for r in roles]
                user["roles"] = role_names

                # Determine user status based on enabled flag and roles
                # Priority: disabled > admin > approved > pending > needs-role
                if not user.get("enabled", True):
                    user["status"] = "revoked"
                elif "admin" in role_names:
                    user["status"] = "admin"
                elif "user" in role_names:
                    user["status"] = "approved"
                elif "pending" in role_names:
                    user["status"] = "pending"
                else:
                    user["status"] = "needs-role"

                enriched_users.append(user)
            except Exception as e:
                log.warning(f"Failed to get roles for user {user['id']}: {e}")
                user["roles"] = []
                user["status"] = "unknown"
                enriched_users.append(user)

        return enriched_users


# Singleton instance
keycloak_admin = KeycloakAdminService()

