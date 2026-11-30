-- Question : comment chaque profil IA se comporte-t-il face à chaque stratégie ?
with llm as (
    select * from {{ ref('int_moves') }} where player_type = 'llm'
),

adversaire as (
    select game_id, round, position, payoff from {{ ref('int_moves') }}
)

select
    llm.prompt_id || '|' || llm.opponent || '|' || llm.model as matchup_key,
    llm.prompt_id,
    llm.profile,
    llm.model,
    llm.opponent,
    avg(llm.payoff) as avg_payoff_per_round,
    avg(adv.payoff) as avg_opponent_payoff_per_round,
    avg(llm.cooperated::int) as cooperation_rate,
    avg((llm.move = 'C' and llm.opponent_move = 'C')::int) as mutual_cooperation_rate,
    avg(llm.matches_target::int) as fidelity_rate
from llm
join adversaire as adv
    on adv.game_id = llm.game_id
    and adv.round = llm.round
    and adv.position <> llm.position
group by llm.prompt_id, llm.profile, llm.model, llm.opponent
