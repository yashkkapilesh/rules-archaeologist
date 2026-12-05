CREATE OR REPLACE PACKAGE BODY loan_approval AS
  -- Consumer loan decisioning. Ported from the 1996 mainframe scorecard.
  c_max_unsecured  CONSTANT NUMBER := 50000;
  c_min_score      CONSTANT NUMBER := 580;
  c_risk_premium   CONSTANT NUMBER := 0.0175;

  FUNCTION assess_application (
    p_credit_score     IN NUMBER,
    p_monthly_income   IN NUMBER,
    p_monthly_debt     IN NUMBER,
    p_loan_amount      IN NUMBER,
    p_collateral_value IN NUMBER,
    p_employment_type  IN VARCHAR2,
    p_employment_start IN DATE
  ) RETURN VARCHAR2 IS
    v_dti          NUMBER;
    v_ltv          NUMBER;
    v_decision     VARCHAR2(10) := 'APPROVE';
    v_risk_weight  NUMBER;
  BEGIN
    IF p_credit_score < c_min_score THEN
      raise_application_error(-20010, 'Credit score below the minimum of 580');
    END IF;

    v_dti := p_monthly_debt / NULLIF(p_monthly_income, 0);
    IF v_dti > 0.43 THEN
      v_decision := 'DECLINE';
    ELSIF v_dti > 0.36 THEN
      v_decision := 'REFER';
    END IF;

    IF p_loan_amount > c_max_unsecured AND p_collateral_value = 0 THEN
      v_decision := 'REFER';
    END IF;

    v_ltv := p_loan_amount / NULLIF(p_collateral_value, 0);
    IF v_ltv > 0.8 THEN
      require_mortgage_insurance(p_loan_amount);
    END IF;

    v_risk_weight := CASE p_employment_type
                       WHEN 'SALARIED' THEN 1.0
                       WHEN 'SELF'     THEN 1.25
                       WHEN 'CONTRACT' THEN 1.15
                       WHEN 'RETIRED'  THEN 1.1
                       ELSE 1.4
                     END;

    IF MONTHS_BETWEEN(SYSDATE, p_employment_start) < 24 THEN
      v_decision := 'REFER';
    END IF;

    IF p_credit_score >= 760 AND v_dti <= 0.28 THEN
      v_decision := 'FASTTRACK';
    END IF;

    RETURN v_decision;
  END assess_application;

  FUNCTION loan_apr (p_base_rate IN NUMBER, p_risk_weight IN NUMBER) RETURN NUMBER IS
    v_apr NUMBER;
  BEGIN
    v_apr := p_base_rate + c_risk_premium * p_risk_weight;
    IF v_apr > 0.2499 THEN
      v_apr := 0.2499;
    END IF;
    RETURN v_apr;
  END loan_apr;
END loan_approval;
/
