-- Question : l'IA fait-elle mieux ou moins bien que les stratégies codées
-- face aux mêmes adversaires ? Comparaison sur les 50 premiers tours (même horizon)
with moves as (
    select * from {{ ref('int_moves') }}
    where round <= 50
      and opponent_type = 'strategy'
      and not is_mirror_move
)

select
    {{ make_key(['player', 'opponent', 'model']) }} as comparison_key,
    player,
    player_type,
    profile,
    model,
    opponent,
    avg(payoff) as avg_payoff_per_round,
    avg(cooperated::int) as cooperation_rate
from moves
group by player, player_type, profile, model, opponent
