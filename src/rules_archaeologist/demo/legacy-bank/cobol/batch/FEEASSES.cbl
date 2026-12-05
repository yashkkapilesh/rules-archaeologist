       IDENTIFICATION DIVISION.
       PROGRAM-ID. FEEASSES.
      *----------------------------------------------------------------*
      * MONTHLY SERVICE CHARGE ASSESSMENT                              *
      * CHANGE LOG                                                     *
      *   1991-07-02 RJK  ORIGINAL                                     *
      *   2004-10-19 MPL  OVERDRAFT FEE CAP PER REG E REVIEW           *
      *   2013-02-27 ---  ATM FEES FOR NON-NETWORK WITHDRAWALS         *
      *----------------------------------------------------------------*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
           COPY ACCTREC.
       01  WS-FEES.
           05  WS-MAINT-FEE            PIC 9(3)V99   VALUE 0.
           05  WS-OD-FEE               PIC 9(5)V99   VALUE 0.
           05  WS-OD-COUNT             PIC 9(3)      VALUE 0.
           05  WS-ATM-FEE              PIC 9(5)V99   VALUE 0.
           05  WS-ATM-WITHDRAWALS      PIC 9(3)      VALUE 0.
           05  WS-OD-ITEM-FEE          PIC 9(3)V99   VALUE 35.00.
           05  WS-ERR-MSG              PIC X(60).
       PROCEDURE DIVISION.
       3000-ASSESS-FEES.
           MOVE 0 TO WS-MAINT-FEE
           IF ACCT-BAL < 1500 AND NOT TIER-PREMIER
              MOVE 12.00 TO WS-MAINT-FEE
           END-IF
      * SENIORS AND STUDENTS DO NOT PAY THE MAINTENANCE FEE
           IF CUST-AGE NOT LESS THAN 65
              MOVE 0 TO WS-MAINT-FEE
           END-IF
           IF TIER-STUDENT AND CUST-AGE < 25
              MOVE 0 TO WS-MAINT-FEE
           END-IF
           IF WS-OD-COUNT > 0
              COMPUTE WS-OD-FEE = WS-OD-ITEM-FEE * WS-OD-COUNT
           END-IF
           IF WS-OD-FEE > 140
              MOVE 140 TO WS-OD-FEE
           END-IF
           IF WS-ATM-WITHDRAWALS > 4
              COMPUTE WS-ATM-FEE = (WS-ATM-WITHDRAWALS - 4) * 2.50
           END-IF
           IF ACCT-CLOSED AND ACCT-BAL < 0
              MOVE 'NEGATIVE BALANCE ON CLOSED ACCOUNT' TO WS-ERR-MSG
              PERFORM 9000-WRITE-EXCEPTION
           END-IF
           IF ACCT-BAL < 0 - ACCT-OD-LIMIT
              DISPLAY 'ERROR: OVERDRAFT LIMIT EXCEEDED ' ACCT-NUMBER
              SET ACCT-FROZEN TO TRUE
           END-IF.
       9000-WRITE-EXCEPTION.
           DISPLAY WS-ERR-MSG.
