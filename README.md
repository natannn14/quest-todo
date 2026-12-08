# ⚔️ Quest To-Do

Lista de tarefas é fácil de abandonar. No Quest To-Do cada tarefa vira uma missão de RPG: concluir dá pontos, e os pontos liberam o seu lazer.

`Python` `FastAPI` `PostgreSQL` `JavaScript` `Docker` `pytest`

**[Como rodar](#como-rodar)** ou [ver o código](app/)

![Tela principal do Quest To-Do, com o nível do personagem, os atributos e quatro quests pendentes](docs/tela-quests.png)

Três coisas que você consegue fazer:

1. **Anotar uma tarefa como quest**, escolhendo a dificuldade e a área (Infraestrutura, Segurança, Código, Físico ou outra que você criar).
2. **Concluir e ver o personagem evoluir**, com XP, nível e patente.
3. **Trocar créditos por recompensas** que você mesmo cadastra, como "1h de jogo".

*Os prints usam dados fictícios.*

## Por que fiz

Criei o Quest To-Do para uso próprio. A ideia é transformar meus estudos e as demandas do meu estágio em TI/infraestrutura em missões de RPG. Assim eu me obrigo a manter a disciplina e a evoluir um pouco todo dia, em vez de deixar tudo numa lista de tarefas esquecida.

## Como funciona

- Cada tarefa é uma **quest**, com dificuldade (Fácil, Média ou Difícil) e um **atributo** do personagem.
- Quando concluo uma quest, ganho **XP** e **créditos de lazer**.
- O XP faz o personagem e o atributo **subirem de nível**, e o XP total define a **patente** (de Recruta até Lenda).
- Os créditos são gastos na **loja de recompensas**. Lazer só depois de cumprir as missões.

![Loja de recompensas, com dois itens disponíveis, um que ainda não pode ser resgatado e o histórico de XP](docs/tela-loja.png)

## Tecnologias

| Camada | Escolha |
|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy 2.0 |
| Banco | PostgreSQL 16 |
| Front-end | HTML, CSS e JavaScript puros, sem etapa de build, servidos pela própria API |
| Testes e CI | pytest, `node --test` e GitHub Actions |
| Execução e deploy | Docker Compose, Render e Neon |

## Como rodar

Precisa ter Docker e Docker Compose instalados.

```bash
git clone https://github.com/natannn14/quest-todo.git
cd quest-todo
cp .env.example .env
```

No `.env`, defina `AUTH_EMAIL`, `AUTH_PASSWORD` e uma `AUTH_SECRET_KEY` aleatória, que pode ser gerada com:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

A API não inicia enquanto a senha ou a chave forem as do `.env.example`.

Se trocar a `POSTGRES_PASSWORD`, troque também a senha dentro da `DATABASE_URL`. Depois:

```bash
docker compose up -d --build
```

Abra **http://localhost:8000** e entre com o e-mail e a senha do seu `.env`. A aplicação é de usuário único, então não há tela de cadastro. As tabelas e os dados iniciais são criados na primeira inicialização.

A documentação interativa da API fica em `http://localhost:8000/docs` (desligada em produção).

## Testes

Os testes **apagam as tabelas** do banco usado, por isso só aceitam um PostgreSQL em `localhost` cujo nome contenha `test`. Com Python 3.12:

```bash
docker run --rm -d --name quest-testes -p 127.0.0.1:55432:5432 \
  -e POSTGRES_USER=quest_test -e POSTGRES_PASSWORD=quest_test -e POSTGRES_DB=quest_test \
  postgres:16

python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
TEST_DATABASE_URL=postgresql+psycopg://quest_test:quest_test@localhost:55432/quest_test pytest
node --test tests/js/*.test.mjs   # front-end, requer Node.js

docker stop quest-testes
```

A suíte cobre login errado, rotas sem sessão, conclusão repetida, resgate sem saldo, rate limit, requisições simultâneas, validação de entrada e as regras do banco. No GitHub, ela roda a cada push e pull request.

## API

Todas as rotas exigem o cookie de sessão, exceto o login e o healthcheck.

| Método | Rota | O que faz |
|---|---|---|
| `POST` | `/api/auth/login` | Entra e recebe o cookie de sessão |
| `POST` | `/api/auth/logout` | Encerra a sessão no navegador |
| `GET` | `/api/auth/me` | Mostra a sessão atual |
| `GET` | `/api/health` | Verifica se a API responde |
| `GET` `PATCH` | `/api/perfil` | Consulta o personagem ou muda o nome |
| `POST` | `/api/perfil/reset` | Zera XP, créditos e histórico |
| `GET` `POST` | `/api/atributos` | Lista ou cria atributos |
| `DELETE` | `/api/atributos/{id}` | Remove um atributo sem quests |
| `GET` | `/api/ranking` | Lista as patentes e o progresso |
| `GET` | `/api/quests` | Lista quests (`status`, `atributo_id`, `limit`, `offset`) |
| `POST` | `/api/quests` | Cria uma quest |
| `PATCH` | `/api/quests/{id}` | Edita uma quest pendente |
| `PATCH` | `/api/quests/{id}/concluir` | Conclui e credita XP e créditos, uma única vez |
| `DELETE` | `/api/quests/{id}` | Remove uma quest |
| `GET` | `/api/historico` | Lista os ganhos recentes (`limit`) |
| `GET` `POST` | `/api/recompensas` | Lista ou cria itens da loja |
| `POST` | `/api/recompensas/{id}/resgatar` | Troca créditos por um item |
| `DELETE` | `/api/recompensas/{id}` | Remove um item |

## Decisões técnicas e segurança

- **Sem crédito em dobro:** concluir e resgatar travam a linha do usuário (`SELECT ... FOR UPDATE`), então duas requisições ao mesmo tempo são processadas uma de cada vez.
- **Sessão:** cookie `HttpOnly` e `SameSite=Lax`, assinado com HMAC. As credenciais ficam só em variáveis de ambiente.
- **Falha fechada:** um middleware exige login em todo `/api/*`, inclusive em rotas novas.
- **Rate limit por IP:** 5 tentativas de login e 60 escritas por minuto. O contador fica na memória do processo e zera quando ele reinicia.
- **Erros:** security headers em todas as respostas e erro 500 genérico, sem stack trace.
- **Banco:** constraints impedem créditos negativos, textos vazios e atributos repetidos.

Limitações conhecidas: há um único usuário; sair apaga o cookie, mas não invalida um token já copiado; o schema é criado pela aplicação, sem ferramenta de migração.

## Deploy (Render + Neon)

- **App:** Render, plano gratuito, Web Service Docker definido no `render.yaml`.
- **Banco:** PostgreSQL persistente no [Neon](https://neon.tech), plano gratuito, região AWS US East (N. Virginia).
- **Por que não usar o banco do Render:** o PostgreSQL gratuito do Render expira e apaga os dados.

Passos:

1. Crie o projeto no Neon e copie a connection string **direta** (sem pooling).
2. No Render, vá em **New → Blueprint**, escolha este repositório e preencha `DATABASE_URL`, `AUTH_EMAIL` e `AUTH_PASSWORD`. A `AUTH_SECRET_KEY` é gerada automaticamente.

Para conferir o `TRUSTED_PROXY_HOPS`, erre a senha uma vez e veja o log do Render. A linha `Falha de login | ip=...` deve mostrar o seu IP público.

Se o seu banco foi criado por uma versão anterior, veja [como atualizar](docs/atualizar-banco.md), com backup e como voltar atrás.

## Contato

[LinkedIn](https://www.linkedin.com/in/nataborgess/)
