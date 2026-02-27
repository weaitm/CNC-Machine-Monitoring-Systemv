from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, timedelta
from typing import List
from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/api/v1/stats", tags=["statistics"])

@router.get("/machines/{machine_id}", response_model=schemas.MachineStats)
def get_machine_stats(
    machine_id: int, 
    days: int = 7,
    db: Session = Depends(get_db)
):
    """Получить статистику работы станка за последние N дней"""
    machine = db.query(models.Machine).filter(models.Machine.id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
    
    since_date = datetime.utcnow() - timedelta(days=days)
    
    # Получаем все статусы за период
    statuses = db.query(models.MachineStatus).filter(
        models.MachineStatus.machine_id == machine_id,
        models.MachineStatus.timestamp >= since_date
    ).all()
    
    # Получаем все выполненные программы
    programs = db.query(models.ProgramRun).filter(
        models.ProgramRun.machine_id == machine_id,
        models.ProgramRun.start_time >= since_date,
        models.ProgramRun.end_time != None
    ).all()
    
    # Считаем статистику
    total_seconds = 0
    working_seconds = 0
    error_count = 0
    total_parts = 0
    
    for status in statuses:
        # Тут должна быть более сложная логика, но для примера - упростим
        if status.status == "working":
            working_seconds += 1  # каждое обновление статуса считаем за 1 минуту
        elif status.status == "error":
            error_count += 1
        total_seconds += 1
    
    for program in programs:
        total_parts += program.parts_completed
    
    # Избегаем деления на ноль
    if total_seconds > 0:
        efficiency = (working_seconds / total_seconds) * 100
    else:
        efficiency = 0
    
    return schemas.MachineStats(
        total_runtime=working_seconds / 60,  # в часах
        idle_time=(total_seconds - working_seconds) / 60,
        error_count=error_count,
        parts_produced=total_parts,
        efficiency=efficiency
    )

@router.get("/summary")
def get_summary_stats(db: Session = Depends(get_db)):
    """Получить общую статистику по всем станкам"""
    total_machines = db.query(models.Machine).count()
    active_machines = db.query(models.Machine).filter(
        models.Machine.status == "working"
    ).count()
    machines_with_errors = db.query(models.Machine).filter(
        models.Machine.status == "error"
    ).count()
    
    # Общее количество деталей за последние 24 часа
    last_24h = datetime.utcnow() - timedelta(hours=24)
    total_parts_24h = db.query(func.sum(models.ProgramRun.parts_completed)).filter(
        models.ProgramRun.end_time >= last_24h
    ).scalar() or 0
    
    return {
        "total_machines": total_machines,
        "active_machines": active_machines,
        "machines_with_errors": machines_with_errors,
        "idle_machines": total_machines - active_machines - machines_with_errors,
        "total_parts_last_24h": total_parts_24h
    }