"""
Real DAV client integration tests — exercise the full CalDAV/CardDAV
protocol surface with proper XML bodies, verifying multi-status responses.
"""
import pytest
from httpx import AsyncClient, BasicAuth
from app.core.security import get_password_hash
from app.models.user import User

CALDAV_NS = "urn:ietf:params:xml:ns:caldav"
DAV_NS = "DAV:"

# --------------- helpers ---------------

async def _seed_user(session) -> tuple[User, BasicAuth]:
    password = "testpass123"
    user = User(email="davuser@nook.test", hashed_password=get_password_hash(password), is_active=True)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user, BasicAuth(username=user.email, password=password)


SAMPLE_VEVENT = """\
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Nook//Test//EN
BEGIN:VEVENT
UID:evt-001@nook.test
DTSTART:20260315T100000Z
DTEND:20260315T110000Z
SUMMARY:Integration test event
END:VEVENT
END:VCALENDAR"""

SAMPLE_VCARD = """\
BEGIN:VCARD
VERSION:3.0
FN:Jane Doe
N:Doe;Jane;;;
EMAIL:jane@example.com
UID:card-001@nook.test
END:VCARD"""


# --------------- OPTIONS ---------------

@pytest.mark.asyncio
async def test_options_advertises_dav_level(client: AsyncClient, session):
    user, auth = await _seed_user(session)
    resp = await client.request("OPTIONS", f"/api/v1/dav/{user.id}", auth=auth)
    assert resp.status_code == 200
    dav_header = resp.headers.get("dav", "")
    assert "calendar-access" in dav_header
    assert "addressbook" in dav_header


# --------------- PROPFIND root ---------------

@pytest.mark.asyncio
async def test_propfind_root_returns_principal(client: AsyncClient, session):
    user, auth = await _seed_user(session)
    resp = await client.request("PROPFIND", "/api/v1/dav/me", auth=auth, headers={"Depth": "0"})
    assert resp.status_code == 207
    body = resp.text
    assert "<current-user-principal>" in body or "current-user-principal" in body
    assert f"/dav/{user.id}/" in body


# --------------- MKCALENDAR ---------------

@pytest.mark.asyncio
async def test_mkcalendar_creates_collection(client: AsyncClient, session):
    user, auth = await _seed_user(session)
    resp = await client.request("MKCALENDAR", f"/api/v1/dav/{user.id}/work-cal", auth=auth)
    assert resp.status_code == 201

    # second attempt should fail (already exists)
    resp2 = await client.request("MKCALENDAR", f"/api/v1/dav/{user.id}/work-cal", auth=auth)
    assert resp2.status_code == 405


# --------------- MKCOL (addressbook) ---------------

@pytest.mark.asyncio
async def test_mkcol_creates_addressbook(client: AsyncClient, session):
    user, auth = await _seed_user(session)
    resp = await client.request("MKCOL", f"/api/v1/dav/{user.id}/personal-contacts", auth=auth)
    assert resp.status_code == 201


# --------------- PUT + GET resource ---------------

@pytest.mark.asyncio
async def test_put_and_get_ics_resource(client: AsyncClient, session):
    user, auth = await _seed_user(session)
    # ensure collection exists
    await client.request("MKCALENDAR", f"/api/v1/dav/{user.id}/calendar", auth=auth)

    # PUT a .ics
    resp = await client.put(
        f"/api/v1/dav/{user.id}/calendar/evt-001.ics",
        content=SAMPLE_VEVENT,
        auth=auth,
        headers={"Content-Type": "text/calendar"},
    )
    assert resp.status_code == 201

    # GET it back
    get_resp = await client.get(f"/api/v1/dav/{user.id}/calendar/evt-001.ics", auth=auth)
    assert get_resp.status_code == 200
    assert "VEVENT" in get_resp.text
    assert "Integration test event" in get_resp.text


@pytest.mark.asyncio
async def test_put_and_get_vcf_resource(client: AsyncClient, session):
    user, auth = await _seed_user(session)
    await client.request("MKCOL", f"/api/v1/dav/{user.id}/contacts", auth=auth)

    resp = await client.put(
        f"/api/v1/dav/{user.id}/contacts/card-001.vcf",
        content=SAMPLE_VCARD,
        auth=auth,
        headers={"Content-Type": "text/vcard"},
    )
    assert resp.status_code == 201

    get_resp = await client.get(f"/api/v1/dav/{user.id}/contacts/card-001.vcf", auth=auth)
    assert get_resp.status_code == 200
    assert "Jane Doe" in get_resp.text


