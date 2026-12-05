# Business rules catalogue: legacy-bank

![business rules: 66 rules · 60 undocumented](https://img.shields.io/badge/business%20rules-66%20rules%20%C2%B7%2060%20undocumented-C2663B)

**We found 60 undocumented business rules in legacy-bank.** Dug through 9 files and 380 lines of COBOL, PL/SQL, Java, C#, SQL and Python: 66 rules in 7 domains, 53 with high confidence. 6 written down in comments or 1 document. The richest layer is plsql/packages with 19 finds.

| Rules | Undocumented | High confidence | Files | Lines |
|--:|--:|--:|--:|--:|
| 66 | 60 | 53 | 9 | 380 |

## Layers

| Layer | Folder | Language | Lines | Finds | Undocumented |
|--:|---|---|--:|--:|--:|
| 1 | `csharp/online` | C# | 30 | 4 | 4 |
| 2 | `java/kyc` | Java | 45 | 4 | 4 |
| 3 | `etl` | Python | 24 | 6 | 6 |
| 4 | `plsql/packages` | PL/SQL | 119 | 19 | 16 |
| 5 | `sql/schema` | SQL | 25 | 8 | 8 |
| 6 | `cobol/batch` | COBOL | 115 | 18 | 15 |
| 7 | `cobol/copybooks` | COBOL | 22 | 7 | 7 |

## Credit and lending

14 rules, 12 undocumented.

7. **When annual income is more than 200,000 and number of documents is below 2, reject with “High-income applicants need two proofs of income”.**  
   Validation, high confidence (0.97), **undocumented**. `java/kyc/KycValidator.java:23` in `validate`, grid G2, id `R1a3aa4`  
   `if (annualIncome &gt; 200000 && documents.size() &lt; 2) { throw new ValidationException("High-income applicants need two proofs of income");`

8. **Credit score ÷ 100 chooses the outcome by a table: 8 → “LOW”; 7 → “MEDIUM”; 6 → “HIGH”; anything else → “DECLINE”.**  
   Lookup table, high confidence (0.90), **undocumented**. `java/kyc/KycValidator.java:34` in `riskBand`, grid I2, id `R37cee1`  
   `switch (creditScore / 100) { case 8: return "LOW"; case 7:`
   - 8 → “LOW”
   - 7 → “MEDIUM”
   - 6 → “HIGH”
   - anything else → “DECLINE”

15. **Maximum unsecured is fixed at 50,000.**  
   Fixed value, medium confidence (0.68), **undocumented**. `plsql/packages/loan_approval.pkb:3` in `loan_approval`, grid A4, id `R1f7abb`  
   `c_max_unsecured CONSTANT NUMBER := 50000;`

16. **Minimum score is fixed at 580.**  
   Fixed value, medium confidence (0.68), written down in docs/BUSINESS_RULES.md. `plsql/packages/loan_approval.pkb:4` in `loan_approval`, grid A4, id `R7705b2`  
   `c_min_score CONSTANT NUMBER := 580;`

17. **Risk premium is fixed at 0.0175 (1.75%).**  
   Rate, high confidence (0.94), **undocumented**. `plsql/packages/loan_approval.pkb:5` in `loan_approval`, grid A4, id `Re257c0`  
   `c_risk_premium CONSTANT NUMBER := 0.0175;`

18. **When credit score is below minimum score (580), reject with “Credit score below the minimum of 580” (error -20010).**  
   Validation, high confidence (0.97), written down in docs/BUSINESS_RULES.md. `plsql/packages/loan_approval.pkb:21` in `assess_application`, grid C4, id `R155076`  
   `IF p_credit_score &lt; c_min_score THEN raise_application_error(-20010, 'Credit score below the minimum of 580');`

19. **When debt-to-income is more than 0.43, set decision to “DECLINE”.**  
   Threshold, high confidence (0.80), **undocumented**. `plsql/packages/loan_approval.pkb:26` in `assess_application`, grid C4, id `R996426`  
   `IF v_dti &gt; 0.43 THEN v_decision := 'DECLINE';`

20. **When debt-to-income is more than 0.36, set decision to “REFER”.**  
   Threshold, high confidence (0.80), **undocumented**. `plsql/packages/loan_approval.pkb:28` in `assess_application`, grid C4, id `R55f30f`  
   `ELSIF v_dti &gt; 0.36 THEN v_decision := 'REFER';`

21. **When loan amount is more than maximum unsecured (50,000) and collateral value is 0, set decision to “REFER”.**  
   Threshold, high confidence (0.80), **undocumented**. `plsql/packages/loan_approval.pkb:32` in `assess_application`, grid D4, id `R80e71b`  
   `IF p_loan_amount &gt; c_max_unsecured AND p_collateral_value = 0 THEN v_decision := 'REFER';`

22. **When loan-to-value is more than 0.8, call require mortgage insurance.**  
   Threshold, high confidence (0.80), **undocumented**. `plsql/packages/loan_approval.pkb:37` in `assess_application`, grid D4, id `R50658c`  
   `IF v_ltv &gt; 0.8 THEN require_mortgage_insurance(p_loan_amount);`

23. **Employment type sets risk weight by a table: “SALARIED” → 1.0; “SELF” → 1.25; “CONTRACT” → 1.15; “RETIRED” → 1.1; and 1 more.**  
   Lookup table, high confidence (0.90), **undocumented**. `plsql/packages/loan_approval.pkb:41` in `assess_application`, grid E4, id `R5f00c1`  
   `v_risk_weight := CASE p_employment_type WHEN 'SALARIED' THEN 1.0 WHEN 'SELF' THEN 1.25 WHEN 'CONTRACT' THEN 1.15`
   - “SALARIED” → 1.0
   - “SELF” → 1.25
   - “CONTRACT” → 1.15
   - “RETIRED” → 1.1
   - anything else → 1.4

24. **When months since employment start is below 24, set decision to “REFER”.**  
   Date or period, high confidence (0.80), **undocumented**. `plsql/packages/loan_approval.pkb:49` in `assess_application`, grid E4, id `R76b7f9`  
   `IF MONTHS_BETWEEN(SYSDATE, p_employment_start) &lt; 24 THEN v_decision := 'REFER';`

25. **When credit score is at least 760 and debt-to-income is at most 0.28, set decision to “FASTTRACK”.**  
   Threshold, high confidence (0.80), **undocumented**. `plsql/packages/loan_approval.pkb:53` in `assess_application`, grid F4, id `R048548`  
   `IF p_credit_score &gt;= 760 AND v_dti &lt;= 0.28 THEN v_decision := 'FASTTRACK';`

37. **Principal is at least 1,000 (the database rejects any other value in loans).**  
   Constraint, high confidence (0.97), **undocumented**. `sql/schema/accounts.sql:14` in `loans`, grid G5, id `R0a77c3`  
   `principal NUMBER(13,2) CHECK (principal &gt;= 1000),`

## Payments and transfers

14 rules, 13 undocumented.

1. **When amount is at most 0, reject with “Transfer amount must be positive”.**  
   Validation, high confidence (0.97), **undocumented**. `csharp/online/TransferPolicy.cs:12` in `Check`, grid E1, id `Raec542`  
   `if (t.Amount &lt;= 0) { throw new ArgumentException("Transfer amount must be positive");`

2. **When channel is “MOBILE” and amount is more than mobile deposit limit (5,000), reject with “Mobile transfers are limited to 5,000 per day”.**  
   Validation, high confidence (0.97), **undocumented**. `csharp/online/TransferPolicy.cs:16` in `Check`, grid G1, id `R33a502`  
   `if (t.Channel == "MOBILE" && t.Amount &gt; MobileDepositLimit) { throw new PolicyException("Mobile transfers are limited to 5,000 per day");`

3. **When is international and tenure months is below 6, reject with “International wires need six months of account history”.**  
   Validation, high confidence (0.97), **undocumented**. `csharp/online/TransferPolicy.cs:20` in `Check`, grid H1, id `R24e78e`  
   `if (t.IsInternational && c.TenureMonths &lt; 6) { throw new PolicyException("International wires need six months of account history");`

4. **When amount is more than 25,000, set requires callback to true.**  
   Threshold, high confidence (0.80), **undocumented**. `csharp/online/TransferPolicy.cs:24` in `Check`, grid J1, id `R788a5c`  
   `if (t.Amount &gt; 25000) { t.RequiresCallback = true;`

12. **When amount is at least 10,000, add flag for CTR to lines.**  
   Threshold, high confidence (0.80), **undocumented**. `etl/statement_rules.py:13` in `statement_lines`, grid G3, id `R4c7de4`  
   `if txn.amount &gt;= 10000: lines.append(flag_for_ctr(txn))`

27. **When amount is below minimum due, reject with “Payment is less than the minimum amount due” (error -20031).**  
   Validation, high confidence (0.97), **undocumented**. `plsql/packages/payment_rules.pkb:13` in `apply_payment`, grid I4, id `R6ea1ff`  
   `IF p_amount &lt; v_min_due THEN raise_application_error(-20031, 'Payment is less than the minimum amount due');`

28. **When days late is more than 15, set late fee to the greater of (25, amount × 0.05).**  
   Date or period, high confidence (0.80), written down in docs/BUSINESS_RULES.md. `plsql/packages/payment_rules.pkb:20` in `apply_payment`, grid J4, id `R1faeea`  
   `IF v_days_late &gt; 15 THEN v_late_fee := GREATEST(25, p_amount * 0.05);`

29. **When days late is more than 90, set status to “DEFAULT”.**  
   Date or period, high confidence (0.80), **undocumented**. `plsql/packages/payment_rules.pkb:24` in `apply_payment`, grid J4, id `Rae779c`  
   `IF v_days_late &gt; 90 THEN v_status := 'DEFAULT';`

30. **When days late is more than 30, set status to “DELINQ”.**  
   Date or period, high confidence (0.80), **undocumented**. `plsql/packages/payment_rules.pkb:26` in `apply_payment`, grid J4, id `R72a92f`  
   `ELSIF v_days_late &gt; 30 THEN v_status := 'DELINQ';`

32. **When today total + amount is more than 10,000, reject with “Daily transfer limit of 10,000 exceeded” (error -20040).**  
   Validation, high confidence (0.97), **undocumented**. `plsql/packages/payment_rules.pkb:40` in `transfer`, grid L4, id `Reea0f3`  
   `IF v_today_total + p_amount &gt; 10000 THEN raise_application_error(-20040, 'Daily transfer limit of 10,000 exceeded');`

33. **When amount is more than 3,000, call hold for review.**  
   Threshold, high confidence (0.80), **undocumented**. `plsql/packages/payment_rules.pkb:43` in `transfer`, grid L4, id `Rc90614`  
   `IF p_amount &gt; 3000 AND is_new_payee(p_from, p_to) THEN hold_for_review(p_from, p_to, p_amount);`

48. **When ATM withdrawals is more than 4, calculate ATM fee as (ATM withdrawals - 4) × 2.50.**  
   Threshold, high confidence (0.80), **undocumented**. `cobol/batch/FEEASSES.cbl:40` in `3000-ASSESS-FEES`, grid E6, id `Rc956a3`  
   `IF WS-ATM-WITHDRAWALS &gt; 4 COMPUTE WS-ATM-FEE = (WS-ATM-WITHDRAWALS - 4) * 2.50 END-IF`

58. **When days since transaction is more than 365, set account status to “D” (dormant).**  
   Date or period, high confidence (0.80), **undocumented**. `cobol/batch/INTCALC.cbl:55` in `2000-ACCRUE`, grid L6, id `R8666e7`  
   `IF WS-DAYS-SINCE-TXN &gt; 365 SET ACCT-DORMANT TO TRUE END-IF`

59. **When account status is “D” (dormant) and days since transaction is more than 1,095, reject with “ESCHEAT REVIEW REQUIRED”.**  
   Validation, high confidence (0.97), **undocumented**. `cobol/batch/INTCALC.cbl:58` in `2000-ACCRUE`, grid L6, id `Ra93b8c`  
   `IF ACCT-DORMANT AND WS-DAYS-SINCE-TXN &gt; 1095 MOVE 'ESCHEAT REVIEW REQUIRED' TO WS-ERR-MSG END-IF`

## Account lifecycle

11 rules, 11 undocumented.

11. **When balance is below 0 and status is “C”, reject with “Cannot produce a statement for a closed account in deficit”.**  
   Validation, high confidence (0.97), **undocumented**. `etl/statement_rules.py:10` in `statement_lines`, grid E3, id `R90fa8d`  
   `if account.balance &lt; 0 and account.status == "C": raise ValueError("Cannot produce a statement for a closed account in deficit")`

31. **Status is translated by a table: “DEFAULT” → “D”; “DELINQ” → “L”; “CURRENT” → “C”; anything else → “C”.**  
   Lookup table, high confidence (0.90), **undocumented**. `plsql/packages/payment_rules.pkb:31` in `apply_payment`, grid K4, id `Rfde9e2`  
   `SET status = DECODE(v_status, 'DEFAULT', 'D', 'DELINQ', 'L', 'CURRENT', 'C', 'C')`
   - “DEFAULT” → “D”
   - “DELINQ” → “L”
   - “CURRENT” → “C”
   - anything else → “C”

35. **Status is one of “A”, “D”, “C” or “F” (the database rejects any other value in accounts).**  
   Constraint, high confidence (0.97), **undocumented**. `sql/schema/accounts.sql:5` in `accounts`, grid C5, id `Rc90704`  
   `status CHAR(1) DEFAULT 'A' CHECK (status IN ('A', 'D', 'C', 'F')),`

38. **Term months is between 12 and 360 (the database rejects any other value in loans).**  
   Constraint, high confidence (0.97), **undocumented**. `sql/schema/accounts.sql:15` in `loans`, grid G5, id `R8d8ab9`  
   `term_months NUMBER(3) CHECK (term_months BETWEEN 12 AND 360),`

40. **Status is one of “C”, “L”, “D” or “P” (the database rejects any other value in loans).**  
   Constraint, high confidence (0.97), **undocumented**. `sql/schema/accounts.sql:17` in `loans`, grid H5, id `R27875f`  
   `status CHAR(1) DEFAULT 'C' CHECK (status IN ('C', 'L', 'D', 'P'))`

49. **When account status is “C” (closed) and account balance is below 0, reject with “NEGATIVE BALANCE ON CLOSED ACCOUNT”.**  
   Validation, high confidence (0.97), **undocumented**. `cobol/batch/FEEASSES.cbl:43` in `3000-ASSESS-FEES`, grid E6, id `R96df5a`  
   `IF ACCT-CLOSED AND ACCT-BAL &lt; 0 MOVE 'NEGATIVE BALANCE ON CLOSED ACCOUNT' TO WS-ERR-MSG PERFORM 9000-WRITE-EXCEPTION END-IF`

52. **When account status is “C” or “F” (closed or frozen), run read account.**  
   Status code, high confidence (0.80), **undocumented**. `cobol/batch/INTCALC.cbl:27` in `2000-ACCRUE`, grid I6, id `R75c756`  
   `IF ACCT-CLOSED OR ACCT-FROZEN PERFORM 1000-READ-ACCOUNT GO TO 2000-EXIT END-IF`

60. **Account status “A” means active.**  
   Status code, medium confidence (0.74), **undocumented**. `cobol/copybooks/ACCTREC.cpy:10`, grid F7, id `R22bc30`  
   `88 ACCT-ACTIVE VALUE 'A'.`

61. **Account status “D” means dormant.**  
   Status code, medium confidence (0.74), **undocumented**. `cobol/copybooks/ACCTREC.cpy:11`, grid F7, id `Rd91b7d`  
   `88 ACCT-DORMANT VALUE 'D'.`

62. **Account status “C” means closed.**  
   Status code, medium confidence (0.74), **undocumented**. `cobol/copybooks/ACCTREC.cpy:12`, grid G7, id `R537047`  
   `88 ACCT-CLOSED VALUE 'C'.`

63. **Account status “F” means frozen.**  
   Status code, medium confidence (0.74), **undocumented**. `cobol/copybooks/ACCTREC.cpy:13`, grid G7, id `R9195b6`  
   `88 ACCT-FROZEN VALUE 'F'.`

## Interest and rates

9 rules, 9 undocumented.

14. **When year interest is at least 10, return form “1099-INT”, amount round(year interest.**  
   Date or period, high confidence (0.80), **undocumented**. `etl/statement_rules.py:22` in `interest_summary`, grid K3, id `Rc4ec1c`  
   `if year_interest &gt;= 10: return {"form": "1099-INT", "amount": round(year_interest, 2)}`

26. **When APR is more than 0.2499, set APR to 0.2499.**  
   Threshold, high confidence (0.80), **undocumented**. `plsql/packages/loan_approval.pkb:64` in `loan_apr`, grid G4, id `Rdc87aa`  
   `IF v_apr &gt; 0.2499 THEN v_apr := 0.2499;`

39. **Interest rate is below 0.25 (the database rejects any other value in loans).**  
   Constraint, high confidence (0.97), **undocumented**. `sql/schema/accounts.sql:16` in `loans`, grid H5, id `R6f5961`  
   `interest_rate NUMBER(6,5) CHECK (interest_rate &lt; 0.25),`

51. **Bonus rate is fixed at 0.0025 (0.25%).**  
   Rate, high confidence (0.94), **undocumented**. `cobol/batch/INTCALC.cbl:13` in `INTCALC`, grid G6, id `R77c6f5`  
   `05 WS-BONUS-RATE PIC 9V9(5) VALUE 0.0025.`

53. **Account type sets interest rate by a table: “SAV” → 0.0125; “MMA” → 0.0210; “CD1” → 0.0350; “CD5” → 0.0425; and 2 more.**  
   Lookup table, high confidence (0.90), **undocumented**. `cobol/batch/INTCALC.cbl:31` in `2000-ACCRUE`, grid I6, id `R47fb28`  
   `EVALUATE ACCT-TYPE WHEN 'SAV' MOVE 0.0125 TO WS-INT-RATE WHEN 'MMA'`
   - “SAV” → 0.0125
   - “MMA” → 0.0210
   - “CD1” → 0.0350
   - “CD5” → 0.0425
   - “CHK” → 0.0005
   - anything else → 0

54. **When account balance is more than 100,000, add bonus rate (0.0025) to interest rate.**  
   Threshold, high confidence (0.80), **undocumented**. `cobol/batch/INTCALC.cbl:45` in `2000-ACCRUE`, grid K6, id `R141b51`  
   `IF ACCT-BAL IS GREATER THAN 100000 ADD WS-BONUS-RATE TO WS-INT-RATE END-IF`

55. **When account balance is below 500, set interest rate to 0.**  
   Threshold, high confidence (0.80), **undocumented**. `cobol/batch/INTCALC.cbl:48` in `2000-ACCRUE`, grid K6, id `R06327d`  
   `IF ACCT-BAL &lt; 500 MOVE 0 TO WS-INT-RATE END-IF`

56. **When customer tier is “P” (premier) and account type is “SAV”, add 0.0015 to interest rate.**  
   Status code, high confidence (0.80), **undocumented**. `cobol/batch/INTCALC.cbl:51` in `2000-ACCRUE`, grid K6, id `Rbd9203`  
   `IF TIER-PREMIER AND ACCT-TYPE = 'SAV' ADD 0.0015 TO WS-INT-RATE END-IF`

57. **Calculate monthly interest as account balance × interest rate ÷ 12.**  
   Fixed value, medium confidence (0.58), **undocumented**. `cobol/batch/INTCALC.cbl:54` in `2000-ACCRUE`, grid L6, id `Rb6de27`  
   `COMPUTE WS-MONTHLY-INT ROUNDED = ACCT-BAL * WS-INT-RATE / 12`

## Customer eligibility

8 rules, 8 undocumented.

5. **When age is below 18, reject with “Applicant must be 18 or older”.**  
   Validation, high confidence (0.97), **undocumented**. `java/kyc/KycValidator.java:16` in `validate`, grid E2, id `R39e314`  
   `if (age &lt; 18) { throw new ValidationException("Applicant must be 18 or older");`

6. **When country is not “US”, reject with “Only US residents can open an account online”.**  
   Validation, high confidence (0.97), **undocumented**. `java/kyc/KycValidator.java:19` in `validate`, grid E2, id `Rd6d42e`  
   `if (!applicant.getCountry().equals("US")) { throw new ValidationException("Only US residents can open an account online");`

13. **When not e statements and tier is not “P”, add charge (“PAP”, paper statement fee (2.00)) to lines.**  
   Status code, high confidence (0.80), **undocumented**. `etl/statement_rules.py:16` in `statement_lines`, grid H3, id `Ra820aa`  
   `if not account.e_statements and account.tier != "P": lines.append(charge(account, "PAP", PAPER_STATEMENT_FEE))`

41. **Tier is one of “P”, “S” or “T” (the database rejects any other value in customers).**  
   Constraint, high confidence (0.97), **undocumented**. `sql/schema/accounts.sql:22` in `customers`, grid K5, id `Rb3d62f`  
   `tier CHAR(1) DEFAULT 'S' CHECK (tier IN ('P', 'S', 'T')),`

45. **When customer tier is “T” (student) and customer age is below 25, set maintenance fee to 0.**  
   Date or period, high confidence (0.80), **undocumented**. `cobol/batch/FEEASSES.cbl:31` in `3000-ASSESS-FEES`, grid D6, id `Re3aa2b`  
   `IF TIER-STUDENT AND CUST-AGE &lt; 25 MOVE 0 TO WS-MAINT-FEE END-IF`

64. **Customer tier “P” means premier.**  
   Status code, medium confidence (0.74), **undocumented**. `cobol/copybooks/ACCTREC.cpy:18`, grid J7, id `R23d31c`  
   `88 TIER-PREMIER VALUE 'P'.`

65. **Customer tier “S” means standard.**  
   Status code, medium confidence (0.74), **undocumented**. `cobol/copybooks/ACCTREC.cpy:19`, grid K7, id `Rdbc786`  
   `88 TIER-STANDARD VALUE 'S'.`

66. **Customer tier “T” means student.**  
   Status code, medium confidence (0.74), **undocumented**. `cobol/copybooks/ACCTREC.cpy:20`, grid K7, id `Rc9c22d`  
   `88 TIER-STUDENT VALUE 'T'.`

## Fees and charges

6 rules, 3 undocumented.

9. **Paper statement fee is fixed at 2.00.**  
   Fixed value, medium confidence (0.68), **undocumented**. `etl/statement_rules.py:3`, grid B3, id `R578cd8`  
   `PAPER_STATEMENT_FEE = 2.00`

10. **Fee codes maps “MNT” → “Monthly maintenance”; “ODF” → “Overdraft item”; “ATM” → “Non-network ATM”; “WIR” → “Outgoing wire”; and 1 more.**  
   Lookup table, high confidence (0.90), **undocumented**. `etl/statement_rules.py:4`, grid B3, id `Re51d07`  
   `FEE_CODES = {"MNT": "Monthly maintenance", "ODF": "Overdraft item", "ATM": "Non-network ATM", "WIR": "Outgoing wire", "PAP": "Paper statement"}`
   - “MNT” → “Monthly maintenance”
   - “ODF” → “Overdraft item”
   - “ATM” → “Non-network ATM”
   - “WIR” → “Outgoing wire”
   - “PAP” → “Paper statement”

42. **Overdraft item fee is fixed at 35.00.**  
   Fixed value, medium confidence (0.68), written down in docs/BUSINESS_RULES.md. `cobol/batch/FEEASSES.cbl:19` in `FEEASSES`, grid B6, id `Re89372`  
   `05 WS-OD-ITEM-FEE PIC 9(3)V99 VALUE 35.00.`

43. **When account balance is below 1,500 and customer tier is not “P” (premier), set maintenance fee to 12.00.**  
   Threshold, high confidence (0.80), **undocumented**. `cobol/batch/FEEASSES.cbl:24` in `3000-ASSESS-FEES`, grid C6, id `R7f18cc`  
   `IF ACCT-BAL &lt; 1500 AND NOT TIER-PREMIER MOVE 12.00 TO WS-MAINT-FEE END-IF`

44. **When customer age is at least 65, set maintenance fee to 0.**  
   Date or period, high confidence (0.80), written down in docs/BUSINESS_RULES.md. `cobol/batch/FEEASSES.cbl:28` in `3000-ASSESS-FEES`, grid C6, id `Rbe793c`  
   `IF CUST-AGE NOT LESS THAN 65 MOVE 0 TO WS-MAINT-FEE END-IF`

47. **When overdraft fee is more than 140, set overdraft fee to 140.**  
   Threshold, high confidence (0.80), written down in docs/BUSINESS_RULES.md. `cobol/batch/FEEASSES.cbl:37` in `3000-ASSESS-FEES`, grid D6, id `R79d9e9`  
   `IF WS-OD-FEE &gt; 140 MOVE 140 TO WS-OD-FEE END-IF`

## Overdraft and limits

3 rules, 3 undocumented.

36. **Overdraft limit is between 0 and 2,500 (the database rejects any other value in accounts).**  
   Constraint, high confidence (0.97), **undocumented**. `sql/schema/accounts.sql:7` in `accounts`, grid D5, id `Rc21743`  
   `overdraft_limit NUMBER(9,2) DEFAULT 0 CHECK (overdraft_limit BETWEEN 0 AND 2500),`

46. **When overdraft count is more than 0, calculate overdraft fee as overdraft item fee × overdraft count.**  
   Threshold, medium confidence (0.70), **undocumented**. `cobol/batch/FEEASSES.cbl:34` in `3000-ASSESS-FEES`, grid D6, id `R7e00b8`  
   `IF WS-OD-COUNT &gt; 0 COMPUTE WS-OD-FEE = WS-OD-ITEM-FEE * WS-OD-COUNT END-IF`

50. **In assess fees can reject with “ERROR: OVERDRAFT LIMIT EXCEEDED”.**  
   Validation, high confidence (0.86), **undocumented**. `cobol/batch/FEEASSES.cbl:48` in `3000-ASSESS-FEES`, grid E6, id `Rc322fb`  
   `DISPLAY 'ERROR: OVERDRAFT LIMIT EXCEEDED ' ACCT-NUMBER`

## Other

1 rules, 1 undocumented.

34. **Account type is one of “SAV”, “MMA”, “CD1”, “CD5” or “CHK” (the database rejects any other value in accounts).**  
   Constraint, high confidence (0.86), **undocumented**. `sql/schema/accounts.sql:4` in `accounts`, grid B5, id `Ref8467`  
   `acct_type CHAR(3) NOT NULL CHECK (acct_type IN ('SAV', 'MMA', 'CD1', 'CD5', 'CHK')),`

_Generated locally by rules-archaeologist 0.1.0. Same code in, same catalogue out._
