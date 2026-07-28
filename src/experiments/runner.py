import argparse
import csv
import os
from multiprocessing import freeze_support
from pathlib import Path

try:
    from .processes import run_processes
    from .sequential import run_sequential
    from .threads import run_threads
except ImportError:
    from processes import run_processes
    from sequential import run_sequential
    from threads import run_threads


RESULT_FIELDS = [
    "environment",
    "mode",
    "unsafe_mode",
    "workers",
    "requested_operations",
    "completed_operations",
    "elapsed_seconds",
    "operations_per_second",
    "cpu_seconds",
    "cpu_percent",
    "memory_mb",
    "race_condition",
    "deadlock",
    "output_file",
]


def detect_environment() -> str:
    if Path("/.dockerenv").exists():
        return "docker"

    return os.getenv("EXECUTION_ENV", "native")


def save_results(results: list[dict], output_file: str) -> None:
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=RESULT_FIELDS)
        writer.writeheader()

        for result in results:
            writer.writerow(
                {
                    field: result.get(field, "")
                    for field in RESULT_FIELDS
                }
            )


def prepare_result(
    result: dict,
    environment: str,
    unsafe_mode: bool = False,
) -> dict:
    prepared = result.copy()
    prepared["environment"] = environment
    prepared["unsafe_mode"] = unsafe_mode

    return prepared


def print_execution(result: dict) -> None:
    mode = result["mode"]

    if result.get("unsafe_mode"):
        mode = f"{mode}-unsafe"

    print(
        f"{result['environment']} | "
        f"{mode} | "
        f"{result['workers']} trabalhador(es) | "
        f"{result['requested_operations']} operações | "
        f"{result['elapsed_seconds']:.6f}s | "
        f"{result['operations_per_second']:.2f} op/s"
    )


def run_all(
    operations_values: list[int],
    workers_values: list[int],
    include_unsafe: bool,
    keep_details: bool,
) -> list[dict]:
    environment = detect_environment()
    results = []

    details_directory = Path("resultados/detalhes")
    temporary_directory = Path("resultados/temporarios")

    selected_directory = (
        details_directory
        if keep_details
        else temporary_directory
    )

    selected_directory.mkdir(parents=True, exist_ok=True)

    for operations in operations_values:
        sequential_file = selected_directory / (
            f"{environment}_sequential_{operations}.csv"
        )

        sequential_result = run_sequential(
            operations=operations,
            output_file=str(sequential_file),
        )

        prepared_result = prepare_result(
            sequential_result,
            environment,
        )

        results.append(prepared_result)
        print_execution(prepared_result)

        if not keep_details:
            sequential_file.unlink(missing_ok=True)

        for workers in workers_values:
            threads_file = selected_directory / (
                f"{environment}_threads_{operations}_{workers}.csv"
            )

            threads_result = run_threads(
                operations=operations,
                workers=workers,
                output_file=str(threads_file),
            )

            prepared_result = prepare_result(
                threads_result,
                environment,
            )

            results.append(prepared_result)
            print_execution(prepared_result)

            if not keep_details:
                threads_file.unlink(missing_ok=True)

            processes_file = selected_directory / (
                f"{environment}_processes_{operations}_{workers}.csv"
            )

            processes_result = run_processes(
                operations=operations,
                workers=workers,
                output_file=str(processes_file),
            )

            prepared_result = prepare_result(
                processes_result,
                environment,
            )

            results.append(prepared_result)
            print_execution(prepared_result)

            if not keep_details:
                processes_file.unlink(missing_ok=True)

            if include_unsafe:
                unsafe_file = selected_directory / (
                    f"{environment}_threads_unsafe_"
                    f"{operations}_{workers}.csv"
                )

                unsafe_result = run_threads(
                    operations=operations,
                    workers=workers,
                    unsafe_mode=True,
                    output_file=str(unsafe_file),
                )

                prepared_result = prepare_result(
                    unsafe_result,
                    environment,
                    unsafe_mode=True,
                )

                results.append(prepared_result)
                print_execution(prepared_result)

                if not keep_details:
                    unsafe_file.unlink(missing_ok=True)

    if not keep_details:
        try:
            temporary_directory.rmdir()
        except OSError:
            pass

    return results


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Executa os experimentos de desempenho."
    )

    parser.add_argument(
        "--operations",
        type=int,
        nargs="+",
        default=[10000, 100000, 1000000],
    )

    parser.add_argument(
        "--workers",
        type=int,
        nargs="+",
        default=[4],
    )

    parser.add_argument(
        "--include-unsafe",
        action="store_true",
    )

    parser.add_argument(
        "--keep-details",
        action="store_true",
    )

    parser.add_argument(
        "--output",
        default="resultados/experimentos.csv",
    )

    return parser


def main() -> None:
    parser = create_parser()
    args = parser.parse_args()

    if any(value <= 0 for value in args.operations):
        parser.error("Todas as quantidades de operações devem ser positivas.")

    if any(value <= 0 for value in args.workers):
        parser.error("Todas as quantidades de trabalhadores devem ser positivas.")

    results = run_all(
        operations_values=args.operations,
        workers_values=args.workers,
        include_unsafe=args.include_unsafe,
        keep_details=args.keep_details,
    )

    save_results(results, args.output)

    print()
    print(f"Resultados salvos em: {args.output}")


if __name__ == "__main__":
    freeze_support()
    main()