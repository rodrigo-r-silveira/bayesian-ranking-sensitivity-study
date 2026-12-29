-- =============================================================================
-- 01_extracao_anonimizada.sql
-- Extração com anonimização na origem (Privacy-by-Design / LGPD)
-- Banco: PostgreSQL 17
-- =============================================================================
-- Nenhuma informação pessoal identificável (nomes, apelidos, datas de nascimento,
-- UUIDs reais ou nomes de grupos) é exportada. Jogadores recebem códigos
-- pseudonimizados (P01..Pnn) ordenados por hash determinístico.

-- -----------------------------------------------------------------------------
-- QUERY 1: Base consolidada Jogador (anonimizado) x Edição
-- -----------------------------------------------------------------------------
WITH partidas_por_camp AS (
  SELECT
    p.campeonato_id,
    COUNT(*)::INTEGER AS total_partidas_finalizadas
  FROM public.partidas p
  WHERE p.status = 'FINALIZADA'
  GROUP BY p.campeonato_id
),
stats_partidas AS (
  SELECT
    p.campeonato_id,
    tj.jogador_id,
    COUNT(DISTINCT p.id)::INTEGER AS jogos,
    COUNT(DISTINCT p.id) FILTER (
      WHERE p.time_vencedor_numero = tp.numero_time
    )::INTEGER AS vitorias
  FROM public.partidas p
  JOIN public.times_partida tp ON tp.partida_id = p.id
  JOIN public.time_jogadores tj ON tj.time_partida_id = tp.id
  WHERE p.status = 'FINALIZADA'
  GROUP BY p.campeonato_id, tj.jogador_id
),
jogadores_anon AS (
  SELECT
    j.id,
    j.status AS jogador_status,
    'P' || LPAD(
      DENSE_RANK() OVER (ORDER BY md5(j.id::TEXT || 'portfolio_salt_v1'))::TEXT,
      2,
      '0'
    ) AS jogador_id
  FROM public.jogadores j
),
edicoes_anon AS (
  SELECT
    c.*,
    'ED' || LPAD(
      DENSE_RANK() OVER (ORDER BY c.ano ASC, c.id ASC)::TEXT,
      2,
      '0'
    ) AS edicao_cod
  FROM public.campeonatos c
),
universo AS (
  SELECT campeonato_id, jogador_id FROM public.campeonato_jogadores
  UNION
  SELECT campeonato_id, jogador_id FROM stats_partidas
  UNION
  SELECT campeonato_id, jogador_id FROM public.estatisticas_historicas
)
SELECT
  e.edicao_cod,
  e.ano,
  e.status AS status_edicao,
  e.modo_elegibilidade,
  e.min_participacao_ranking AS min_participacao_pct,
  e.minimo_jogos AS minimo_jogos_hist,
  COALESCE(pc.total_partidas_finalizadas, 0) AS n_partidas_detalhadas,
  ja.jogador_id,
  ja.jogador_status,
  CASE
    WHEN COALESCE(pc.total_partidas_finalizadas, 0) > 0 THEN COALESCE(sp.jogos, 0)
    ELSE COALESCE(eh.jogos, 0)
  END AS jogos,
  CASE
    WHEN COALESCE(pc.total_partidas_finalizadas, 0) > 0 THEN COALESCE(sp.vitorias, 0)
    ELSE COALESCE(eh.vitorias, 0)
  END AS vitorias,
  eh.elegivel_ranking AS elegivel_hist
FROM edicoes_anon e
LEFT JOIN partidas_por_camp pc ON pc.campeonato_id = e.id
JOIN universo u ON u.campeonato_id = e.id
JOIN jogadores_anon ja ON ja.id = u.jogador_id
LEFT JOIN stats_partidas sp ON sp.campeonato_id = e.id AND sp.jogador_id = ja.id
LEFT JOIN public.estatisticas_historicas eh ON eh.campeonato_id = e.id AND eh.jogador_id = ja.id
ORDER BY e.ano ASC, jogos DESC, ja.jogador_id ASC;


-- -----------------------------------------------------------------------------
-- QUERY 2: Concentração Granular por Mesa (6 cadeiras — Top 6 e Top 8)
-- -----------------------------------------------------------------------------
WITH player_counts AS (
  SELECT
    p.campeonato_id,
    c.ano,
    tj.jogador_id,
    COUNT(DISTINCT p.id) AS jogos,
    ROW_NUMBER() OVER (
      PARTITION BY p.campeonato_id
      ORDER BY COUNT(DISTINCT p.id) DESC, tj.jogador_id
    ) AS rn
  FROM public.partidas p
  JOIN public.campeonatos c ON c.id = p.campeonato_id
  JOIN public.times_partida tp ON tp.partida_id = p.id
  JOIN public.time_jogadores tj ON tj.time_partida_id = tp.id
  WHERE p.status = 'FINALIZADA' AND c.ano IN (2024, 2025, 2026)
  GROUP BY p.campeonato_id, c.ano, tj.jogador_id
),
match_comp AS (
  SELECT
    c.ano,
    p.id AS partida_id,
    COUNT(*) FILTER (WHERE pc.rn <= 6) AS n_top6,
    COUNT(*) FILTER (WHERE pc.rn <= 8) AS n_top8
  FROM public.partidas p
  JOIN public.campeonatos c ON c.id = p.campeonato_id
  JOIN public.times_partida tp ON tp.partida_id = p.id
  JOIN public.time_jogadores tj ON tj.time_partida_id = tp.id
  JOIN player_counts pc
    ON pc.campeonato_id = p.campeonato_id AND pc.jogador_id = tj.jogador_id
  WHERE p.status = 'FINALIZADA' AND c.ano IN (2024, 2025, 2026)
  GROUP BY c.ano, p.id
)
SELECT
  ano,
  COUNT(*) AS total_partidas,
  COUNT(*) FILTER (WHERE n_top6 >= 3) AS mesas_com_3plus_top6,
  COUNT(*) FILTER (WHERE n_top6 >= 4) AS mesas_com_4plus_top6,
  ROUND(AVG(n_top6), 2) AS media_cadeiras_top6,
  ROUND(AVG(n_top8), 2) AS media_cadeiras_top8
FROM match_comp
GROUP BY ano
ORDER BY ano;

