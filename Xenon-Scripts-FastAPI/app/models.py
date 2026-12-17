from typing import Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class ScriptCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=500)
    category: str = Field(default="General", max_length=60)
    content: str = Field(default="", max_length=100000)
    published: bool = True
    featured: bool = False


class ScriptUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)
    category: Optional[str] = Field(default=None, max_length=60)
    content: Optional[str] = Field(default=None, max_length=100000)
    published: Optional[bool] = None
    featured: Optional[bool] = None


class AnnouncementCreate(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=5000)
    author: str = Field(default="Admin", max_length=80)
    type: str = Field(default="update", max_length=40)
    published: bool = True


class AnnouncementUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=150)
    description: Optional[str] = Field(default=None, max_length=5000)
    author: Optional[str] = Field(default=None, max_length=80)
    type: Optional[str] = Field(default=None, max_length=40)
    published: Optional[bool] = None


class SettingsUpdate(BaseModel):
    website_name: Optional[str] = Field(default=None, max_length=100)
    website_description: Optional[str] = Field(default=None, max_length=500)
    discord_invite: Optional[str] = Field(default=None, max_length=300)
    maintenance_mode: Optional[bool] = None
    maintenance_message: Optional[str] = Field(default=None, max_length=1000)
    announcement_banner: Optional[str] = Field(default=None, max_length=300)
    featured_script_id: Optional[str] = Field(default=None, max_length=50)


class MaintenanceRequest(BaseModel):
    enabled: bool
    message: Optional[str] = Field(default=None, max_length=1000)


class SuggestionCreate(BaseModel):
    name: str = Field(default="Anonymous", max_length=60)
    type: str = Field(default="Suggestion", max_length=40)
    text: str = Field(min_length=5, max_length=1500)
