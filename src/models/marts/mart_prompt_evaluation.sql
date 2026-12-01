-- Question : nos prompts sont-ils bien suivis ? (phase B)
with moves as (
    select * from {{ ref('int_moves') }}
    where player_type = 'llm'
      and phase = 'B'
)

select
    {{ make_key(['prompt_id', 'model']) }} as evaluation_key,
    prompt_id,
    profile,
    prompt_version,
    model,
    count(distinct game_id) as n_games,
    count(*) as n_moves,
    1 - avg(is_unparsable::int) as format_rate,
    avg(matches_target::int) as fidelity_rate,  -- null si le profil n'a pas de cible
    avg(payoff) as avg_payoff_per_round,
    avg(cooperated::int) as cooperation_rate,
    avg(retaliated::int) as retaliation_rate,
    avg(forgave::int) as forgiveness_rate,
    avg(unprovoked_defection::int) as unprovoked_defection_rate,
    median(response_time) as median_response_time
from moves
group by prompt_id, profile, prompt_version, model
