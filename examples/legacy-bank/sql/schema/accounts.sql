-- Core deposit and lending tables (Oracle). Generated from the 2009 data model.
CREATE TABLE accounts (
  acct_number      VARCHAR2(12) PRIMARY KEY,
  acct_type        CHAR(3)      NOT NULL CHECK (acct_type IN ('SAV', 'MMA', 'CD1', 'CD5', 'CHK')),
  status           CHAR(1)      DEFAULT 'A' CHECK (status IN ('A', 'D', 'C', 'F')),
  balance          NUMBER(13,2) DEFAULT 0,
  overdraft_limit  NUMBER(9,2)  DEFAULT 0 CHECK (overdraft_limit BETWEEN 0 AND 2500),
  opened_on        DATE         NOT NULL
);

CREATE TABLE loans (
  loan_id          NUMBER(12)   PRIMARY KEY,
  acct_number      VARCHAR2(12) REFERENCES accounts,
  principal        NUMBER(13,2) CHECK (principal >= 1000),
  term_months      NUMBER(3)    CHECK (term_months BETWEEN 12 AND 360),
  interest_rate    NUMBER(6,5)  CHECK (interest_rate < 0.25),
  status           CHAR(1)      DEFAULT 'C' CHECK (status IN ('C', 'L', 'D', 'P'))
);

CREATE TABLE customers (
  customer_id      NUMBER(12)   PRIMARY KEY,
  tier             CHAR(1)      DEFAULT 'S' CHECK (tier IN ('P', 'S', 'T')),
  birth_date       DATE         NOT NULL,
  country          CHAR(2)      NOT NULL
);
