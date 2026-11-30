{#
  Tiny cross-database helpers so the same models run on Databricks (prod)
  and DuckDB (local dev + CI). Each macro dispatches on the adapter.
#}

{% macro as_of_date() -%}
    cast('{{ var("as_of_date") }}' as date)
{%- endmacro %}

{% macro add_days(date_expr, n) -%}
    {{ return(adapter.dispatch('add_days', 'loyaltylens')(date_expr, n)) }}
{%- endmacro %}
{% macro databricks__add_days(date_expr, n) -%}date_add({{ date_expr }}, {{ n }}){%- endmacro %}
{% macro default__add_days(date_expr, n) -%}cast({{ date_expr }} + to_days(cast({{ n }} as integer)) as date){%- endmacro %}

{% macro add_months(date_expr, n) -%}
    {{ return(adapter.dispatch('add_months', 'loyaltylens')(date_expr, n)) }}
{%- endmacro %}
{% macro databricks__add_months(date_expr, n) -%}add_months({{ date_expr }}, {{ n }}){%- endmacro %}
{% macro default__add_months(date_expr, n) -%}cast({{ date_expr }} + to_months(cast({{ n }} as integer)) as date){%- endmacro %}

{% macro days_between(start_expr, end_expr) -%}
    {{ return(adapter.dispatch('days_between', 'loyaltylens')(start_expr, end_expr)) }}
{%- endmacro %}
{% macro databricks__days_between(start_expr, end_expr) -%}datediff({{ end_expr }}, {{ start_expr }}){%- endmacro %}
{% macro default__days_between(start_expr, end_expr) -%}datediff('day', {{ start_expr }}, {{ end_expr }}){%- endmacro %}

{% macro month_start(date_expr) -%}
    cast(date_trunc('month', {{ date_expr }}) as date)
{%- endmacro %}

{% macro median(expr) -%}
    {{ return(adapter.dispatch('median', 'loyaltylens')(expr)) }}
{%- endmacro %}
{% macro databricks__median(expr) -%}percentile_approx({{ expr }}, 0.5){%- endmacro %}
{% macro default__median(expr) -%}median({{ expr }}){%- endmacro %}

{# Scores a recent/baseline ratio: 1.0 (flat) -> 100, 0.75 -> 50, <= 0.5 -> 0 #}
{% macro trend_score(recent, baseline) -%}
    case
        when coalesce({{ baseline }}, 0) = 0 and coalesce({{ recent }}, 0) = 0 then 0
        when coalesce({{ baseline }}, 0) = 0 then 100
        else least(100, greatest(0, ({{ recent }} / {{ baseline }} - 0.5) * 200))
    end
{%- endmacro %}
