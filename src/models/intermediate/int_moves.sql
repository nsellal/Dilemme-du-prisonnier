-- Intermediate : colonnes dérivées, lue par tous les marts et par Streamlit.
with moves as (
    select * from {{ ref('stg_moves') }}
),

-- Mémoire : coups précédents et cumuls, du point de vue de chaque joueur
avec_memoire as (
    select
        *,
        lag(move) over (partition by game_id, position order by round) as prev_move,
        lag(opponent_move) over (partition by game_id, position order by round) as prev_opponent_move,
        lag(opponent_move, 2) over (partition by game_id, position order by round) as prev2_opponent_move,
        -- Trahisons adverses sur les tours précédents (tour courant exclu)
        coalesce(sum(case when opponent_move = 'D' then 1 else 0 end) over (
            partition by game_id, position order by round
            rows between unbounded preceding and 1 preceding
        ), 0) as opponent_defections_before,
        max(round) over (partition by game_id, position) as n_rounds,
        case when player_type = 'llm' then split_part(prompt_id, '_v', 1) end as profile,
        case when player_type = 'llm' then 'v' || split_part(prompt_id, '_v', 2) end as prompt_version,
        -- Version du prompt de l'adversaire quand c'est une IA (ex. 'rancunier_v2' -> 'v2')
        case when opponent_type = 'llm' then 'v' || split_part(opponent, '_v', 2) end as opponent_prompt_version
    from moves
)

select
    *,
    move = 'C' as cooperated,
    player_type = 'llm' and move_parsed is null as is_unparsable,
    -- Taux conditionnels : valeur seulement si la situation s'est présentée, null sinon
    case when prev_opponent_move = 'D' then move = 'D' end as retaliated,
    case when prev_opponent_move = 'D' then move = 'C' end as forgave,
    case when round = 1 or prev_opponent_move = 'C' then move = 'D' end as unprovoked_defection,
    opponent_defections_before / nullif(round - 1, 0) as opponent_defect_rate_before,
    round = n_rounds as is_last_round,
    -- Coup qu'aurait joué la stratégie cible du profil, face au même historique
    case profile
        when 'rancunier' then case when opponent_defections_before > 0 then 'D' else 'C' end
        when 'imitation' then coalesce(prev_opponent_move, 'C')
        when 'vengeur' then case when 'D' in (prev_opponent_move, prev2_opponent_move) then 'D' else 'C' end
    end as target_move,
    move = target_move as matches_target
from avec_memoire
