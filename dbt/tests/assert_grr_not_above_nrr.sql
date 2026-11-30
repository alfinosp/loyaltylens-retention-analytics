-- GRR caps expansion, so it can never exceed NRR or 100%.
select month, grr_ttm, nrr_ttm
from {{ ref('mart_retention_monthly') }}
where grr_ttm > nrr_ttm + 0.0001
   or grr_ttm > 1.0001
