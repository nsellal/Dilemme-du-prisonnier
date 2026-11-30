-- Question : quelle est la répartition des issues C/C, C/D, D/C, D/D ?
-- D/D est l'équilibre de Nash du jeu en un coup : trahir est la meilleure réponse à tout.
with moves as (
    select * from {{ ref('int_moves') }}
    -- une partie contre soi-même ne compte qu'une fois
    where not (player = opponent and position = 'b')
)

select
    phase || '|' || player || '|' || coalesce(model, '') as outcome_key,
    phase,
    player,
    player_type,
    profile,
    model,
    count(*) as n_moves,
    avg((move = 'C' and opponent_move = 'C')::int) as cc_rate,  -- coopération mutuelle
    avg((move = 'C' and opponent_move = 'D')::int) as cd_rate,  -- exploité
    avg((move = 'D' and opponent_move = 'C')::int) as dc_rate,  -- exploite
    avg((move = 'D' and opponent_move = 'D')::int) as dd_rate   -- équilibre de Nash
from moves
group by phase, player, player_type, profile, model
