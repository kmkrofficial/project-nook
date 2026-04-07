from typing import List, Dict, Optional
import xml.etree.ElementTree as ET
from xml.dom import minidom
import hashlib

DAV_NS = "DAV:"
CALDAV_NS = "urn:ietf:params:xml:ns:caldav"
CARDDAV_NS = "urn:ietf:params:xml:ns:carddav"
XML_HEADER = '<?xml version="1.0" encoding="utf-8" ?>\n'

def _element(name: str, text: Optional[str] = None, children: List[ET.Element] = None, attributes: Dict = None, ns: str = DAV_NS) -> ET.Element:
    """Helper to create an Element with namespace."""
    tag = f"{{{ns}}}{name}"
    elem = ET.Element(tag, attrib=attributes or {})
    if text is not None:
        elem.text = str(text)
    if children:
        for child in children:
            elem.append(child)
    return elem

def propfind_response(href: str, props: Dict[str, str]) -> str:
    """
    Generates a single <response> block for a resource (used in multistatus).
    In a real implementation, this would likely take a list of resources.
    For now, let's create a full <multistatus> document if we want to return a complete response.
    
    Actually, usually PROPFIND returns a <multistatus> containing multiple <response> elements.
    """
    # Root
    root = _element("multistatus")
    
    # Response
    response = _element("response")
    root.append(response)
    
    # Href
    response.append(_element("href", text=href))
    
    # Propstat -> Prop
    propstat = _element("propstat")
    response.append(propstat)
    
    prop = _element("prop")
    propstat.append(prop)
    
    for key, value in props.items():
        # Keys might need to be namespaced. 
        # If key has no namespace, assume DAV:
        if ":" not in key:
            prop.append(_element(key, text=value))
        else:
            # Handle custom namespaces if needed?
            # For phase 2, we focus on core DAV properties like getetag, getcontenttype
            prop.append(_element(key, text=value))
            
    # Status
    propstat.append(_element("status", text="HTTP/1.1 200 OK"))
    
    # Pretty print
    return _tostring(root)

def current_user_principal(user_id: str) -> str:
    """
    Response to PROPFIND on /dav/{user_id} requesting current-user-principal.
    """
    root = _element("multistatus")
    response = _element("response")
    root.append(response)
    
    response.append(_element("href", text=f"/dav/{user_id}/"))
    
    propstat = _element("propstat")
    response.append(propstat)
    prop = _element("prop")
    propstat.append(prop)
    
    # current-user-principal
    # <current-user-principal><href>...</href></current-user-principal>
    cup = _element("current-user-principal")
    cup.append(_element("href", text=f"/dav/{user_id}/"))
    prop.append(cup)
    
    # resourcetype: collection + principal
    rt = _element("resourcetype")
    rt.append(_element("collection"))
    rt.append(_element("principal"))
    prop.append(rt)
    
    propstat.append(_element("status", text="HTTP/1.1 200 OK"))
    
    return _tostring(root)

def _tostring(element: ET.Element) -> str:
    ET.register_namespace("", DAV_NS)
    ET.register_namespace("C", CALDAV_NS)
    ET.register_namespace("CR", CARDDAV_NS)
    rough_string = ET.tostring(element, encoding="utf-8")
    reparsed = minidom.parseString(rough_string)
    return reparsed.toprettyxml(indent="  ")


def collection_propfind_response(user_id: str, collection: str, resources: List[str]) -> str:
    """PROPFIND response for a collection listing its child resources."""
    root = _element("multistatus")

    # Collection itself
    col_resp = _element("response")
    root.append(col_resp)
    col_resp.append(_element("href", text=f"/dav/{user_id}/{collection}/"))
    propstat = _element("propstat")
    col_resp.append(propstat)
    prop = _element("prop")
    propstat.append(prop)
    rt = _element("resourcetype")
    rt.append(_element("collection"))
    if collection == "calendar" or collection.startswith("calendar"):
        rt.append(_element("calendar", ns=CALDAV_NS))
    elif collection == "contacts" or collection.startswith("contacts"):
        rt.append(_element("addressbook", ns=CARDDAV_NS))
    prop.append(rt)
    prop.append(_element("displayname", text=collection.capitalize()))
    propstat.append(_element("status", text="HTTP/1.1 200 OK"))

    # Child resources
    for res_name in resources:
        resp = _element("response")
        root.append(resp)
        resp.append(_element("href", text=f"/dav/{user_id}/{collection}/{res_name}"))
        ps = _element("propstat")
        resp.append(ps)
        p = _element("prop")
        ps.append(p)
        # ETag based on filename
        etag = hashlib.md5(res_name.encode()).hexdigest()
        p.append(_element("getetag", text=f'"{etag}"'))
        if res_name.endswith(".ics"):
            p.append(_element("getcontenttype", text="text/calendar"))
        elif res_name.endswith(".vcf"):
            p.append(_element("getcontenttype", text="text/vcard"))
        ps.append(_element("status", text="HTTP/1.1 200 OK"))

    return _tostring(root)


def calendar_multiget_response(user_id: str, collection: str, resources: Dict[str, str]) -> str:
    """Response for calendar-multiget and calendar-query REPORT."""
    root = _element("multistatus")

    for res_name, content in resources.items():
        resp = _element("response")
        root.append(resp)
        resp.append(_element("href", text=f"/dav/{user_id}/{collection}/{res_name}"))
        ps = _element("propstat")
        resp.append(ps)
        p = _element("prop")
        ps.append(p)
        etag = hashlib.md5(content.encode()).hexdigest()
        p.append(_element("getetag", text=f'"{etag}"'))
        if res_name.endswith(".ics"):
            p.append(_element("getcontenttype", text="text/calendar"))
            cd = _element("calendar-data", text=content, ns=CALDAV_NS)
            p.append(cd)
        elif res_name.endswith(".vcf"):
            p.append(_element("getcontenttype", text="text/vcard"))
            cd = _element("address-data", text=content, ns=CARDDAV_NS)
            p.append(cd)
        ps.append(_element("status", text="HTTP/1.1 200 OK"))

    return _tostring(root)


def calendar_query_response(user_id: str, collection: str, resources: Dict[str, str]) -> str:
    """Alias for calendar_multiget_response - same format for query results."""
    return calendar_multiget_response(user_id, collection, resources)
