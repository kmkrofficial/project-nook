from typing import Optional
from pydantic import BaseModel, Field

class DAVHeaders(BaseModel):
    depth: str = Field(default="0", alias="Depth")
    if_match: Optional[str] = Field(default=None, alias="If-Match")
    content_type: str = Field(default="application/xml", alias="Content-Type")

    # In FastAPI, we get headers individually, so we might not use this model 
    # directly as a request body, but as a utility or dependency.
