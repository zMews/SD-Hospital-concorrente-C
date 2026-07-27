import csv
import os
import threading
import time
from collections import deque
from pathlib import Path

import psutil

try:
    from .sequential import process_patient
except ImportError:
    from sequential import process_patient


class SharedHospital:
    def __init__(
        self,
        queue_capacity: int,
        unsafe_mode: bool,
    ) -> None:
        self.queue = deque()
        self.queue_capacity = queue_capacity
        self.unsafe_mode = unsafe_mode
        self.finished = False
        self.completed = 0
        self.condition = threading.Condition()
        self.file_lock = threading.Lock()
        self.counter_lock = threading.Lock()


def doctor_worker(
    hospital: SharedHospital,
    worker_id: int,
    writer: csv.writer,
) -> None:
    while True:
        with hospital.condition:
            while not hospital.queue and not hospital.finished:
                hospital.condition.wait()

            if not hospital.queue and hospital.finished:
                return

            patient_id = hospital.queue.popleft()
            hospital.condition.notify_all()

        result = process_patient(patient_id)

        if hospital.unsafe_mode:
            writer.writerow([patient_id, worker_id, result])

            current_value = hospital.completed
            time.sleep(0)
            hospital.completed = current_value + 1
        else:
            with hospital.file_lock:
                writer.writerow([patient_id, worker_id, result])

            with hospital.counter_lock:
                hospital.completed += 1


def run_threads(
    operations: int,
    workers: int = 4,
    queue_capacity: int = 1024,
    unsafe_mode: bool = False,
    output_file: str = "resultados/atendimentos_threads.csv",
) -> dict:
    if operations <= 0:
        raise ValueError("A quantidade de operações deve ser maior que zero.")

    if workers <= 0:
        raise ValueError("A quantidade de threads deve ser maior que zero.")

    if queue_capacity <= 0:
        raise ValueError("A capacidade da fila deve ser maior que zero.")

    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    process = psutil.Process(os.getpid())
    hospital = SharedHospital(queue_capacity, unsafe_mode)

    memory_before = process.memory_info().rss
    cpu_before = time.process_time()
    start_time = time.perf_counter()

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["paciente", "medico", "resultado"])

        threads = [
            threading.Thread(
                target=doctor_worker,
                args=(hospital, worker_id, writer),
                name=f"medico-{worker_id}",
            )
            for worker_id in range(1, workers + 1)
        ]

        for thread in threads:
            thread.start()

        for patient_id in range(1, operations + 1):
            with hospital.condition:
                while len(hospital.queue) >= hospital.queue_capacity:
                    hospital.condition.wait()

                hospital.queue.append(patient_id)
                hospital.condition.notify()

        with hospital.condition:
            hospital.finished = True
            hospital.condition.notify_all()

        for thread in threads:
            thread.join()

    elapsed_seconds = time.perf_counter() - start_time
    cpu_seconds = time.process_time() - cpu_before
    memory_after = process.memory_info().rss

    deadlock_detected = any(thread.is_alive() for thread in threads)
    race_condition_detected = hospital.completed != operations

    operations_per_second = (
        hospital.completed / elapsed_seconds
        if elapsed_seconds > 0
        else 0
    )

    cpu_percent = (
        cpu_seconds / elapsed_seconds * 100
        if elapsed_seconds > 0
        else 0
    )

    memory_mb = max(memory_before, memory_after) / (1024 * 1024)

    return {
        "mode": "threads",
        "workers": workers,
        "requested_operations": operations,
        "completed_operations": hospital.completed,
        "elapsed_seconds": elapsed_seconds,
        "operations_per_second": operations_per_second,
        "cpu_seconds": cpu_seconds,
        "cpu_percent": cpu_percent,
        "memory_mb": memory_mb,
        "race_condition": race_condition_detected,
        "deadlock": deadlock_detected,
        "unsafe_mode": unsafe_mode,
        "queue_capacity": queue_capacity,
        "output_file": str(output_path),
    }


if __name__ == "__main__":
    experiment_result = run_threads(
        operations=10000,
        workers=4,
    )

    print("\nExecução com threads")
    print(f"Threads utilizadas: {experiment_result['workers']}")
    print(
        "Operações solicitadas: "
        f"{experiment_result['requested_operations']}"
    )
    print(
        "Operações concluídas: "
        f"{experiment_result['completed_operations']}"
    )
    print(
        "Tempo total: "
        f"{experiment_result['elapsed_seconds']:.6f} segundos"
    )
    print(
        "Operações por segundo: "
        f"{experiment_result['operations_per_second']:.2f}"
    )
    print(
        "Tempo de CPU: "
        f"{experiment_result['cpu_seconds']:.6f} segundos"
    )
    print(f"Uso da CPU: {experiment_result['cpu_percent']:.2f}%")
    print(f"Uso de memória: {experiment_result['memory_mb']:.2f} MB")
    print(
        "Race condition: "
        f"{'Sim' if experiment_result['race_condition'] else 'Não'}"
    )
    print(
        "Deadlock: "
        f"{'Sim' if experiment_result['deadlock'] else 'Não'}"
    )
    print(f"Arquivo gerado: {experiment_result['output_file']}")