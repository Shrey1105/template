# app/routers/admin.py
"""
Admin user management and settings endpoints.
"""

import logging
import os
import secrets
import string

from fastapi import APIRouter, Depends, HTTPException, Request

from ..core.database import get_db
from ..schemas import (
    AdminCreateUser,
    ApprovedDomainsRequest,
    ApprovedDomainsResponse,
    BulkActionResponse,
    UserApprovalResponse,
    UserRegistrationResponse,
    UserResponse,
)
from ..security import get_current_user
from ..services.audit import audit
from ..services.keycloak_admin import keycloak_admin

log = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin"])


# =============================================================================
# Password Utilities
# =============================================================================


def generate_strong_password(length: int = 16) -> str:
    """
    Generate a cryptographically secure password that meets strong requirements:
    - At least 16 characters (configurable)
    - At least 1 uppercase letter
    - At least 1 lowercase letter
    - At least 1 digit
    - At least 1 special character
    """
    if length < 12:
        length = 12  # Minimum safe length

    # Character sets
    uppercase = string.ascii_uppercase
    lowercase = string.ascii_lowercase
    digits = string.digits
    special = "!@#$%^&*()_+-=[]{}|;:,.<>?"

    # Ensure at least one of each required type
    password_chars = [
        secrets.choice(uppercase),
        secrets.choice(lowercase),
        secrets.choice(digits),
        secrets.choice(special),
    ]

    # Fill the rest with a mix of all characters
    all_chars = uppercase + lowercase + digits + special
    for _ in range(length - 4):
        password_chars.append(secrets.choice(all_chars))

    # Shuffle to avoid predictable pattern
    secrets.SystemRandom().shuffle(password_chars)

    return "".join(password_chars)


