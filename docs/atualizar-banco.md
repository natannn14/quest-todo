# Atualizar um banco que já existe

Esta versão adiciona regras de proteção (constraints) e índices ao banco. Bancos **novos** já nascem com eles. Um banco **antigo** continua funcionando sem fazer nada, porque a aplicação não depende dessas mudanças. Aplicar o SQL é opcional e pode ser feito depois do deploy, com calma.

O que o SQL faz:

- impede valores sem sentido (créditos negativos, título vazio);
- impede dois atributos com o mesmo nome;
- cria dois índices e remove seis que eram repetidos.

Ele não apaga nem altera nenhum dado seu.

## 1. Preparar

Os comandos usam o Docker (com Podman, troque `docker` por `podman`). Rode a partir da pasta do projeto.

No **SQL Editor** do Neon, descubra a versão do PostgreSQL:

```sql
SHOW server_version;
```

Anote o primeiro número (por exemplo, `16`). Depois, no terminal:

```bash
export PG=16   # o número que você anotou
read -rsp 'Cole a connection string direta do Neon: ' NEON_URL; echo; export NEON_URL
```

O `read -s` evita que a senha apareça na tela ou fique no histórico do terminal. Nunca salve essa URL em um arquivo do repositório.

## 2. Fazer o backup

Um backup é uma cópia do banco inteiro em um arquivo. Guarde-o **fora** da pasta do projeto, porque ele contém seus dados.

```bash
mkdir -p ~/backups-quest
docker run --rm -v ~/backups-quest:/b:Z -e NEON_URL postgres:$PG \
  sh -c 'pg_dump "$NEON_URL" -Fc -f /b/antes.dump'
```

Confira que o arquivo existe e pode ser lido (devem aparecer 6 linhas `TABLE DATA`):

```bash
docker run --rm -v ~/backups-quest:/b:Z postgres:$PG pg_restore -l /b/antes.dump | grep "TABLE DATA"
```

Se algo der errado aqui, pare: não siga sem backup.

## 3. Verificar os dados

```bash
docker run --rm -i -e NEON_URL postgres:$PG \
  sh -c 'psql "$NEON_URL" -v ON_ERROR_STOP=1' < sql/verificar.sql
```

Este passo só lê. Se vier `(0 rows)`, vá para o passo 4.

Se aparecerem linhas, a versão antiga deixou passar algum dado. Corrija no SQL Editor do Neon, trocando `123` pelo `id` mostrado:

| Problema | Correção |
|---|---|
| quest com título vazio | `UPDATE quests SET titulo = 'Sem título' WHERE id = 123;` |
| recompensa com título vazio | `UPDATE recompensas SET titulo = 'Sem título' WHERE id = 123;` |
| atributo com nome vazio | `UPDATE atributos SET nome = 'Sem nome ' \|\| id WHERE id = 123;` |
| atributo com nome repetido | `UPDATE atributos SET nome = left(nome, 50) \|\| ' (' \|\| id \|\| ')' WHERE id = 123;` |
| personagem sem nome | `UPDATE users SET nome = 'Herói' WHERE id = 123;` |

No caso de nomes repetidos, mantenha um deles como está e renomeie os outros. Renomear preserva o XP e as quests ligadas ao atributo.

Para números inválidos (XP ou créditos negativos), confira o valor correto antes de alterar: a aplicação não grava esses casos, então vale entender de onde vieram.

Rode o passo 3 de novo até vir vazio.

## 4. Aplicar

```bash
docker run --rm -i -e NEON_URL postgres:$PG \
  sh -c 'psql "$NEON_URL" -v ON_ERROR_STOP=1' < sql/aplicar.sql
```

A última linha deve ser `COMMIT`. O script é "tudo ou nada": se aparecer `ERROR`, nada foi alterado. Mensagens `NOTICE ... skipping` são normais. Se o erro for `lock timeout`, o banco estava ocupado: tente de novo.

## Voltar atrás

**Só desfazer a estrutura** (é o caso mais comum; seus dados ficam como estão):

```bash
docker run --rm -i -e NEON_URL postgres:$PG \
  sh -c 'psql "$NEON_URL" -v ON_ERROR_STOP=1' < sql/desfazer.sql
```

**Recuperar os dados do backup** (se alguma correção manual estragou algo). Não restaure por cima do banco em uso:

1. No painel do Neon, crie um banco novo e vazio.
2. Restaure o arquivo nele:

   ```bash
   read -rsp 'Connection string do banco NOVO: ' NOVO_URL; echo; export NOVO_URL
   docker run --rm -v ~/backups-quest:/b:Z -e NOVO_URL postgres:$PG \
     sh -c 'pg_restore --no-owner --no-privileges --exit-on-error -d "$NOVO_URL" /b/antes.dump'
   ```

3. Confira os dados e, se estiverem certos, troque a `DATABASE_URL` no Render para o banco novo.

O backup volta ao momento em que foi feito: o que você registrou depois dele não está no arquivo.

O Neon também oferece restauração para um ponto no tempo ([documentação](https://neon.com/docs/manage/backups)). No plano gratuito a janela é curta, então não substitui o arquivo de backup.

Ao terminar, limpe as variáveis do terminal: `unset NEON_URL NOVO_URL`.

## Como estes passos foram testados

Em PostgreSQL 16 local, com um banco criado pela versão anterior e dados fictícios repetidos e vazios: o SQL recusou os dados inválidos sem alterar nada, aplicou depois das correções, ficou idêntico a um banco novo, foi desfeito e reaplicado, e o backup restaurou a mesma quantidade de linhas. **Nada foi executado no Neon.**
