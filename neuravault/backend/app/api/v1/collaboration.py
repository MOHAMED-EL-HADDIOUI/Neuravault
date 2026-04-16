from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta
import secrets
import string

from ...core.database import get_db
from ...models.user import User
from ...models.vault import Vault
from ...models.vault_member import VaultMember, VaultShareInvite, MemberRole
from ...api.v1.auth import get_current_user

router = APIRouter(prefix="/collaboration", tags=["collaboration"])


class InviteRequest(BaseModel):
    email: EmailStr
    role: str = "viewer"


class UpdateRoleRequest(BaseModel):
    role: str


class VaultAccessResponse(BaseModel):
    vault_id: str
    vault_name: str
    role: str
    is_owner: bool
    can_edit: bool
    can_share: bool


@router.get("/vaults", response_model=List[VaultAccessResponse])
async def get_accessible_vaults(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """
    Get all vaults accessible by the current user (owned + shared).
    """
    # Get owned vaults
    owned = db.query(Vault).filter(Vault.user_id == current_user.id).all()

    # Get shared vaults
    shared = (
        db.query(Vault)
        .join(VaultMember)
        .filter(VaultMember.user_id == current_user.id)
        .all()
    )

    # Combine and deduplicate
    all_vaults = {str(v.id): v for v in owned + shared}

    result = []
    for vault in all_vaults.values():
        is_owner = vault.user_id == current_user.id
        member = None

        if not is_owner:
            member = (
                db.query(VaultMember)
                .filter(
                    VaultMember.vault_id == vault.id,
                    VaultMember.user_id == current_user.id,
                )
                .first()
            )

        role = "owner" if is_owner else (member.role.value if member else "viewer")

        result.append(
            VaultAccessResponse(
                vault_id=str(vault.id),
                vault_name=vault.name,
                role=role,
                is_owner=is_owner,
                can_edit=is_owner or role in ["owner", "editor"],
                can_share=is_owner,
            )
        )

    return result


@router.get("/vaults/{vault_id}/members")
async def get_vault_members(
    vault_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get all members of a vault with their roles.
    """
    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")

    # Check access
    if vault.user_id != current_user.id:
        member = (
            db.query(VaultMember)
            .filter(
                VaultMember.vault_id == vault_id, VaultMember.user_id == current_user.id
            )
            .first()
        )
        if not member:
            raise HTTPException(status_code=403, detail="Access denied")

    # Get owner
    owner = db.query(User).filter(User.id == vault.user_id).first()

    # Get members
    members = db.query(VaultMember).filter(VaultMember.vault_id == vault_id).all()

    member_users = []
    for m in members:
        user = db.query(User).filter(User.id == m.user_id).first()
        if user:
            member_users.append(
                {
                    "user_id": str(user.id),
                    "email": user.email,
                    "name": user.name,
                    "role": m.role.value,
                    "joined_at": m.created_at.isoformat() if m.created_at else None,
                }
            )

    return {
        "vault_id": str(vault_id),
        "vault_name": vault.name,
        "owner": {"user_id": str(owner.id), "email": owner.email, "name": owner.name},
        "members": member_users,
    }


@router.post("/vaults/{vault_id}/invite")
async def invite_member(
    vault_id: UUID,
    invite_data: InviteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Invite a user to a vault via email.
    Only the vault owner can invite members.
    """
    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")

    # Only owner can invite
    if vault.user_id != current_user.id:
        raise HTTPException(
            status_code=403, detail="Only the vault owner can invite members"
        )

    # Validate role
    try:
        role = MemberRole(invite_data.role)
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid role. Must be 'viewer' or 'editor'"
        )

    # Check if user already has access
    existing_user = db.query(User).filter(User.email == invite_data.email).first()
    if existing_user:
        existing_member = (
            db.query(VaultMember)
            .filter(
                VaultMember.vault_id == vault_id,
                VaultMember.user_id == existing_user.id,
            )
            .first()
        )
        if existing_member:
            raise HTTPException(
                status_code=400, detail="User already has access to this vault"
            )

    # Generate invite token
    token = "".join(secrets.choices(string.ascii_letters + string.digits, k=32))

    # Create invite
    invite = VaultShareInvite(
        vault_id=vault_id,
        email=invite_data.email,
        role=role,
        invited_by=current_user.id,
        token=token,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    db.add(invite)
    db.commit()

    return {
        "invite_id": str(invite.id),
        "email": invite_data.email,
        "role": role.value,
        "invite_url": f"/invite/{token}",
        "expires_at": invite.expires_at.isoformat(),
    }


@router.post("/invites/{token}/accept")
async def accept_invite(
    token: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Accept a vault invitation.
    """
    invite = db.query(VaultShareInvite).filter(VaultShareInvite.token == token).first()

    if not invite:
        raise HTTPException(status_code=404, detail="Invite not found")

    if invite.accepted_at:
        raise HTTPException(status_code=400, detail="Invite already accepted")

    if invite.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Invite has expired")

    if invite.email != current_user.email:
        raise HTTPException(
            status_code=403, detail="This invite is for a different email"
        )

    # Create membership
    member = VaultMember(
        vault_id=invite.vault_id,
        user_id=current_user.id,
        role=invite.role,
        invited_by=invite.invited_by,
    )
    db.add(member)

    # Mark invite as accepted
    invite.accepted_at = datetime.utcnow()

    # Update vault shared status
    vault = db.query(Vault).filter(Vault.id == invite.vault_id).first()
    if vault:
        vault.is_shared = True

    db.commit()

    return {
        "vault_id": str(invite.vault_id),
        "role": invite.role.value,
        "message": "Successfully joined the vault",
    }


@router.put("/vaults/{vault_id}/members/{user_id}/role")
async def update_member_role(
    vault_id: UUID,
    user_id: UUID,
    role_data: UpdateRoleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update a member's role in a vault.
    Only the vault owner can change roles.
    """
    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")

    # Only owner can change roles
    if vault.user_id != current_user.id:
        raise HTTPException(
            status_code=403, detail="Only the vault owner can change roles"
        )

    # Cannot change owner's role
    if user_id == vault.user_id:
        raise HTTPException(status_code=400, detail="Cannot change owner's role")

    # Validate role
    try:
        role = MemberRole(role_data.role)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid role")

    member = (
        db.query(VaultMember)
        .filter(VaultMember.vault_id == vault_id, VaultMember.user_id == user_id)
        .first()
    )

    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    member.role = role
    db.commit()

    return {"message": "Role updated successfully", "role": role.value}


@router.delete("/vaults/{vault_id}/members/{user_id}")
async def remove_member(
    vault_id: UUID,
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Remove a member from a vault.
    Owner cannot be removed. Only owner can remove others.
    """
    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")

    # Cannot remove owner
    if user_id == vault.user_id:
        raise HTTPException(status_code=400, detail="Cannot remove the vault owner")

    # Only owner can remove members (or member can remove themselves)
    if user_id != current_user.id and vault.user_id != current_user.id:
        raise HTTPException(
            status_code=403, detail="Only the vault owner can remove members"
        )

    member = (
        db.query(VaultMember)
        .filter(VaultMember.vault_id == vault_id, VaultMember.user_id == user_id)
        .first()
    )

    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    db.delete(member)
    db.commit()

    return {"message": "Member removed successfully"}


def check_vault_access(
    vault_id: UUID, user_id: UUID, required_role: str = "viewer"
) -> bool:
    """
    Dependency to check if a user has access to a vault.
    Returns True if access is granted, False otherwise.
    """
    from ...core.database import SessionLocal

    db = SessionLocal()
    try:
        vault = db.query(Vault).filter(Vault.id == vault_id).first()
        if not vault:
            return False

        # Owner has full access
        if vault.user_id == user_id:
            return True

        # Check membership
        member = (
            db.query(VaultMember)
            .filter(VaultMember.vault_id == vault_id, VaultMember.user_id == user_id)
            .first()
        )

        if not member:
            return False

        # Check role hierarchy
        role_hierarchy = {"viewer": 1, "editor": 2, "owner": 3}
        required_level = role_hierarchy.get(required_role, 1)
        user_level = role_hierarchy.get(member.role.value, 0)

        return user_level >= required_level
    finally:
        db.close()
