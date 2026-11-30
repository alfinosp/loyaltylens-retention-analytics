-- Billing must produce at most one invoice per merchant per month, otherwise MRR double counts.
select merchant_id, invoice_month, count(*) as invoices
from {{ ref('stg_invoices') }}
group by merchant_id, invoice_month
having count(*) > 1
