"""
Funções puras de regra de negócio da gamificação (cálculo de níveis e recompensas).
Manter essas regras isoladas facilita testes unitários e evita duplicação nas rotas.
"""

from app.db.models import DificuldadeQuest

# Tabela padrão de recompensas caso o usuário não informe valores customizados ao criar a quest
RECOMPENSAS_PADRAO: dict[DificuldadeQuest, tuple[int, int]] = {
    DificuldadeQuest.FACIL: (25, 10),     # (XP, créditos)
    DificuldadeQuest.MEDIA: (50, 25),
    DificuldadeQuest.DIFICIL: (100, 60),
}


def calcular_nivel_por_xp(xp: int, xp_por_nivel: int = 100) -> int:
    """
    Calcula o nível atual com base no XP acumulado.
    Exemplo com xp_por_nivel=100:
    - 0 a 99 XP   -> Nível 1
    - 100 a 199   -> Nível 2
    - 200 a 299   -> Nível 3
    """
    if xp < 0:
        return 1
    return (xp // xp_por_nivel) + 1


def calcular_xp_proximo_nivel(nivel_atual: int, xp_por_nivel: int = 100) -> int:
    """Retorna o total de XP necessário para alcançar o próximo nível."""
    return nivel_atual * xp_por_nivel


def obter_recompensas_padrao(dificuldade: DificuldadeQuest) -> tuple[int, int]:
    """Retorna (xp, creditos) padrão para a dificuldade informada."""
    return RECOMPENSAS_PADRAO[dificuldade]
