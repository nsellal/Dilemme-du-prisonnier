-- Staging : clé unique, nettoyage léger, date lisible. Aucune logique métier.
with source as (
    select * from {{ source('silver', 'moves') }}
)

select
    -- Clé unique lisible : partie_tour_position (ex. 3f2a9c1b7d4e_007_a)
    game_id || '_' || lpad(cast(round as varchar), 3, '0') || '_' || position as move_id,
    game_id,
    phase,
    round,
    position,
    trim(player) as player,
    player_type,
    trim(opponent) as opponent,
    opponent_type,
    move,
    opponent_move,
    payoff,
    score,
    played_at as played_at_unix,
    -- Version lisible, en heure de Paris
    strftime(timezone('Europe/Paris', to_timestamp(played_at)), '%Y-%m-%d %H:%M:%S') as played_at_repr,
    model,
    prompt_id,
    prompt_text,
    history_shown,
    raw_output,
    move_parsed,
    trim(justification) as justification,
    response_time
from source
