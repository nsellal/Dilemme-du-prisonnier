-- Clé lisible d'un mart : les colonnes du grain jointes par '|'.
-- Une valeur nulle devient une chaîne vide (sinon toute la clé serait nulle).
-- Exemple : {{ make_key(['phase', 'player', 'model']) }} -> 'B|rancunier_v1|google/gemma-4-e2b'
{% macro make_key(columns) %}
    concat_ws('|'
    {%- for col in columns %}, coalesce(cast({{ col }} as varchar), ''){% endfor %})
{% endmacro %}