def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Validate that a password meets minimum strength requirements.
    Returns (is_valid, error_message).
    """
    if len(password) < 12:
        return False, "Password must be at least 12 characters long"

    if not any(c.isupper() for c in password):
        return False, "Password must contain at least one uppercase letter"

    if not any(c.islower() for c in password):
        return False, "Password must contain at least one lowercase letter"

    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one digit"

    special_chars = set("!@#$%^&*()_+-=[]{}|;:,.<>?")
    if not any(c in special_chars for c in password):
        return False, "Password must contain at least one special character (!@#$%^&*()_+-=[]{}|;:,.<>?)"

    return True, ""


# =============================================================================
# USER LISTING
# =============================================================================


@router.get("/users", response_model=list[UserResponse])
async def list_all_users(user: dict = Depends(get_current_user)):
    """
    List all users with their roles and status.
    Requires 'admin' role.
    """
    try:
        users = await keycloak_admin.get_users_with_roles()
        return [
            UserResponse(
                id=u["id"],
                email=u.get("email", ""),
                firstName=u.get("firstName"),
                lastName=u.get("lastName"),
                enabled=u.get("enabled", True),
                emailVerified=u.get("emailVerified", False),
                createdTimestamp=u.get("createdTimestamp"),
                roles=u.get("roles", []),
                status=u.get("status", "unknown"),
            )
            for u in users
        ]
    except Exception as e:
        log.error(f"Failed to list users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/users/pending", response_model=list[UserResponse])
async def list_pending_users(user: dict = Depends(get_current_user)):
    """
    List users pending approval.
    Requires 'admin' role.
    """
    try:
        users = await keycloak_admin.get_users_with_roles()
        pending_users = [u for u in users if u.get("status") == "pending"]
        return [
            UserResponse(
                id=u["id"],
                email=u.get("email", ""),
                firstName=u.get("firstName"),
                lastName=u.get("lastName"),
                enabled=u.get("enabled", True),
                emailVerified=u.get("emailVerified", False),
                createdTimestamp=u.get("createdTimestamp"),
                roles=u.get("roles", []),
                status=u.get("status", "pending"),
            )
            for u in pending_users
        ]
    except Exception as e:
        log.error(f"Failed to list pending users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# USER CREATION
# =============================================================================


@router.post("/users", response_model=UserRegistrationResponse)
async def admin_create_user(
    user_data: AdminCreateUser,
    user: dict = Depends(get_current_user),
):
    """
    Create a new user with specified role.

    - If password is not provided, a secure one is auto-generated.
    - If temporaryPassword is true (default), user must change password on first login.
    - The password is returned in the response so admin can share it with the user.

    Requires 'admin' role.
    """
    try:
        # Auto-generate password if not provided
        password = user_data.password
        was_auto_generated = False
        if not password:
            password = generate_strong_password(16)
            was_auto_generated = True
            log.info(f"Auto-generated strong password for new user {user_data.email}")
        else:
            # Validate provided password meets strength requirements
            is_valid, error_msg = validate_password_strength(password)
            if not is_valid:
                raise HTTPException(status_code=400, detail=error_msg)

        # Create user in Keycloak
        result = await keycloak_admin.create_user_by_admin(
            email=user_data.email,
            password=password,
            first_name=user_data.firstName,
            last_name=user_data.lastName,
            temporary_password=user_data.temporaryPassword,
        )

        # Assign the specified role
        user_id = result["user_id"]
        actor_email = user.get("email", "unknown")

        if user_data.role == "admin":
            try:
                await keycloak_admin.remove_role(user_id, "pending")
            except Exception:
                pass
            try:
                await keycloak_admin.remove_role(user_id, "user")
            except Exception:
                pass
            await keycloak_admin.assign_role(user_id, "admin")
            result["role"] = "admin"
            result["requires_approval"] = False
            log.info(f"[AUDIT] Admin {actor_email} created admin user {user_data.email}")
        elif user_data.role == "user":
            try:
                await keycloak_admin.remove_role(user_id, "pending")
            except Exception:
                pass
            await keycloak_admin.assign_role(user_id, "user")
            result["role"] = "user"
            result["requires_approval"] = False
            log.info(f"[AUDIT] Admin {actor_email} created user {user_data.email}")
        else:  # pending
            try:
                await keycloak_admin.remove_role(user_id, "user")
            except Exception:
                pass
            await keycloak_admin.assign_role(user_id, "pending")
            result["role"] = "pending"
            result["requires_approval"] = True
            log.info(
                f"[AUDIT] Admin {actor_email} created pending user {user_data.email}"
            )

        # Build response message
        temp_note = " (must change on first login)" if user_data.temporaryPassword else ""
        message = f"User created with role '{result['role']}'. Share the password with them securely{temp_note}."

        return UserRegistrationResponse(
            user_id=result["user_id"],
            email=result["email"],
            role=result["role"],
            requires_approval=result["requires_approval"],
            message=message,
            temporary_password=password,  # Return so admin can share it
        )
    except Exception as e:
        log.error(f"Admin create user failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# =============================================================================
# BULK OPERATIONS
# =============================================================================


@router.delete("/users/bulk", response_model=BulkActionResponse)
async def bulk_delete_users_by_domain(
    domain: str,
    request: Request,
    confirm: bool = False,
    user: dict = Depends(get_current_user),
):
    """
    Delete all users from a specific email domain.
    Requires confirm=true and 'admin' role.
    Cannot delete yourself or other admins.
    """
    if not confirm:
        raise HTTPException(
            status_code=400, detail="Must pass confirm=true to execute bulk delete"
        )

    try:
        current_user_id = user.get("sub")
        all_users = await keycloak_admin.get_users_with_roles()

        users_to_delete = [
            u
            for u in all_users
            if u.get("email", "").lower().endswith(f"@{domain.lower()}")
            and u.get("id") != current_user_id
            and "admin" not in u.get("roles", [])
        ]

        deleted_count = 0
        deleted_emails = []
        for u in users_to_delete:
            try:
                await keycloak_admin.delete_user(u["id"])
                deleted_count += 1
                deleted_emails.append(u.get("email"))
            except Exception as e:
                log.warning(f"Failed to delete user {u['id']}: {e}")

        await audit.log_bulk_action(
            action="bulk.delete_domain",
            actor=user,
            affected_count=deleted_count,
            description=f"Bulk deleted {deleted_count} users from domain @{domain}",
            metadata={"domain": domain, "deleted_emails": deleted_emails[:10]},  # First 10 for audit
            request=request,
        )
        return BulkActionResponse(
            success=True,
            action="bulk-delete",
            affected_count=deleted_count,
            message=f"Deleted {deleted_count} users from domain @{domain}",
        )
    except Exception as e:
        log.error(f"Bulk delete failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/users/bulk/revoke", response_model=BulkActionResponse)
async def bulk_revoke_users_by_domain(
    domain: str,
    confirm: bool = False,
    user: dict = Depends(get_current_user),
):
    """
    Revoke access for all users from a specific email domain.
    Requires confirm=true and 'admin' role.
    Cannot revoke yourself or other admins.
    """
    if not confirm:
        raise HTTPException(
            status_code=400, detail="Must pass confirm=true to execute bulk revoke"
        )

    try:
        current_user_id = user.get("sub")
        all_users = await keycloak_admin.get_users_with_roles()

        users_to_revoke = [
            u
            for u in all_users
            if u.get("email", "").lower().endswith(f"@{domain.lower()}")
            and u.get("id") != current_user_id
            and "admin" not in u.get("roles", [])
            and u.get("enabled", True)
        ]

        actor_email = user.get("email", user.get("preferred_username", "unknown"))
        revoked_count = 0
        for u in users_to_revoke:
            try:
                await keycloak_admin.disable_user(u["id"])
                revoked_count += 1
            except Exception as e:
                log.warning(f"Failed to revoke user {u['id']}: {e}")

        log.info(
            f"[AUDIT] Admin {actor_email} bulk revoked {revoked_count} users from domain @{domain}"
        )
        return BulkActionResponse(
            success=True,
            action="bulk-revoke",
            affected_count=revoked_count,
            message=f"Revoked access for {revoked_count} users from domain @{domain}",
        )
    except Exception as e:
        log.error(f"Bulk revoke failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/users/reset", response_model=BulkActionResponse)
async def reset_all_non_admin_users(
    confirm: bool = False,
    user: dict = Depends(get_current_user),
):
    """
    Delete ALL non-admin users from the realm.
    This is a dangerous operation and requires confirm=true.
    Admins are preserved.
    Requires 'admin' role.
    """
    if not confirm:
        raise HTTPException(
            status_code=400, detail="Must pass confirm=true to execute reset"
        )

    try:
        current_user_id = user.get("sub")
        all_users = await keycloak_admin.get_users_with_roles()

        users_to_delete = [
            u
            for u in all_users
            if u.get("id") != current_user_id and "admin" not in u.get("roles", [])
        ]

        actor_email = user.get("email", user.get("preferred_username", "unknown"))
        deleted_count = 0
        for u in users_to_delete:
            try:
                await keycloak_admin.delete_user(u["id"])
                deleted_count += 1
            except Exception as e:
                log.warning(f"Failed to delete user {u['id']}: {e}")

        log.info(
            f"[AUDIT] Admin {actor_email} RESET ALL USERS - deleted {deleted_count} non-admin users"
        )
        return BulkActionResponse(
            success=True,
            action="reset",
            affected_count=deleted_count,
            message=f"Deleted {deleted_count} non-admin users. Admins preserved.",
        )
    except Exception as e:
        log.error(f"Reset all users failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# INDIVIDUAL USER ACTIONS
# =============================================================================


@router.post("/users/{user_id}/approve", response_model=UserApprovalResponse)
async def approve_user(
    user_id: str,
    request: Request,
    user: dict = Depends(get_current_user),
):
    """
    Approve a pending user by changing their role from 'pending' to 'user'.
    Requires 'admin' role.
    """
    try:
        await keycloak_admin.approve_user(user_id)
        await audit.log_user_action(
            action="user.approve",
            actor=user,
            target_user_id=user_id,
            request=request,
        )
        return UserApprovalResponse(
            success=True,
            user_id=user_id,
            action="approved",
            message="User has been approved and now has full access.",
        )
    except Exception as e:
        await audit.log_user_action(
            action="user.approve",
            actor=user,
            target_user_id=user_id,
            success=False,
            error_message=str(e),
            request=request,
        )
        log.error(f"Failed to approve user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/users/{user_id}/reject", response_model=UserApprovalResponse)
async def reject_user(
    user_id: str,
    request: Request,
    disable_only: bool = True,
    user: dict = Depends(get_current_user),
):
    """
    Reject a pending user. By default, disables their account.
    Set disable_only=false to permanently delete the user.
    Requires 'admin' role.
    """
    try:
        await keycloak_admin.reject_user(user_id, disable=disable_only)
        action = "disabled" if disable_only else "deleted"
        await audit.log_user_action(
            action="user.reject",
            actor=user,
            target_user_id=user_id,
            description=f"User rejected ({action})",
            metadata={"disable_only": disable_only},
            request=request,
        )
        return UserApprovalResponse(
            success=True,
            user_id=user_id,
            action=action,
            message=f"User has been {action}.",
        )
    except Exception as e:
        await audit.log_user_action(
            action="user.reject",
            actor=user,
            target_user_id=user_id,
            success=False,
            error_message=str(e),
            request=request,
        )
        log.error(f"Failed to reject user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/users/{user_id}/revoke", response_model=UserApprovalResponse)
async def revoke_user_access(
    user_id: str,
    request: Request,
    user: dict = Depends(get_current_user),
):
    """
    Revoke access for a user by disabling their account.
    The user's data is preserved but they cannot log in.
    Requires 'admin' role.
    """
    try:
        current_user_id = user.get("sub")
        if current_user_id == user_id:
            raise HTTPException(status_code=400, detail="Cannot revoke your own access")

        await keycloak_admin.disable_user(user_id)
        await audit.log_user_action(
            action="user.revoke",
            actor=user,
            target_user_id=user_id,
            request=request,
        )
        return UserApprovalResponse(
            success=True,
            user_id=user_id,
            action="revoked",
            message="User's access has been revoked.",
        )
    except HTTPException:
        raise
    except Exception as e:
        await audit.log_user_action(
            action="user.revoke",
            actor=user,
            target_user_id=user_id,
            success=False,
            error_message=str(e),
            request=request,
        )
        log.error(f"Failed to revoke user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/users/{user_id}/restore", response_model=UserApprovalResponse)
async def restore_user_access(
    user_id: str,
    request: Request,
    user: dict = Depends(get_current_user),
):
    """
    Restore access for a revoked user by enabling their account.
    Requires 'admin' role.
    """
    try:
        await keycloak_admin.enable_user(user_id)
        await audit.log_user_action(
            action="user.restore",
            actor=user,
            target_user_id=user_id,
            request=request,
        )
        return UserApprovalResponse(
            success=True,
            user_id=user_id,
            action="restored",
            message="User's access has been restored.",
        )
    except Exception as e:
        await audit.log_user_action(
            action="user.restore",
            actor=user,
            target_user_id=user_id,
            success=False,
            error_message=str(e),
            request=request,
        )
        log.error(f"Failed to restore user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/users/{user_id}", response_model=UserApprovalResponse)
async def delete_user(
    user_id: str,
    request: Request,
    user: dict = Depends(get_current_user),
):
    """
    Permanently delete a user from Keycloak.
    This action cannot be undone.
    Requires 'admin' role.
    """
    try:
        current_user_id = user.get("sub")
        if current_user_id == user_id:
            raise HTTPException(status_code=400, detail="Cannot delete your own account")

        await keycloak_admin.delete_user(user_id)
        await audit.log_user_action(
            action="user.delete",
            actor=user,
            target_user_id=user_id,
            request=request,
        )
        return UserApprovalResponse(
            success=True,
            user_id=user_id,
            action="deleted",
            message="User has been permanently deleted.",
        )
    except HTTPException:
        raise
    except Exception as e:
        await audit.log_user_action(
            action="user.delete",
            actor=user,
            target_user_id=user_id,
            success=False,
            error_message=str(e),
            request=request,
        )
        log.error(f"Failed to delete user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/users/{user_id}/make-admin", response_model=UserApprovalResponse)
async def make_user_admin(
    user_id: str,
    request: Request,
    user: dict = Depends(get_current_user),
):
    """
    Grant admin role to a user.
    Requires 'admin' role.
    """
    try:
        await keycloak_admin.assign_role(user_id, "admin")
        await audit.log_user_action(
            action="user.make_admin",
            actor=user,
            target_user_id=user_id,
            request=request,
        )
        return UserApprovalResponse(
            success=True,
            user_id=user_id,
            action="made-admin",
            message="User has been granted admin privileges.",
        )
    except Exception as e:
        await audit.log_user_action(
            action="user.make_admin",
            actor=user,
            target_user_id=user_id,
            success=False,
            error_message=str(e),
            request=request,
        )
        log.error(f"Failed to make user {user_id} admin: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/users/{user_id}/remove-admin", response_model=UserApprovalResponse)
async def remove_user_admin(
    user_id: str,
    request: Request,
    user: dict = Depends(get_current_user),
):
    """
    Remove admin role from a user.
    Cannot remove admin from yourself.
    Requires 'admin' role.
    """
    try:
        current_user_id = user.get("sub")
        if current_user_id == user_id:
            raise HTTPException(
                status_code=400, detail="Cannot remove your own admin role"
            )

        await keycloak_admin.remove_role(user_id, "admin")
        await audit.log_user_action(
            action="user.remove_admin",
            actor=user,
            target_user_id=user_id,
            request=request,
        )
        return UserApprovalResponse(
            success=True,
            user_id=user_id,
            action="removed-admin",
            message="Admin privileges have been removed from user.",
        )
    except HTTPException:
        raise
    except Exception as e:
        await audit.log_user_action(
            action="user.remove_admin",
            actor=user,
            target_user_id=user_id,
            success=False,
            error_message=str(e),
            request=request,
        )
        log.error(f"Failed to remove admin from user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# ADMIN SETTINGS
# =============================================================================


@router.get(
    "/settings/approved-domains",
    response_model=ApprovedDomainsResponse,
    tags=["Admin Settings"],
)
async def get_approved_domains(
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Get the list of approved email domains.
    Users from these domains get instant access.
    Requires 'admin' role.
    """
    from ..models.settings import Settings as SettingsModel

    setting = db.query(SettingsModel).filter_by(key="approved_email_domains").first()
    if setting and setting.value:
        domains = [d.strip() for d in setting.value.split(",") if d.strip()]
    else:
        domains = ["supervity.ai"]

    return ApprovedDomainsResponse(
        domains=domains,
        message=f"{len(domains)} approved domain(s) configured.",
    )


