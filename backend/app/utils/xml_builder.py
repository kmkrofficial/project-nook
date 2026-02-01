from typing import List, Dict, Optional
import xml.etree.ElementTree as ET
from xml.dom import minidom

DAV_NS = "DAV:"
XML_HEADER = '<?xml version="1.0" encoding="utf-8" ?>\n'

def _element(name: str, text: Optional[str] = None, children: List[ET.Element] = None, attributes: Dict = None) -> ET.Element:
    """Helper to create an Element with the default DAV namespace."""
    # Note: ElementTree handling of namespaces can be verbose. 
    # Valid DAV XML usually uses <D:propfind xmlns:D="DAV:"> or just default xmlns="DAV:"
    # We will use default namespace for simplicity unless clients complain.
    
    # However, to be strict, we might want to register the namespace.
    # But ET behavior varies.
    # Let's create element with full qualified name.
    
    tag = f"{{{DAV_NS}}}{name}"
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
    # Register namespace to avoid ns0 prefix everywhere if possible, 
    # but strictly speaking ns0 is valid xml.
    ET.register_namespace("", DAV_NS)
    rough_string = ET.tostring(element, encoding="utf-8")
    reparsed = minidom.parseString(rough_string)
    return reparsed.toprettyxml(indent="  ")
