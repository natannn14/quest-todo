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
cp .env.example .env   # defina AUTH_EMAIL, AUTH_PASSWORD e gere uma AUTH_SECRET_KEY
docker compose up -d --build
```

Depois é só abrir **http://localhost:8000** no navegador e entrar com o e-mail e a senha definidos no `.env`.

## Segurança

- Login de usuário único com cookie de sessão `HttpOnly` e `SameSite=Lax`, assinado com HMAC. As credenciais ficam só em variáveis de ambiente.
- Todas as rotas `/api/*` exigem login, exceto o login e o healthcheck.
- Rate limit por IP: 5 tentativas de login por minuto e 60 escritas por minuto.
- Security headers e erros 500 genéricos (sem stack trace).
- Travas `SELECT ... FOR UPDATE` contra race conditions em XP, créditos e resgates.

## Deploy no Render

O `render.yaml` cria o Web Service (Docker) e um PostgreSQL gerenciado. Para usar: **New → Blueprint** no Render, escolha este repositório e informe `AUTH_EMAIL` e `AUTH_PASSWORD` quando o painel pedir. A `AUTH_SECRET_KEY` é gerada automaticamente.
