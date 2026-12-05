      *================================================================*
      * ACCTREC  - ACCOUNT MASTER RECORD LAYOUT                        *
      * LAKESHORE MUTUAL SAVINGS - CORE DEPOSITS                       *
      * LAST CHANGED 1998-03-11  Y2K DATE EXPANSION                    *
      *================================================================*
       01  ACCOUNT-RECORD.
           05  ACCT-NUMBER             PIC X(12).
           05  ACCT-TYPE               PIC X(3).
           05  ACCT-STATUS             PIC X.
               88  ACCT-ACTIVE         VALUE 'A'.
               88  ACCT-DORMANT        VALUE 'D'.
               88  ACCT-CLOSED         VALUE 'C'.
               88  ACCT-FROZEN         VALUE 'F'.
           05  ACCT-BAL                PIC S9(11)V99 COMP-3.
           05  ACCT-OPEN-DATE          PIC 9(8).
           05  ACCT-LAST-TXN-DATE      PIC 9(8).
           05  CUST-TIER               PIC X.
               88  TIER-PREMIER        VALUE 'P'.
               88  TIER-STANDARD       VALUE 'S'.
               88  TIER-STUDENT        VALUE 'T'.
           05  CUST-AGE                PIC 9(3).
           05  ACCT-OD-LIMIT           PIC S9(7)V99 COMP-3.
