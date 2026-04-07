from fastapi import APIRouter, Depends, HTTPException
from app.api import deps
from app.models.user import User
from app.services.storage import write_to_vault, read_from_vault, get_base_path, _get_safe_path
from app.utils.contact_helper import to_vcard_string, parse_vcard_to_dict, generate_contact_uid
import os
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()

class ContactBase(BaseModel):
    name: str
    email: Optional[str] = ""
    phone: Optional[str] = ""
    organization: Optional[str] = ""
    notes: Optional[str] = ""
    categories: Optional[List[str]] = []

class ContactCreate(ContactBase):
    pass

class ContactUpdate(ContactBase):
    pass

class ContactResponse(ContactBase):
    uid: str

class ContactListItem(BaseModel):
    uid: str
    name: str
    email: Optional[str] = ""
    phone: Optional[str] = ""
    categories: Optional[List[str]] = []

@router.get("/contacts", response_model=List[ContactListItem])
async def list_contacts(
    current_user: User = Depends(deps.get_current_user)
):
    """List all contacts for the current user, sorted alphabetically."""
    user_contacts_dir = get_base_path() / str(current_user.id) / "contacts"
    if not user_contacts_dir.exists():
        return []

    contacts = []
    for f in user_contacts_dir.glob("*.vcf"):
        try:
            content = f.read_text(encoding="utf-8")
            data = parse_vcard_to_dict(content)
            if "uid" in data and "name" in data:
                contacts.append(ContactListItem(
                    uid=data["uid"],
                    name=data.get("name", ""),
                    email=data.get("email", ""),
                    phone=data.get("phone", ""),
                    categories=data.get("categories", [])
                ))
        except Exception as e:
            print(f"Failed to parse {f}: {e}")
            continue
    
    # Sort alphabetically by name
    contacts.sort(key=lambda c: c.name.lower())
    return contacts

@router.get("/contacts/{uid}", response_model=ContactResponse)
async def get_contact(
    uid: str,
    current_user: User = Depends(deps.get_current_user)
):
    """Get a single contact by UID."""
    content = read_from_vault(str(current_user.id), "contacts", f"{uid}.vcf")
    if not content:
        raise HTTPException(status_code=404, detail="Contact not found")
    
    data = parse_vcard_to_dict(content)
    return ContactResponse(
        uid=data.get("uid", uid),
        name=data.get("name", ""),
        email=data.get("email", ""),
        phone=data.get("phone", ""),
        organization=data.get("organization", ""),
        notes=data.get("notes", "")
    )

@router.post("/contacts", response_model=ContactResponse)
async def create_contact(
    contact_in: ContactCreate,
    current_user: User = Depends(deps.get_current_user)
):
    """Create a new contact."""
    uid = generate_contact_uid()
    data = contact_in.model_dump()
    data["uid"] = uid
    
    vcard_content = to_vcard_string(data)
    await write_to_vault(str(current_user.id), "contacts", f"{uid}.vcf", vcard_content)
    
    return ContactResponse(uid=uid, **contact_in.model_dump())

@router.put("/contacts/{uid}", response_model=ContactResponse)
async def update_contact(
    uid: str,
    contact_in: ContactUpdate,
    current_user: User = Depends(deps.get_current_user)
):
    """Update an existing contact."""
    existing = read_from_vault(str(current_user.id), "contacts", f"{uid}.vcf")
    if not existing:
        raise HTTPException(status_code=404, detail="Contact not found")
    
    data = contact_in.model_dump()
    data["uid"] = uid
    
    vcard_content = to_vcard_string(data)
    await write_to_vault(str(current_user.id), "contacts", f"{uid}.vcf", vcard_content)
    
    return ContactResponse(uid=uid, **contact_in.model_dump())

@router.delete("/contacts/{uid}")
async def delete_contact(
    uid: str,
    current_user: User = Depends(deps.get_current_user)
):
    """Delete a contact."""
    target_path = _get_safe_path(str(current_user.id), "contacts", f"{uid}.vcf")
    
    if target_path.exists():
        os.remove(target_path)
        return {"message": "Contact deleted"}
    else:
        raise HTTPException(status_code=404, detail="Contact not found")
