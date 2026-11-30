select
    invoice_id,
    merchant_id,
    {{ month_start('invoice_month') }}  as invoice_month,
    cast(mrr_amount as decimal(12, 2))  as mrr_amount,
    currency
from {{ source('bronze', 'invoices') }}
