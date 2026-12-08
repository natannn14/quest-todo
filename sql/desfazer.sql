-- Volta a estrutura ao que era antes de sql/aplicar.sql. NÃO apaga nem altera dados.

BEGIN;

SET LOCAL lock_timeout = '5s';

ALTER TABLE users
  DROP CONSTRAINT IF EXISTS ck_users_progresso,
  DROP CONSTRAINT IF EXISTS ck_users_nome;
ALTER TABLE atributos
  DROP CONSTRAINT IF EXISTS ck_atributos_progresso,
  DROP CONSTRAINT IF EXISTS ck_atributos_nome;
ALTER TABLE quests
  DROP CONSTRAINT IF EXISTS ck_quests_recompensas,
  DROP CONSTRAINT IF EXISTS ck_quests_titulo;
ALTER TABLE recompensas
  DROP CONSTRAINT IF EXISTS ck_recompensas_valores,
  DROP CONSTRAINT IF EXISTS ck_recompensas_titulo;
ALTER TABLE historico_xp
  DROP CONSTRAINT IF EXISTS ck_historico_xp_ganhos;

DROP INDEX IF EXISTS uq_atributos_user_nome, ix_historico_xp_quest_id, ix_historico_xp_atributo_id;

CREATE INDEX IF NOT EXISTS ix_users_id ON users (id);
CREATE INDEX IF NOT EXISTS ix_atributos_id ON atributos (id);
CREATE INDEX IF NOT EXISTS ix_quests_id ON quests (id);
CREATE INDEX IF NOT EXISTS ix_recompensas_id ON recompensas (id);
CREATE INDEX IF NOT EXISTS ix_historico_xp_id ON historico_xp (id);
CREATE INDEX IF NOT EXISTS ix_patentes_id ON patentes (id);

COMMIT;
