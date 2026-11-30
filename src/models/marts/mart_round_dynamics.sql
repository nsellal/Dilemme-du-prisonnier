-- Question : comment la coopération évolue-t-elle au fil des tours ?
with moves as (
    select * from {{ ref('int_moves') }}
    where not is_mirror_move
)

select
    {{ make_key(['phase', 'player', 'model', 'round']) }} as dynamics_key,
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
