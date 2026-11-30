select
    merchant_id,
    cast(activity_date as date)                        as activity_date,
    cast(gift_cards_sold as int)                       as gift_cards_sold,
    cast(gift_card_sales_amount as decimal(14, 2))     as gift_card_sales_amount,
    cast(gift_card_redemptions as int)                 as gift_card_redemptions,
    cast(gift_card_redeemed_amount as decimal(14, 2))  as gift_card_redeemed_amount,
    cast(loyalty_enrollments as int)                   as loyalty_enrollments,
    cast(loyalty_visits as int)                        as loyalty_visits
from {{ source('bronze', 'daily_activity') }}
