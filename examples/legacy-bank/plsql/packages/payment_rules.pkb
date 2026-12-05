CREATE OR REPLACE PACKAGE BODY payment_rules AS

  PROCEDURE apply_payment (p_loan_id IN NUMBER, p_amount IN NUMBER, p_paid_on IN DATE) IS
    v_due_date     DATE;
    v_min_due      NUMBER;
    v_days_late    NUMBER;
    v_late_fee     NUMBER := 0;
    v_status       VARCHAR2(10);
  BEGIN
    SELECT due_date, minimum_due INTO v_due_date, v_min_due
      FROM loan_schedule WHERE loan_id = p_loan_id;

    IF p_amount < v_min_due THEN
      raise_application_error(-20031, 'Payment is less than the minimum amount due');
    END IF;

    v_days_late := TRUNC(p_paid_on) - TRUNC(v_due_date);

    -- grace period
    IF v_days_late > 15 THEN
      v_late_fee := GREATEST(25, p_amount * 0.05);
    END IF;

    IF v_days_late > 90 THEN
      v_status := 'DEFAULT';
    ELSIF v_days_late > 30 THEN
      v_status := 'DELINQ';
    END IF;

    UPDATE loans
       SET status = DECODE(v_status, 'DEFAULT', 'D', 'DELINQ', 'L', 'CURRENT', 'C', 'C')
     WHERE loan_id = p_loan_id;
  END apply_payment;

  PROCEDURE transfer (p_from IN NUMBER, p_to IN NUMBER, p_amount IN NUMBER) IS
    v_today_total NUMBER;
  BEGIN
    SELECT NVL(SUM(amount), 0) INTO v_today_total
      FROM transfers WHERE from_acct = p_from AND TRUNC(created_at) = TRUNC(SYSDATE);
    IF v_today_total + p_amount > 10000 THEN
      raise_application_error(-20040, 'Daily transfer limit of 10,000 exceeded');
    END IF;
    IF p_amount > 3000 AND is_new_payee(p_from, p_to) THEN
      hold_for_review(p_from, p_to, p_amount);
    END IF;
  END transfer;

END payment_rules;
/
