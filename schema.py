from pydantic import BaseModel, EmailStr, ConfigDict, field_serializer
from typing import Optional
from datetime import datetime

class UserRegistrationSchema(BaseModel):
    """Schema for user registration response"""

    id: int
    registration_id: str
    full_name: str
    district: str
    taluk: str
    email: Optional[str]
    mobile_number: str
    login_id: str
    is_verified: bool
    created_at: datetime
    
    @field_serializer('created_at')
    def serialize_datetime(self, value: datetime, _info):
        """Serialize datetime to ISO format string"""
        return value.isoformat() if value else None
    
    model_config = ConfigDict(
        from_attributes=True
    )
