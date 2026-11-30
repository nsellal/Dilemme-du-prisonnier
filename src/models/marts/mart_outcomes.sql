-- Question : quelle est la répartition des issues C/C, C/D, D/C, D/D ?
-- D/D est l'équilibre de Nash du jeu en un coup : trahir est la meilleure réponse à tout.
-- opponent_prompt_version sépare, pour une stratégie codée en phase B,
-- les parties contre les prompts v1 et contre les prompts v2.
with moves as (
    select * from {{ ref('int_moves') }}
    where not is_mirror_move
)

select
    {{ make_key(['phase', 'player', 'model', 'opponent_prompt_version']) }} as outcome_key,
    phase,
    player,
    player_type,
    profile,
    model,
    opponent_prompt_version,
    count(*) as n_moves,
    avg((outcome = 'CC')::int) as cc_rate,  -- coopération mutuelle
    avg((outcome = 'CD')::int) as cd_rate,  -- exploité
    avg((outcome = 'DC')::int) as dc_rate,  -- exploite
    avg((outcome = 'DD')::int) as dd_rate   -- équilibre de Nash
from moves
group by phase, player, player_type, profile, model, opponent_prompt_version
