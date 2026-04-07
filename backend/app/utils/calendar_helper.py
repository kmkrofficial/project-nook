import uuid
from datetime import datetime, timedelta

def generate_uid():
    return str(uuid.uuid4())

def to_ics_string(event_data: dict) -> str:
    """
    Simple VEVENT generator.
    event_data keys: uid, summary, dtstart, dtend, description, location, rrule
    dtstart/dtend are ISO strings or datetime objects.
    """
    uid = event_data.get("uid") or generate_uid()
    now_stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    
    # Simple ISO format to ICS format (YYYYMMDDTHHMMSSZ)
    def format_dt(dt_val):
        if not dt_val:
            return ""
        if isinstance(dt_val, str):
            # validation/conversion simple logic
            # Assuming input is "2023-10-01 10:00" or similar
            # For this MVP, let's assume we receive ISO 8601 strings
            dt_val = datetime.fromisoformat(dt_val.replace("Z", "+00:00"))
        
        return dt_val.strftime("%Y%m%dT%H%M%S")

    dtstart = format_dt(event_data["dtstart"])
    dtend = format_dt(event_data["dtend"])
    summary = event_data.get("summary", "New Event")
    description = event_data.get("description", "")
    location = event_data.get("location", "")
    rrule = event_data.get("rrule", "")

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Project Nook//Calendar//EN",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{now_stamp}",
        f"DTSTART:{dtstart}",
        f"DTEND:{dtend}",
        f"SUMMARY:{summary}",
    ]
    
    if description:
        lines.append(f"DESCRIPTION:{description}")
    if location:
        lines.append(f"LOCATION:{location}")
    if rrule:
        lines.append(f"RRULE:{rrule}")
        
    lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    
    return "\r\n".join(lines)

def parse_ics_to_dict(ics_content: str) -> dict:
    """
    Very naive parser for MVP. 
    Assumes 1 VEVENT.
    """
    data = {}
    lines = ics_content.splitlines()
    for line in lines:
        if line.startswith("UID:"):
            data["uid"] = line[4:]
        elif line.startswith("SUMMARY:"):
            data["summary"] = line[8:]
        elif line.startswith("DESCRIPTION:"):
            data["description"] = line[12:]
        elif line.startswith("LOCATION:"):
            data["location"] = line[9:]
        elif line.startswith("RRULE:"):
            data["rrule"] = line[6:]
        elif line.startswith("DTSTART:"):
            # YYYYMMDDTHHMMSS or YYYYMMDDTHHMMSSZ
            val = line[8:]
            # Convert to ISO for frontend
            try:
                dt = datetime.strptime(val.replace("Z", ""), "%Y%m%dT%H%M%S")
                data["dtstart"] = dt.isoformat()
            except:
                data["dtstart"] = val
        elif line.startswith("DTEND:"):
            val = line[6:]
            try:
                dt = datetime.strptime(val.replace("Z", ""), "%Y%m%dT%H%M%S")
                data["dtend"] = dt.isoformat()
            except:
                data["dtend"] = val
                
    return data


def expand_recurring_event(event_data: dict, range_start: datetime, range_end: datetime) -> list:
    """
    Expand a recurring event into individual occurrences within the given range.
    Returns a list of event dicts, each with unique dtstart/dtend but shared metadata.
    """
    rrule_str = event_data.get("rrule")
    if not rrule_str:
        return [event_data]

    try:
        from dateutil.rrule import rrulestr
    except ImportError:
        return [event_data]

    dtstart_str = event_data.get("dtstart", "")
    dtend_str = event_data.get("dtend", "")

    try:
        dtstart = datetime.fromisoformat(dtstart_str)
        dtend = datetime.fromisoformat(dtend_str)
    except (ValueError, TypeError):
        return [event_data]

    duration = dtend - dtstart

    try:
        rule = rrulestr(f"RRULE:{rrule_str}", dtstart=dtstart)
    except (ValueError, TypeError):
        return [event_data]

    occurrences = []
    for dt in rule.between(range_start, range_end, inc=True):
        occurrence = dict(event_data)
        occurrence["dtstart"] = dt.isoformat()
        occurrence["dtend"] = (dt + duration).isoformat()
        occurrence["recurring"] = True
        occurrence["recurrence_id"] = dt.isoformat()
        occurrences.append(occurrence)

    # If no occurrences in range but the original event is in range, return original
    if not occurrences:
        if dtstart >= range_start and dtstart <= range_end:
            return [event_data]
        return []

    return occurrences
