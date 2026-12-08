-- Só LEITURA: lista os dados que impediriam sql/aplicar.sql.
-- Resultado vazio = pode aplicar. Ver docs/atualizar-banco.md.

SELECT 'users' AS tabela, id, 'nome vazio' AS problema FROM users
 WHERE btrim(nome, E' \t\n\r') = ''
UNION ALL
SELECT 'users', id, 'XP, nível ou créditos inválidos' FROM users
 WHERE xp_total < 0 OR nivel < 1 OR creditos_lazer < 0
UNION ALL
SELECT 'atributos', id, 'nome vazio' FROM atributos
 WHERE btrim(nome, E' \t\n\r') = ''
UNION ALL
SELECT 'atributos', id, 'XP ou nível inválidos' FROM atributos
 WHERE xp < 0 OR nivel < 1
UNION ALL
SELECT 'atributos', id, 'nome repetido: ' || nome FROM atributos a
 WHERE EXISTS (
   SELECT 1 FROM atributos b
    WHERE b.user_id = a.user_id AND lower(b.nome) = lower(a.nome) AND b.id <> a.id
 )
UNION ALL
SELECT 'quests', id, 'título vazio' FROM quests
 WHERE btrim(titulo, E' \t\n\r') = ''
UNION ALL
SELECT 'quests', id, 'recompensa inválida' FROM quests
 WHERE recompensa_xp <= 0 OR recompensa_creditos < 0
UNION ALL
SELECT 'recompensas', id, 'título vazio' FROM recompensas
 WHERE btrim(titulo, E' \t\n\r') = ''
UNION ALL
SELECT 'recompensas', id, 'custo ou contador inválido' FROM recompensas
 WHERE custo_creditos <= 0 OR vezes_resgatada < 0
UNION ALL
SELECT 'historico_xp', id, 'ganho negativo' FROM historico_xp
 WHERE xp_ganho < 0 OR creditos_ganhos < 0
ORDER BY tabela, id;
