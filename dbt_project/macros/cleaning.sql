{# Small reusable cleaning helpers used by the staging models. #}

{# '  lagos ' -> 'Lagos'; '' -> null; collapses repeated spaces #}
{% macro clean_name(col) -%}
    nullif(initcap(regexp_replace(trim({{ col }}), '\s+', ' ', 'g')), '')
{%- endmacro %}

{# '  Pay On Delivery ' -> 'pay_on_delivery' #}
{% macro clean_code(col) -%}
    nullif(regexp_replace(lower(trim({{ col }})), '[\s\-]+', '_', 'g'), '')
{%- endmacro %}

{# keep the latest version of each primary key (defensive de-duplication).
   DISTINCT ON instead of row_number(): Postgres estimates its row count well,
   which keeps downstream joins on fast hash-join plans. #}
{% macro dedupe(relation, key, order_by='updated_at desc nulls last, _loaded_at desc') -%}
    select distinct on ({{ key }}) *
    from {{ relation }}
    order by {{ key }}, {{ order_by }}
{%- endmacro %}
