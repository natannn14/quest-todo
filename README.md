# ⚔️ Quest To-Do

Criei o Quest To-Do para uso próprio. A ideia é transformar meus estudos e as demandas do meu estágio em TI/infraestrutura em missões de RPG. Assim eu me obrigo a manter a disciplina e a evoluir um pouco todo dia, em vez de deixar tudo numa lista de tarefas esquecida.

## Como funciona

- Cada tarefa vira uma **quest**, com dificuldade (Fácil, Média ou Difícil) e um **atributo** do personagem: Infraestrutura, Segurança, Código, Físico ou outro que eu criar.
- Quando concluo uma quest, ganho **XP** e **créditos de lazer**.
- O XP faz o personagem e o atributo **subirem de nível**, e o XP total define a **patente** (de Recruta até Lenda).
- Os créditos são gastos na **loja de recompensas**, com coisas como "1h de jogo" ou "assistir a um filme". Lazer só depois de cumprir as missões.

## Rodando localmente

Precisa ter Docker e Docker Compose instalados.

```bash
cp .env.example .env   # ajuste a senha do banco se quiser
docker compose up -d --build
```

Depois é só abrir **http://localhost:8000** no navegador.