# --------------- DELETE ---------------

@pytest.mark.asyncio
async def test_delete_resource(client: AsyncClient, session):
    user, auth = await _seed_user(session)
    await client.request("MKCALENDAR", f"/api/v1/dav/{user.id}/calendar", auth=auth)
    await client.put(
        f"/api/v1/dav/{user.id}/calendar/evt-001.ics",
        content=SAMPLE_VEVENT, auth=auth, headers={"Content-Type": "text/calendar"},
    )

    del_resp = await client.delete(f"/api/v1/dav/{user.id}/calendar/evt-001.ics", auth=auth)
    assert del_resp.status_code == 204

    # verify gone
    get_resp = await client.get(f"/api/v1/dav/{user.id}/calendar/evt-001.ics", auth=auth)
    assert get_resp.status_code == 404


# --------------- PROPFIND on collection ---------------

@pytest.mark.asyncio
async def test_collection_propfind_lists_resources(client: AsyncClient, session):
    user, auth = await _seed_user(session)
    await client.request("MKCALENDAR", f"/api/v1/dav/{user.id}/calendar", auth=auth)
    await client.put(
        f"/api/v1/dav/{user.id}/calendar/evt-001.ics",
        content=SAMPLE_VEVENT, auth=auth, headers={"Content-Type": "text/calendar"},
    )

    resp = await client.request(
        "PROPFIND", f"/api/v1/dav/{user.id}/calendar",
        auth=auth, headers={"Depth": "1"},
    )
    assert resp.status_code == 207
    assert "evt-001.ics" in resp.text


# --------------- REPORT calendar-multiget ---------------

@pytest.mark.asyncio
async def test_report_calendar_multiget(client: AsyncClient, session):
    user, auth = await _seed_user(session)
    await client.request("MKCALENDAR", f"/api/v1/dav/{user.id}/calendar", auth=auth)
    await client.put(
        f"/api/v1/dav/{user.id}/calendar/evt-001.ics",
        content=SAMPLE_VEVENT, auth=auth, headers={"Content-Type": "text/calendar"},
    )

    multiget_body = f"""\
<?xml version="1.0" encoding="utf-8"?>
<C:calendar-multiget xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">
  <D:prop>
    <D:getetag/>
    <C:calendar-data/>
  </D:prop>
  <D:href>/api/v1/dav/{user.id}/calendar/evt-001.ics</D:href>
</C:calendar-multiget>"""

    resp = await client.request(
        "REPORT", f"/api/v1/dav/{user.id}/calendar",
        content=multiget_body, auth=auth,
        headers={"Content-Type": "application/xml"},
    )
    assert resp.status_code == 207
    assert "VEVENT" in resp.text
    assert "Integration test event" in resp.text


# --------------- REPORT calendar-query ---------------

@pytest.mark.asyncio
async def test_report_calendar_query_returns_all(client: AsyncClient, session):
    user, auth = await _seed_user(session)
    await client.request("MKCALENDAR", f"/api/v1/dav/{user.id}/calendar", auth=auth)
    await client.put(
        f"/api/v1/dav/{user.id}/calendar/evt-001.ics",
        content=SAMPLE_VEVENT, auth=auth, headers={"Content-Type": "text/calendar"},
    )

    query_body = """\
<?xml version="1.0" encoding="utf-8"?>
<C:calendar-query xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">
  <D:prop>
    <D:getetag/>
    <C:calendar-data/>
  </D:prop>
  <C:filter>
    <C:comp-filter name="VCALENDAR">
      <C:comp-filter name="VEVENT"/>
    </C:comp-filter>
  </C:filter>
</C:calendar-query>"""

    resp = await client.request(
        "REPORT", f"/api/v1/dav/{user.id}/calendar",
        content=query_body, auth=auth,
        headers={"Content-Type": "application/xml"},
    )
    assert resp.status_code == 207
    assert "VEVENT" in resp.text


# --------------- Auth required ---------------

@pytest.mark.asyncio
async def test_dav_unauthenticated_rejected(client: AsyncClient):
    resp = await client.request("PROPFIND", "/api/v1/dav/me")
    assert resp.status_code == 401
