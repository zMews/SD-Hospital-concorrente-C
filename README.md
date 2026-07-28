# Hospital Concorrente em Python

## Requisitos

* Python 3.12 ou superior
* Docker Desktop

## Criar ambiente virtual

```powershell
python -m venv .venv
```

## Ativar ambiente virtual

```powershell
.\.venv\Scripts\Activate.ps1
```

Caso o PowerShell bloqueie a ativação:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Depois:

```powershell
.\.venv\Scripts\Activate.ps1
```

## Instalar dependências

```powershell
pip install -r requirements.txt
```

## Execução sequencial

```powershell
python src\main.py --mode sequential --operations 10000
```

## Execução com threads

```powershell
python src\main.py --mode threads --workers 4 --operations 10000
```

## Execução com processos

```powershell
python src\main.py --mode processes --workers 4 --operations 10000
```

## Execução com race condition

```powershell
python src\main.py --mode threads --workers 4 --operations 10000 --unsafe
```

## Alterar a capacidade da fila

```powershell
python src\main.py --mode threads --workers 4 --operations 10000 --queue-capacity 100
```

## Executar os experimentos obrigatórios

```powershell
python src\experiments\runner.py
```

Esse comando executa:

```text
10.000 operações
100.000 operações
1.000.000 operações
```

## Teste rápido dos experimentos

```powershell
python src\experiments\runner.py --operations 1000 --workers 2 4
```

## Executar com diferentes quantidades de trabalhadores

```powershell
python src\experiments\runner.py --workers 1 2 4 8
```

## Incluir execução insegura nos experimentos

```powershell
python src\experiments\runner.py --workers 4 --include-unsafe
```

## Criar a imagem Docker

```powershell
docker build -t hospital-concorrente-python .
```

## Executar no Docker

```powershell
docker run --rm hospital-concorrente-python
```

## Executar sequencialmente no Docker

```powershell
docker run --rm hospital-concorrente-python python src/main.py --mode sequential --operations 10000
```

## Executar com threads no Docker

```powershell
docker run --rm hospital-concorrente-python python src/main.py --mode threads --workers 4 --operations 10000
```

## Executar com processos no Docker

```powershell
docker run --rm hospital-concorrente-python python src/main.py --mode processes --workers 4 --operations 10000
```

## Salvar resultados do Docker no computador

```powershell
docker run --rm -v "${PWD}\resultados:/app/resultados" hospital-concorrente-python
```

## Executar 1 milhão de operações no Docker

```powershell
docker run --rm -v "${PWD}\resultados:/app/resultados" hospital-concorrente-python python src/main.py --mode threads --workers 4 --operations 1000000
```

## Desativar o ambiente virtual

```powershell
deactivate
```

*Readme.md feito com auxílio de IA*
