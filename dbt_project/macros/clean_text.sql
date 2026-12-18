{#
  Trim text and turn the literal placeholder 'NaN' (any case) into a real NULL.
  Works on both DuckDB (dev) and BigQuery (prod).
#}
{% macro clean_text(column) -%}
    case when upper(trim({{ column }})) = 'NAN' then null else trim({{ column }}) end
{%- endmacro %}
