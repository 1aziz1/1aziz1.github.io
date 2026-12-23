-- Some orders have two or three reviews. Keep the latest answer only,
-- so that joining reviews to orders can never duplicate an order.
select order_id, review_score, review_answer_timestamp as answered_at
from {{ source('raw', 'order_reviews') }}
qualify row_number() over (
    partition by order_id
    order by review_answer_timestamp desc, review_id
) = 1
