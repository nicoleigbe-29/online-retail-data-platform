-- One row per payment attempt.
--  * method and status text standardised ("Pay On Delivery" -> pay_on_delivery,
--    "successful"/"SUCCESS" -> success)
--  * the same transaction_ref recorded twice is a double insert: only the
--    first payment_id is kept as the real one (is_duplicate = true for the rest)
with src as (
    {{ dedupe(source('shop_raw', 'payments'), 'payment_id') }}
),

cleaned as (
    select
        payment_id,
        order_id,
        case {{ clean_code('payment_method') }}
            when 'credit_card' then 'card'
            when 'debit_card'  then 'card'
            when 'transfer'    then 'bank_transfer'
            when 'cash_on_delivery' then 'pay_on_delivery'
            when 'cod'         then 'pay_on_delivery'
            else coalesce({{ clean_code('payment_method') }}, 'unknown')
        end                                                     as payment_method,
        case
            when {{ clean_code('payment_status') }} in ('success', 'successful', 'succeeded', 'paid', 'completed', 'complete', 'captured') then 'success'
            when {{ clean_code('payment_status') }} in ('failed', 'failure', 'declined', 'error', 'cancelled', 'canceled')               then 'failed'
            when {{ clean_code('payment_status') }} in ('refunded', 'refund', 'reversed')                                               then 'refunded'
            when {{ clean_code('payment_status') }} in ('pending', 'processing', 'initiated', 'authorized')                              then 'pending'
            else 'unknown'
        end                                                     as payment_status,
        payment_status                                          as payment_status_original,
        case when amount > 0 then amount end                    as amount,
        coalesce(amount, 0) <= 0                                as is_invalid_amount,
        nullif(trim(transaction_ref), '')                       as transaction_ref,
        paid_at,
        created_at,
        updated_at,
        _loaded_at
    from src
)

select
    *,
    transaction_ref is not null
        and payment_id <> min(payment_id) over (partition by transaction_ref) as is_duplicate
from cleaned
