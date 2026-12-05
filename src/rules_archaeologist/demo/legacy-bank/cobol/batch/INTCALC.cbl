       IDENTIFICATION DIVISION.
       PROGRAM-ID. INTCALC.
      *----------------------------------------------------------------*
      * MONTHLY INTEREST ACCRUAL FOR SAVINGS PRODUCTS                  *
      * RUNS NIGHTLY ON THE LAST BUSINESS DAY OF THE MONTH             *
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
           COPY ACCTREC.
       01  WS-WORK-AREAS.
           05  WS-INT-RATE             PIC 9V9(5)    VALUE 0.
           05  WS-BONUS-RATE           PIC 9V9(5)    VALUE 0.0025.
           05  WS-MONTHLY-INT          PIC S9(9)V99  VALUE 0.
           05  WS-DAYS-SINCE-TXN       PIC 9(5)      VALUE 0.
           05  WS-EOF                  PIC X         VALUE 'N'.
       PROCEDURE DIVISION.
       0000-MAIN.
           PERFORM 1000-READ-ACCOUNT
           PERFORM 2000-ACCRUE UNTIL WS-EOF = 'Y'
           STOP RUN.
       1000-READ-ACCOUNT.
           READ ACCOUNT-FILE
               AT END MOVE 'Y' TO WS-EOF
           END-READ.
       2000-ACCRUE.
           IF ACCT-CLOSED OR ACCT-FROZEN
              PERFORM 1000-READ-ACCOUNT
              GO TO 2000-EXIT
           END-IF
           EVALUATE ACCT-TYPE
              WHEN 'SAV'
                 MOVE 0.0125 TO WS-INT-RATE
              WHEN 'MMA'
                 MOVE 0.0210 TO WS-INT-RATE
              WHEN 'CD1'
                 MOVE 0.0350 TO WS-INT-RATE
              WHEN 'CD5'
                 MOVE 0.0425 TO WS-INT-RATE
              WHEN 'CHK'
                 MOVE 0.0005 TO WS-INT-RATE
              WHEN OTHER
                 MOVE 0 TO WS-INT-RATE
           END-EVALUATE
           IF ACCT-BAL IS GREATER THAN 100000
              ADD WS-BONUS-RATE TO WS-INT-RATE
           END-IF
           IF ACCT-BAL < 500
              MOVE 0 TO WS-INT-RATE
           END-IF
           IF TIER-PREMIER AND ACCT-TYPE = 'SAV'
              ADD 0.0015 TO WS-INT-RATE
           END-IF
           COMPUTE WS-MONTHLY-INT ROUNDED = ACCT-BAL * WS-INT-RATE / 12
           IF WS-DAYS-SINCE-TXN > 365
              SET ACCT-DORMANT TO TRUE
           END-IF
           IF ACCT-DORMANT AND WS-DAYS-SINCE-TXN > 1095
              MOVE 'ESCHEAT REVIEW REQUIRED' TO WS-ERR-MSG
           END-IF
           PERFORM 1000-READ-ACCOUNT.
       2000-EXIT.
           EXIT.
