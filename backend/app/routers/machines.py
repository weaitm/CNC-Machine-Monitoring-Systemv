from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/v1/machines", tags=["machines"])

@router.post("/", response_model=schemas.MachineResponse)
def create_machine(machine: schemas.MachineCreate, db: Session = Depends(get_db)):
    """Регистрация нового станка в системе"""
    db_machine = models.Machine(**machine.dict())
    db.add(db_machine)
    db.commit()
    db.refresh(db_machine)
    return db_machine

@router.get("/", response_model=List[schemas.MachineResponse])
def list_machines(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Получить список всех станков"""
    machines = db.query(models.Machine).offset(skip).limit(limit).all()
    return machines

@router.get("/{machine_id}", response_model=schemas.MachineDetailResponse)
def get_machine(machine_id: int, db: Session = Depends(get_db)):
    """Получить детальную информацию о станке"""
    machine = db.query(models.Machine).filter(models.Machine.id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
    return machine

@router.post("/{machine_id}/status", response_model=schemas.MachineStatusResponse)
def update_status(
    machine_id: int, 
    status_update: schemas.MachineStatusUpdate, 
    db: Session = Depends(get_db)
):
    """Обновить статус станка (поступает от станка каждые N секунд)"""
    machine = db.query(models.Machine).filter(models.Machine.id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
    
    # Обновляем статус машины
    machine.status = status_update.status
    machine.last_seen = datetime.utcnow()
    
    # Создаем запись в истории статусов
    status_entry = models.MachineStatus(
        machine_id=machine_id,
        **status_update.dict(exclude_unset=True)
    )
    db.add(status_entry)
    db.commit()
    db.refresh(status_entry)
    
    return status_entry

@router.post("/{machine_id}/program/start")
def start_program(
    machine_id: int, 
    program: schemas.ProgramStart, 
    db: Session = Depends(get_db)
):
    """Начать выполнение программы на станке"""
    machine = db.query(models.Machine).filter(models.Machine.id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
    
    # Завершаем предыдущую незавершенную программу если есть
    active_program = db.query(models.ProgramRun).filter(
        models.ProgramRun.machine_id == machine_id,
        models.ProgramRun.end_time == None
    ).first()
    
    if active_program:
        active_program.end_time = datetime.utcnow()
    
    # Создаем новую запись о запуске программы
    program_run = models.ProgramRun(
        machine_id=machine_id,
        program_name=program.program_name,
        start_time=datetime.utcnow()
    )
    db.add(program_run)
    db.commit()
    
    return {"message": "Program started", "program_id": program_run.id}

@router.post("/{machine_id}/program/{program_id}/end")
def end_program(
    machine_id: int, 
    program_id: int,
    program_end: schemas.ProgramEnd,
    db: Session = Depends(get_db)
):
    """Завершить выполнение программы"""
    program = db.query(models.ProgramRun).filter(
        models.ProgramRun.id == program_id,
        models.ProgramRun.machine_id == machine_id
    ).first()
    
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    program.end_time = datetime.utcnow()
    program.parts_completed = program_end.parts_completed
    
    db.commit()
    
    return {"message": "Program ended", "runtime_hours": (program.end_time - program.start_time).total_seconds() / 3600}