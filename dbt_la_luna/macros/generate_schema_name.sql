{#- Sin esta macro, dbt antepone el esquema del perfil y Gold queda en main_gold en lugar de gold. -#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name if custom_schema_name else target.schema }}
{%- endmacro %}
