-- Raw layer: product cost from the ERP database.

CREATE SCHEMA IF NOT EXISTS raw_erp;

-- One row is a product cost from a start date.
CREATE TABLE IF NOT EXISTS raw_erp.product_costs (
    product_id text NOT NULL,
    valid_from date NOT NULL,
    unit_cost  numeric(12, 2) NOT NULL,   -- without VAT
    PRIMARY KEY (product_id, valid_from)
);
