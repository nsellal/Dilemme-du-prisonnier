-- Question : quelle stratégie codée gagne le tournoi (phase A) ?
with moves as (
    select * from {{ ref('int_moves') }}
    where phase = 'A'
      -- une partie contre soi-même ne compte qu'une fois
      and not (player = opponent and position = 'b')
)

select
    player as strategy,
    count(distinct game_id) as n_games,
    avg(payoff) as avg_payoff_per_round,
    sum(payoff) / count(distinct game_id) as avg_score_per_game,
    avg(cooperated::int) as cooperation_rate,
    rank() over (order by avg(payoff) desc) as ranking
from moves
group by player
