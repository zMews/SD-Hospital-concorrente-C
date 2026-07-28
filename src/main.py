import argparse
from multiprocessing import freeze_support

from experiments.processes import run_processes
from experiments.sequential import run_sequential
from experiments.threads import run_threads


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Simulação de atendimento hospitalar concorrente."
    )

    parser.add_argument(
        "--mode",
        choices=["sequential", "threads", "processes"],
        required=True,
    )

    parser.add_argument(
        "--operations",
        type=int,
        default=10000,
    )

    parser.add_argument(
        "--workers",
        type=int,
        default=4,
    )

    parser.add_argument(
        "--queue-capacity",
        type=int,
        default=1024,
    )

    parser.add_argument(
        "--output",
        type=str,
        default=None,
    )

    parser.add_argument(
        "--unsafe",
        action="store_true",
    )

    return parser


def print_result(result: dict) -> None:
    mode_names = {
        "sequential": "Sequencial",
        "threads": "Threads",
        "processes": "Processos",
    }

    print()
    print(f"Modo de execução: {mode_names[result['mode']]}")
    print(f"Trabalhadores utilizados: {result['workers']}")
    print(
        "Operações solicitadas: "
        f"{result['requested_operations']}"
    )
    print(
        "Operações concluídas: "
        f"{result['completed_operations']}"
    )
    print(
        "Tempo total: "
        f"{result['elapsed_seconds']:.6f} segundos"
    )
    print(
        "Operações por segundo: "
        f"{result['operations_per_second']:.2f}"
    )
    print(
        "Tempo de CPU: "
        f"{result['cpu_seconds']:.6f} segundos"
    )
    print(f"Uso da CPU: {result['cpu_percent']:.2f}%")
    print(f"Uso de memória: {result['memory_mb']:.2f} MB")
    print(
        "Race condition: "
        f"{'Sim' if result['race_condition'] else 'Não'}"
    )
    print(
        "Deadlock: "
        f"{'Sim' if result['deadlock'] else 'Não'}"
    )
    print(f"Arquivo gerado: {result['output_file']}")


def run_experiment(args: argparse.Namespace) -> dict:
    if args.operations <= 0:
        raise ValueError(
            "A quantidade de operações deve ser maior que zero."
        )

    if args.workers <= 0:
        raise ValueError(
            "A quantidade de trabalhadores deve ser maior que zero."
        )

    if args.mode == "sequential":
        output_file = (
            args.output
            or "resultados/atendimentos_sequential.csv"
        )

        return run_sequential(
            operations=args.operations,
            output_file=output_file,
        )

    if args.mode == "threads":
        output_file = (
            args.output
            or "resultados/atendimentos_threads.csv"
        )

        return run_threads(
            operations=args.operations,
            workers=args.workers,
            queue_capacity=args.queue_capacity,
            unsafe_mode=args.unsafe,
            output_file=output_file,
        )

    if args.unsafe:
        raise ValueError(
            "O modo inseguro está disponível apenas para threads."
        )

    output_file = (
        args.output
        or "resultados/atendimentos_processes.csv"
    )

    return run_processes(
        operations=args.operations,
        workers=args.workers,
        output_file=output_file,
    )


def main() -> None:
    parser = create_parser()
    args = parser.parse_args()

    try:
        result = run_experiment(args)
        print_result(result)
    except ValueError as error:
        parser.error(str(error))
    except KeyboardInterrupt:
        print("\nExecução interrompida pelo usuário.")
    except Exception as error:
        print(f"\nErro durante a execução: {error}")


if __name__ == "__main__":
    freeze_support()
    main()