"""Export and import endpoints for calendar events and contacts."""
import io
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from app.api import deps
from app.models.user import User
from app.services.storage import get_base_path, write_to_vault
from app.utils.calendar_helper import parse_ics_to_dict
from app.utils.contact_helper import parse_vcard_to_dict

router = APIRouter()


@router.get("/export/calendar")
async def export_calendar(
    current_user: User = Depends(deps.get_current_user),
):
    """Export all calendar events as a single .ics file."""
    cal_dir = get_base_path() / str(current_user.id) / "calendar"
    
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Project Nook//Calendar Export//EN",
    ]
    
    if cal_dir.exists():
        for f in cal_dir.glob("*.ics"):
            try:
                content = f.read_text(encoding="utf-8")
                # Extract VEVENT block
                in_event = False
                for line in content.splitlines():
                    if line.strip() == "BEGIN:VEVENT":
                        in_event = True
                    if in_event:
                        lines.append(line)
                    if line.strip() == "END:VEVENT":
                        in_event = False
            except Exception:
                continue
    
    lines.append("END:VCALENDAR")
    ics_content = "\r\n".join(lines)
    
    buf = io.BytesIO(ics_content.encode("utf-8"))
    return StreamingResponse(
        buf,
        media_type="text/calendar",
        headers={"Content-Disposition": 'attachment; filename="nook_calendar.ics"'},
    )


@router.get("/export/contacts")
async def export_contacts(
    current_user: User = Depends(deps.get_current_user),
):
    """Export all contacts as a single .vcf file."""
    contacts_dir = get_base_path() / str(current_user.id) / "contacts"
    
    vcards = []
    if contacts_dir.exists():
        for f in contacts_dir.glob("*.vcf"):
            try:
                vcards.append(f.read_text(encoding="utf-8"))
            except Exception:
                continue
    
    combined = "\r\n".join(vcards)
    buf = io.BytesIO(combined.encode("utf-8"))
    return StreamingResponse(
        buf,
        media_type="text/vcard",
        headers={"Content-Disposition": 'attachment; filename="nook_contacts.vcf"'},
    )


@router.post("/import/calendar")
async def import_calendar(
    file: UploadFile = File(...),
    current_user: User = Depends(deps.get_current_user),
):
    """Import calendar events from an .ics file."""
    if not file.filename or not file.filename.endswith(".ics"):
        raise HTTPException(status_code=400, detail="File must be .ics format")
    
    content = (await file.read()).decode("utf-8")
    
    # Split multi-event ICS into individual events
    imported = 0
    current_event_lines = []
    in_event = False
    
    for line in content.splitlines():
        if line.strip() == "BEGIN:VEVENT":
            in_event = True
            current_event_lines = [
                "BEGIN:VCALENDAR",
                "VERSION:2.0",
                "PRODID:-//Project Nook//Calendar Import//EN",
                "BEGIN:VEVENT",
            ]
        elif line.strip() == "END:VEVENT" and in_event:
            current_event_lines.append("END:VEVENT")
            current_event_lines.append("END:VCALENDAR")
            
            ics_str = "\r\n".join(current_event_lines)
            data = parse_ics_to_dict(ics_str)
            uid = data.get("uid")
            if uid:
                await write_to_vault(str(current_user.id), "calendar", f"{uid}.ics", ics_str)
                imported += 1
            
            in_event = False
            current_event_lines = []
        elif in_event:
            current_event_lines.append(line)
    
    return {"message": f"Imported {imported} events"}


@router.post("/import/contacts")
async def import_contacts(
    file: UploadFile = File(...),
    current_user: User = Depends(deps.get_current_user),
):
    """Import contacts from a .vcf file."""
    if not file.filename or not file.filename.endswith(".vcf"):
        raise HTTPException(status_code=400, detail="File must be .vcf format")
    
    content = (await file.read()).decode("utf-8")
    
    imported = 0
    current_vcard_lines = []
    in_vcard = False
    
    for line in content.splitlines():
        if line.strip() == "BEGIN:VCARD":
            in_vcard = True
            current_vcard_lines = ["BEGIN:VCARD"]
        elif line.strip() == "END:VCARD" and in_vcard:
            current_vcard_lines.append("END:VCARD")
            
            vcard_str = "\r\n".join(current_vcard_lines)
            data = parse_vcard_to_dict(vcard_str)
            uid = data.get("uid")
            if uid:
                await write_to_vault(str(current_user.id), "contacts", f"{uid}.vcf", vcard_str)
                imported += 1
            
            in_vcard = False
            current_vcard_lines = []
        elif in_vcard:
            current_vcard_lines.append(line)
    
    return {"message": f"Imported {imported} contacts"}
