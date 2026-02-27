from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List

class MachineBase(BaseModel):
    name: str
    machine_type: str

class MachineCreate(MachineBase):
    pass

class MachineStatusUpdate(BaseModel):
    status: str
    current_program: Optional[str] = None
    spindle_speed: Optional[float] = None
    feed_rate: Optional[float] = None
    temperature: Optional[float] = None

class MachineStatusResponse(BaseModel):
    status: str
    current_program: Optional[str]
    spindle_speed: Optional[float]
    feed_rate: Optional[float]
    temperature: Optional[float]
    timestamp: datetime
    
    class Config:
        from_attributes = True

class MachineResponse(MachineBase):
    id: int
    status: str
    last_seen: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True

class MachineDetailResponse(MachineResponse):
    status_history: List[MachineStatusResponse] = []
    
    class Config:
        from_attributes = True

class ProgramStart(BaseModel):
    program_name: str

class ProgramEnd(BaseModel):
    parts_completed: int

class MachineStats(BaseModel):
    total_runtime: float  # в часах
    idle_time: float
    error_count: int
    parts_produced: int
    efficiency: float  # в процентах