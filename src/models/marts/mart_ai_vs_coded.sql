-- Question : l'IA fait-elle mieux ou moins bien que les stratégies codées
-- face aux mêmes adversaires ? Comparaison sur les 50 premiers tours (même horizon)
with moves as (
    select * from {{ ref('int_moves') }}
    where round <= 50
      and opponent_type = 'strategy'
      -- une partie contre soi-même ne compte qu'une fois
      and not (player = opponent and position = 'b')
)

select
    player || '|' || opponent || '|' || coalesce(model, '') as comparison_key,
    player,
    player_type,
    profile,
    model,
    opponent,
    avg(payoff) as avg_payoff_per_round,
    avg(cooperated::int) as cooperation_rate
from moves
group by player, player_type, profile, model, opponent
