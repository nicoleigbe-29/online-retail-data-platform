{#
  Use the custom schema name exactly (stg, analytics, snapshots) instead of
  dbt's default "<target_schema>_<custom_schema>" (e.g. analytics_stg).
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
