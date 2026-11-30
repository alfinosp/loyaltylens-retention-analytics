-- Complete merchant x month grid from first invoice to the last closed month.
-- Months after churn carry mrr = 0, which is what makes churn and GRR/NRR computable.
with invoices as (
    select * from {{ ref('stg_invoices') }}
    where invoice_month < {{ month_start(as_of_date()) }}
),

month_spine as (
    select distinct invoice_month as month from invoices
),

merchant_first_month as (
    select merchant_id, min(invoice_month) as first_month
    from invoices
    group by merchant_id
)

select
    f.merchant_id,
    s.month,
    coalesce(i.mrr_amount, 0) as mrr
from merchant_first_month f
join month_spine s
    on s.month >= f.first_month
left join invoices i
    on i.merchant_id = f.merchant_id
   and i.invoice_month = s.month
