from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

class Machine(Base):
    __tablename__ = "machines"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    machine_type = Column(String)  # Фрезерный, токарный и т.д.
    status = Column(String, default="offline")  # online/offline/error/maintenance
    last_seen = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    status_history = relationship("MachineStatus", back_populates="machine")
    programs = relationship("ProgramRun", back_populates="machine")

class MachineStatus(Base):
    __tablename__ = "machine_status"
    
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id"))
    status = Column(String)  # working/idle/error/off
    current_program = Column(String, nullable=True)
    spindle_speed = Column(Float, nullable=True)  # Об/мин
    feed_rate = Column(Float, nullable=True)  # Подача мм/мин
    temperature = Column(Float, nullable=True)  # Температура шпинделя
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    
    machine = relationship("Machine", back_populates="status_history")

class ProgramRun(Base):
    __tablename__ = "program_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("machines.id"))
    program_name = Column(String)
    start_time = Column(DateTime(timezone=True))
    end_time = Column(DateTime(timezone=True), nullable=True)
    parts_completed = Column(Integer, default=0)
    
    machine = relationship("Machine", back_populates="programs")