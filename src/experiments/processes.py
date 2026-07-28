import csv
import os
import time
from multiprocessing import freeze_support, get_context
from pathlib import Path

import psutil

try:
    from .sequential import process_patient
except ImportError:
    from sequential import process_patient


def process_worker(patient_id: int) -> tuple[int, int, int, float]:
    result = process_patient(patient_id)

    return (
        patient_id,
        os.getpid(),
        result,
        time.process_time(),
    )


def get_total_memory(process: psutil.Process) -> int:
    total_memory = 0

    try:
        total_memory += process.memory_info().rss
    except psutil.Error:
        pass

    try:
        children = process.children(recursive=True)
    except psutil.Error:
        children = []

    for child in children:
        try:
            total_memory += child.memory_info().rss
        except psutil.Error:
            continue

    return total_memory


def run_processes(
    operations: int,
    workers: int = 4,
    output_file: str = "resultados/atendimentos_processes.csv",
) -> dict:
    if operations <= 0:
        raise ValueError("A quantidade de operações deve ser maior que zero.")

    if workers <= 0:
        raise ValueError("A quantidade de processos deve ser maior que zero.")

    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    current_process = psutil.Process(os.getpid())
    context = get_context()

    memory_before = get_total_memory(current_process)
    peak_memory = memory_before

    parent_cpu_before = time.process_time()
    start_time = time.perf_counter()

    completed_operations = 0
    worker_cpu_times: dict[int, float] = {}
    worker_processes: set[int] = set()

    chunksize = max(
        1,
        min(
            1000,
            operations // max(workers * 20, 1),
        ),
    )

    memory_sample_interval = max(1, operations // 100)

    pool = context.Pool(processes=workers)

    try:
        with output_path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as file:
            writer = csv.writer(file)
            writer.writerow(["paciente", "processo", "resultado"])

            results = pool.imap_unordered(
                process_worker,
                range(1, operations + 1),
                chunksize=chunksize,
            )

            for (
                patient_id,
                process_id,
                result,
                worker_cpu,
            ) in results:
                writer.writerow(
                    [
                        patient_id,
                        process_id,
                        result,
                    ]
                )

                completed_operations += 1
                worker_processes.add(process_id)

                previous_cpu = worker_cpu_times.get(process_id, 0.0)

                if worker_cpu > previous_cpu:
                    worker_cpu_times[process_id] = worker_cpu

                if completed_operations % memory_sample_interval == 0:
                    current_memory = get_total_memory(current_process)
                    peak_memory = max(peak_memory, current_memory)

        current_memory = get_total_memory(current_process)
        peak_memory = max(peak_memory, current_memory)

        pool.close()
        pool.join()

    except BaseException:
        pool.terminate()
        pool.join()
        raise

    elapsed_seconds = time.perf_counter() - start_time
    parent_cpu_seconds = time.process_time() - parent_cpu_before
    workers_cpu_seconds = sum(worker_cpu_times.values())
    cpu_seconds = parent_cpu_seconds + workers_cpu_seconds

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

    memory_mb = peak_memory / (1024 * 1024)

    race_condition_detected = completed_operations != operations

    return {
        "mode": "processes",
        "workers": workers,
        "created_processes": len(worker_processes),
        "requested_operations": operations,
        "completed_operations": completed_operations,
        "elapsed_seconds": elapsed_seconds,
        "operations_per_second": operations_per_second,
        "cpu_seconds": cpu_seconds,
        "cpu_percent": cpu_percent,
        "memory_mb": memory_mb,
        "race_condition": race_condition_detected,
        "deadlock": False,
        "chunksize": chunksize,
        "output_file": str(output_path),
    }


if __name__ == "__main__":
    freeze_support()

    experiment_result = run_processes(
        operations=10000,
        workers=4,
    )

    print("\nExecução com processos")
    print(f"Processos solicitados: {experiment_result['workers']}")
    print(
        "Processos utilizados: "
        f"{experiment_result['created_processes']}"
    )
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