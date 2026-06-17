from pydantic import BaseModel

class UserInput(BaseModel):
    keyword: str
    mood: str