{# Day-of-week helpers that differ between warehouses. The BigQuery versions are untested until Phase 6. #}

{% macro iso_dow(date_column) -%}
    {{ return(adapter.dispatch('iso_dow', 'weather_delivery_risk')(date_column)) }}
{%- endmacro %}

{% macro default__iso_dow(date_column) -%}
    isodow({{ date_column }})
{%- endmacro %}

{% macro bigquery__iso_dow(date_column) -%}
    mod(extract(dayofweek from {{ date_column }}) + 5, 7) + 1
{%- endmacro %}

{% macro day_name(date_column) -%}
    {{ return(adapter.dispatch('day_name', 'weather_delivery_risk')(date_column)) }}
{%- endmacro %}

{% macro default__day_name(date_column) -%}
    strftime({{ date_column }}, '%A')
{%- endmacro %}

{% macro bigquery__day_name(date_column) -%}
    format_date('%A', {{ date_column }})
{%- endmacro %}