@router.post(
    "/settings/approved-domains",
    response_model=ApprovedDomainsResponse,
    tags=["Admin Settings"],
)
async def update_approved_domains(
    request: ApprovedDomainsRequest,
    http_request: Request,
    user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Update the list of approved email domains.
    Requires 'admin' role.
    """
    from ..models.settings import Settings as SettingsModel

    clean_domains = [d.strip().lower() for d in request.domains if d.strip()]
    domains_str = ",".join(clean_domains)

    setting = db.query(SettingsModel).filter_by(key="approved_email_domains").first()
    old_value = setting.value if setting else None

    if setting:
        setting.value = domains_str
    else:
        setting = SettingsModel(
            key="approved_email_domains",
            value=domains_str,
            description="Comma-separated list of email domains that get instant user access",
        )
        db.add(setting)

    db.commit()

    # Update environment variable so keycloak_admin picks it up
    os.environ["APPROVED_EMAIL_DOMAINS"] = domains_str

    # Audit the settings change
    await audit.log_settings_change(
        actor=user,
        setting_key="approved_email_domains",
        old_value=old_value,
        new_value=domains_str,
        description=f"Updated approved domains to: {clean_domains}",
        request=http_request,
    )

    return ApprovedDomainsResponse(
        domains=clean_domains,
        message=f"Updated to {len(clean_domains)} approved domain(s).",
    )

