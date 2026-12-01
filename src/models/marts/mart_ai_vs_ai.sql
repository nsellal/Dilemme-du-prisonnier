-- Question : comment les profils IA se comportent-ils entre eux ? (phase C)
with moves as (
    select * from {{ ref('int_moves') }}
    where phase = 'C'
      and not is_mirror_move
)

select
    {{ make_key(['prompt_id', 'opponent', 'model']) }} as matchup_key,
    prompt_id,
    profile,
    prompt_version,
    model,
    opponent,
    opponent_prompt_version,
    avg(payoff) as avg_payoff_per_round,
    avg(opponent_payoff) as avg_opponent_payoff_per_round,
    avg(cooperated::int) as cooperation_rate,
    avg((outcome = 'CC')::int) as mutual_cooperation_rate,
    avg((outcome = 'DD')::int) as dd_rate  -- équilibre de Nash
from moves
group by prompt_id, profile, prompt_version, model, opponent, opponent_prompt_version
