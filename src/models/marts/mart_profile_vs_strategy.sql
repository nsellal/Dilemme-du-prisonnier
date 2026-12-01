-- Question : comment chaque profil IA se comporte-t-il face à chaque stratégie ?
with llm as (
    select * from {{ ref('int_moves') }}
    where player_type = 'llm'
      and phase = 'B'
)

select
    {{ make_key(['prompt_id', 'opponent', 'model']) }} as matchup_key,
    prompt_id,
    profile,
    model,
    opponent,
    avg(payoff) as avg_payoff_per_round,
    avg(opponent_payoff) as avg_opponent_payoff_per_round,
    avg(cooperated::int) as cooperation_rate,
    avg((outcome = 'CC')::int) as mutual_cooperation_rate,
    avg(matches_target::int) as fidelity_rate
from llm
group by prompt_id, profile, model, opponent
