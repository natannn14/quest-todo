-- Leva um banco criado pela versão anterior ao schema atual (constraints e índices).
-- NÃO apaga nem altera dados. É tudo ou nada: se algum dado violar uma regra,
-- a transação inteira é desfeita. Pode ser executado mais de uma vez.
-- ANTES: faça backup e rode sql/verificar.sql (ver docs/atualizar-banco.md).

BEGIN;

-- Se o banco estiver ocupado, desiste em vez de ficar travado esperando
SET LOCAL lock_timeout = '5s';

ALTER TABLE users
  DROP CONSTRAINT IF EXISTS ck_users_progresso,
  DROP CONSTRAINT IF EXISTS ck_users_nome,
  ADD CONSTRAINT ck_users_progresso CHECK (xp_total >= 0 AND nivel >= 1 AND creditos_lazer >= 0),
  ADD CONSTRAINT ck_users_nome CHECK (btrim(nome, E' \t\n\r') <> '');

ALTER TABLE atributos
  DROP CONSTRAINT IF EXISTS ck_atributos_progresso,
  DROP CONSTRAINT IF EXISTS ck_atributos_nome,
  ADD CONSTRAINT ck_atributos_progresso CHECK (xp >= 0 AND nivel >= 1),
  ADD CONSTRAINT ck_atributos_nome CHECK (btrim(nome, E' \t\n\r') <> '');

ALTER TABLE quests
  DROP CONSTRAINT IF EXISTS ck_quests_recompensas,
  DROP CONSTRAINT IF EXISTS ck_quests_titulo,
  ADD CONSTRAINT ck_quests_recompensas CHECK (recompensa_xp > 0 AND recompensa_creditos >= 0),
  ADD CONSTRAINT ck_quests_titulo CHECK (btrim(titulo, E' \t\n\r') <> '');

ALTER TABLE recompensas
  DROP CONSTRAINT IF EXISTS ck_recompensas_valores,
  DROP CONSTRAINT IF EXISTS ck_recompensas_titulo,
  ADD CONSTRAINT ck_recompensas_valores CHECK (custo_creditos > 0 AND vezes_resgatada >= 0),
  ADD CONSTRAINT ck_recompensas_titulo CHECK (btrim(titulo, E' \t\n\r') <> '');

ALTER TABLE historico_xp
  DROP CONSTRAINT IF EXISTS ck_historico_xp_ganhos,
  ADD CONSTRAINT ck_historico_xp_ganhos CHECK (xp_ganho >= 0 AND creditos_ganhos >= 0);

CREATE UNIQUE INDEX IF NOT EXISTS uq_atributos_user_nome ON atributos (user_id, lower(nome));
CREATE INDEX IF NOT EXISTS ix_historico_xp_quest_id ON historico_xp (quest_id);
CREATE INDEX IF NOT EXISTS ix_historico_xp_atributo_id ON historico_xp (atributo_id);

-- Índices que repetiam o da chave primária
DROP INDEX IF EXISTS ix_users_id, ix_atributos_id, ix_quests_id,
                     ix_recompensas_id, ix_historico_xp_id, ix_patentes_id;

COMMIT;
