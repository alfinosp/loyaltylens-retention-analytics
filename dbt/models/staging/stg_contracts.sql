select
    contract_id,
    merchant_id,
    cast(contract_term as int)              as contract_term,
    cast(contract_start_date as date)       as contract_start_date,
    cast(contract_end_date as date)         as contract_end_date,
    cast(contracted_mrr as decimal(12, 2))  as contracted_mrr,
    contract_status
from {{ source('bronze', 'contracts') }}
