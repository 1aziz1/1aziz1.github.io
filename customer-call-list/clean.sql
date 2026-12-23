-- One row per product line that was really sold to a known customer.
create or replace table raw as
select distinct                                          -- 5,271 lines are repeated
    InvoiceNo                                    as invoice,
    StockCode                                    as product,
    Quantity                                     as quantity,
    strptime(InvoiceDate, '%m/%d/%Y %H:%M')::date as day,
    UnitPrice                                    as price,
    CustomerID::int                              as customer
from read_csv(getvariable('raw_file'), header = true, encoding = 'latin-1',
              types = {'InvoiceNo': 'VARCHAR', 'StockCode': 'VARCHAR'});

create or replace table sales as
select s.customer, s.day, s.quantity * s.price as amount
from raw s
where s.customer is not null                             -- cannot call an unknown customer
  and s.invoice not like 'C%'                            -- C = cancellation
  and s.quantity > 0 and s.price > 0
  and regexp_matches(s.product, '^[0-9]{5}')             -- leaves out postage, fees, samples
  and not exists (                                       -- leaves out sales cancelled in full later
      select 1 from raw c
      where c.invoice like 'C%' and c.customer = s.customer and c.product = s.product
        and c.price = s.price and c.quantity = -s.quantity and c.day >= s.day);
