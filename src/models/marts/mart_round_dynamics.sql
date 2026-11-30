-- Question : comment la coopération évolue-t-elle au fil des tours ?
with moves as (
    select * from {{ ref('int_moves') }}
    -- une partie contre soi-même ne compte qu'une fois
    where not (player = opponent and position = 'b')
)

select
    phase || '|' || player || '|' || coalesce(model, '') || '|' || round as dynamics_key,
    phase,
    player,
    player_type,
    profile,
    model,
    round,
    count(*) as n_moves,
    avg(cooperated::int) as cooperation_rate,
    avg(payoff) as avg_payoff
from moves
group by phase, player, player_type, profile, model, round
