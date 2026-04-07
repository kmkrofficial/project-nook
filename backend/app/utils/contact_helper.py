"""
vCard helper utilities for contact management.
Supports vCard 3.0 format.
"""
import uuid
from typing import Optional

def generate_contact_uid() -> str:
    """Generate a unique contact ID."""
    return str(uuid.uuid4())

def to_vcard_string(data: dict) -> str:
    """
    Convert a contact dict to vCard 3.0 format.
    
    Expected keys: uid, name, email, phone, organization, notes
    """
    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
    ]
    
    uid = data.get("uid", generate_contact_uid())
    lines.append(f"UID:{uid}")
    
    name = data.get("name", "")
    if name:
        lines.append(f"FN:{_escape_vcard(name)}")
        # N format: Last;First;Middle;Prefix;Suffix
        # For simplicity, just use the full name as last name
        parts = name.split(" ", 1)
        if len(parts) == 2:
            lines.append(f"N:{_escape_vcard(parts[1])};{_escape_vcard(parts[0])};;;")
        else:
            lines.append(f"N:{_escape_vcard(name)};;;;")
    
    email = data.get("email")
    if email:
        lines.append(f"EMAIL;TYPE=INTERNET:{_escape_vcard(email)}")
    
    phone = data.get("phone")
    if phone:
        lines.append(f"TEL;TYPE=CELL:{_escape_vcard(phone)}")
    
    org = data.get("organization")
    if org:
        lines.append(f"ORG:{_escape_vcard(org)}")
    
    notes = data.get("notes")
    if notes:
        lines.append(f"NOTE:{_escape_vcard(notes)}")
    
    categories = data.get("categories")
    if categories:
        if isinstance(categories, list):
            lines.append(f"CATEGORIES:{','.join(_escape_vcard(c) for c in categories)}")
        else:
            lines.append(f"CATEGORIES:{_escape_vcard(categories)}")
    
    lines.append("END:VCARD")
    
    return "\r\n".join(lines)

def parse_vcard_to_dict(content: str) -> dict:
    """
    Parse a vCard string to a contact dict.
    
    Returns dict with: uid, name, email, phone, organization, notes
    """
    result = {}
    
    lines = content.replace("\r\n ", "").replace("\r\n\t", "").split("\r\n")
    if not lines or len(lines) < 2:
        lines = content.replace("\n ", "").replace("\n\t", "").split("\n")
    
    for line in lines:
        line = line.strip()
        if not line or line.startswith("BEGIN:") or line.startswith("END:") or line.startswith("VERSION:"):
            continue
        
        # Split on first colon
        if ":" not in line:
            continue
            
        key_part, value = line.split(":", 1)
        key = key_part.split(";")[0].upper()  # Handle TYPE parameters
        value = _unescape_vcard(value)
        
        if key == "UID":
            result["uid"] = value
        elif key == "FN":
            result["name"] = value
        elif key == "EMAIL":
            result["email"] = value
        elif key == "TEL":
            result["phone"] = value
        elif key == "ORG":
            result["organization"] = value
        elif key == "NOTE":
            result["notes"] = value
        elif key == "CATEGORIES":
            result["categories"] = [c.strip() for c in value.split(",")]
    
    return result

def _escape_vcard(text: str) -> str:
    """Escape special characters for vCard."""
    if not text:
        return ""
    return text.replace("\\", "\\\\").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")

def _unescape_vcard(text: str) -> str:
    """Unescape vCard special characters."""
    if not text:
        return ""
    return text.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\")
