"""
Tipos de entrada reaproveitados pelos schemas e rotas: recusam na borda (422)
o que o PostgreSQL não aceitaria (500) ou o que ficaria gravado vazio.
"""

from typing import Annotated

from pydantic import AfterValidator, Field, StringConstraints

# Maior valor de uma coluna INTEGER no PostgreSQL
MAIOR_INTEIRO = 2_147_483_647

IdBanco = Annotated[int, Field(gt=0, le=MAIOR_INTEIRO)]


def _sem_caractere_nulo(valor: str) -> str:
    if "\x00" in valor:
        raise ValueError("O texto contém um caractere inválido.")
    return valor


def texto(minimo: int = 0, maximo: int = 1000):
    """Texto sem espaços nas pontas; o tamanho mínimo vale DEPOIS de removê-los."""
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=minimo, max_length=maximo),
        AfterValidator(_sem_caractere_nulo),
    ]
