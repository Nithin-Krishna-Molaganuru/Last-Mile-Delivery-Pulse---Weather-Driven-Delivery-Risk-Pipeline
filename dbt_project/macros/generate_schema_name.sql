{#
  Use the folder's custom schema name as-is (staging, intermediate, marts).
  dbt's default would glue it onto the target schema (for example main_staging).
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
