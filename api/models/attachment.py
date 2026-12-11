from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class AttachmentMetadata(BaseModel):
    id: int
    visit_id: int
    user_id: str
    filename: str
    content_type: str
    file_size: int
    storage_path: str
    uploaded_at: datetime

    class ConfigDict:
        from_attributes = True
