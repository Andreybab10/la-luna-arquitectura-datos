{#- El documento se normaliza antes del hash: sin normalizar, 1.023.456 y 1023456 darían códigos distintos. -#}
{% macro seudonimizar(columna) -%}
    sha256(regexp_replace(trim({{ columna }}), '[^0-9A-Za-z]', '', 'g') || '{{ env_var("SAL_SEUDONIMO") }}')
{%- endmacro %}
