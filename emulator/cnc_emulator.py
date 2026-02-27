#!/usr/bin/env python3
"""
Эмулятор ЧПУ станка для тестирования системы мониторинга
Отправляет случайные статусы на API каждые 10 секунд
"""

import requests
import random
import time
import argparse
from datetime import datetime
import json

class CNCEmulator:
    def __init__(self, machine_id, api_url):
        self.machine_id = machine_id
        self.api_url = api_url.rstrip('/')
        self.statuses = ["working", "idle", "error"]
        self.programs = ["drill_pattern_1.nc", "pocket_milling_3.nc", "surface_finish_2.nc", None]
        self.current_program = None
        self.running = True
        
    def generate_status(self):
        """Генерирует случайный статус станка"""
        # Если станок в работе, увеличиваем вероятность остаться в работе
        if hasattr(self, 'last_status') and self.last_status == "working":
            weights = [0.8, 0.15, 0.05]  # 80% остаться в работе
        else:
            weights = [0.4, 0.4, 0.2]  # равномерное распределение
        
        status = random.choices(self.statuses, weights=weights)[0]
        
        # Обновляем программу если статус working
        if status == "working":
            if not self.current_program or random.random() < 0.1:  # 10% шанс сменить программу
                self.current_program = random.choice([p for p in self.programs if p is not None])
        else:
            self.current_program = None
            
        # Генерируем случайные показатели
        data = {
            "status": status,
            "current_program": self.current_program,
            "spindle_speed": random.randint(0, 12000) if status == "working" else 0,
            "feed_rate": round(random.uniform(0, 2000), 2) if status == "working" else 0,
            "temperature": round(random.uniform(20, 45) + random.random() * 10, 1)
        }
        
        self.last_status = status
        return data
    
    def send_status(self, data):
        """Отправляет статус на API"""
        try:
            response = requests.post(
                f"{self.api_url}/api/v1/machines/{self.machine_id}/status",
                json=data,
                timeout=5
            )
            
            if response.status_code == 200:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] ✓ Статус отправлен: {data}")
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] ✗ Ошибка: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] ✗ Ошибка соединения: {e}")
    
    def start_program(self, program_name):
        """Начинает новую программу"""
        try:
            response = requests.post(
                f"{self.api_url}/api/v1/machines/{self.machine_id}/program/start",
                json={"program_name": program_name},
                timeout=5
            )
            
            if response.status_code == 200:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] ✓ Программа запущена: {program_name}")
                return response.json().get("program_id")
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] ✗ Ошибка запуска программы: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] ✗ Ошибка соединения: {e}")
        
        return None
    
    def end_program(self, program_id, parts):
        """Завершает программу"""
        try:
            response = requests.post(
                f"{self.api_url}/api/v1/machines/{self.machine_id}/program/{program_id}/end",
                json={"parts_completed": parts},
                timeout=5
            )
            
            if response.status_code == 200:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] ✓ Программа завершена, деталей: {parts}")
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] ✗ Ошибка завершения программы: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] ✗ Ошибка соединения: {e}")
    
    def run(self):
        """Основной цикл эмуляции"""
        print(f"🚀 Запуск эмулятора станка ID: {self.machine_id}")
        print(f"📡 API URL: {self.api_url}")
        print("Нажмите Ctrl+C для остановки\n")
        
        program_id = None
        program_started = False
        
        try:
            while self.running:
                data = self.generate_status()
                
                # Если станок начал работать и программа еще не запущена - запускаем
                if data["status"] == "working" and not program_started and data["current_program"]:
                    program_id = self.start_program(data["current_program"])
                    program_started = True
                    parts_count = 0
                
                # Если станок перестал работать и программа была запущена - завершаем
                elif data["status"] != "working" and program_started and program_id:
                    parts = random.randint(1, 10)  # Сколько деталей сделали
                    self.end_program(program_id, parts)
                    program_started = False
                    program_id = None
                
                # Отправляем статус
                self.send_status(data)
                
                time.sleep(10)  # Отправляем статус каждые 10 секунд
                
        except KeyboardInterrupt:
            print("\n🛑 Эмулятор остановлен")
            if program_started and program_id:
                # Завершаем программу при остановке
                self.end_program(program_id, 0)

def main():
    parser = argparse.ArgumentParser(description="Эмулятор ЧПУ станка")
    parser.add_argument("--machine-id", type=int, required=True, help="ID станка в системе")
    parser.add_argument("--api-url", default="http://localhost:8000", help="URL API (по умолчанию: http://localhost:8000)")
    
    args = parser.parse_args()
    
    emulator = CNCEmulator(args.machine_id, args.api_url)
    emulator.run()

if __name__ == "__main__":
    main()