import csv
import os
import time
from pathlib import Path

import psutil


def process_patient(patient_id: int) -> int:
    value = patient_id ^ 0x9E3779B97F4A7C15

    for _ in range(16):
        value ^= value << 13
        value ^= value >> 7
        value ^= value << 17
        value &= 0xFFFFFFFFFFFFFFFF

    return value


def run_sequential(
    operations: int,
    output_file: str = "resultados/atendimentos_sequential.csv",
) -> dict:
    if operations <= 0:
        raise ValueError("A quantidade de operações deve ser maior que zero.")

    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    process = psutil.Process(os.getpid())

    memory_before = process.memory_info().rss
    cpu_before = time.process_time()
    start_time = time.perf_counter()

    completed_operations = 0

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["paciente", "medico", "resultado"])

        for patient_id in range(1, operations + 1):
            result = process_patient(patient_id)
            writer.writerow([patient_id, 1, result])
            completed_operations += 1

    elapsed_seconds = time.perf_counter() - start_time
    cpu_seconds = time.process_time() - cpu_before
    memory_after = process.memory_info().rss

    operations_per_second = (
        completed_operations / elapsed_seconds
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
        "mode": "sequential",
        "workers": 1,
        "requested_operations": operations,
        "completed_operations": completed_operations,
        "elapsed_seconds": elapsed_seconds,
        "operations_per_second": operations_per_second,
        "cpu_seconds": cpu_seconds,
        "cpu_percent": cpu_percent,
        "memory_mb": memory_mb,
        "race_condition": False,
        "deadlock": False,
        "output_file": str(output_path),
    }


if __name__ == "__main__":
    experiment_result = run_sequential(10000)

    print("\nExecução sequencial")
    print(f"Trabalhadores: {experiment_result['workers']}")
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
    print("Race condition: Não")
    print("Deadlock: Não")
    print(f"Arquivo gerado: {experiment_result['output_file']}")