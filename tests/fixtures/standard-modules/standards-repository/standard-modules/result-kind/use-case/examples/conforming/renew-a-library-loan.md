---
use_case_uuid: 9cc429e9-882f-4792-b73c-06b4232fbf3f
use_case_slug: renew-a-library-loan
title: "Renew a Library Loan"
document_schema_version: 2
written_on: 2026-11-30
supplied_by_member_uuid: 82f33667-de4c-4fe4-9a14-c302835369b1
---

# Renew a Library Loan

## Goal

Keep a borrowed item longer by renewing its loan online before it is due, and know the new due date at once. [S1]

## Actor

**A borrower** with at least one item on loan, using the library's online catalogue on a phone or a computer, possibly with a keyboard only or a screen reader. [S1, S3]

## Assumptions

- Dates are the library's local dates, so a loan due today can still be renewed today. [S2]

## Preconditions

- The borrower is signed in to the catalogue. [S1]
- The borrower has at least one item on loan. [S1]

## Triggers

- **T1** The borrower opens their loans page. [S1]

## Main Flow

1. The catalogue lists each item on loan with its due date, and offers Renew beside each loan that can be renewed. [S1, S2]
2. The borrower chooses Renew beside one item. [S1]
3. The catalogue renews the loan until 21 days after today and shows the new due date beside the item. [S2]
4. The catalogue confirms the renewal, naming the item and its new due date. [S1]

## Alternative Flows

### A1. Renew every loan at once

- **Branches from:** step 1
- **Rejoins at:** step 4

1. The borrower chooses Renew all. [S1]
2. The catalogue renews every loan that can be renewed, and shows beside each loan that cannot be renewed why it was not. [S1, S2]

## Error Flows

### E1. Reserved since the list was shown

- **Branches from:** step 2
- **Ends:** goal not met

1. Another borrower reserved the item after the list was shown; the catalogue leaves the loan's due date unchanged and says the item is reserved. [S2]

### E2. Renewal limit reached

- **Branches from:** step 1
- **Ends:** goal not met

1. The loan has already been renewed twice; the catalogue offers no Renew beside it and says the renewal limit is reached. [S2]

### E3. Renewals blocked by unpaid fines

- **Branches from:** step 1
- **Ends:** goal not met

1. The borrower owes fines over the library's limit; the catalogue offers no Renew beside any loan and says renewals are blocked until the fines are paid. [S2]

### E4. Loan records unavailable

- **Branches from:** trigger T1
- **Ends:** goal not met

1. The catalogue cannot reach the loan records; it says renewals are unavailable for now and changes no loan. [S1]

## Acceptance Criteria

### AC-1: Each loan shows its due date

- **Given** a borrower with items on loan
- **When** they open their loans page
- **Then** each item on loan is listed with its due date
- **Covers:** Main
- **Sources:** S1

### AC-2: Renew is offered only where a loan can be renewed

- **Given** one loan that can be renewed and one that cannot
- **When** the borrower opens their loans page
- **Then** Renew is offered beside the loan that can be renewed
- **Not** Renew is offered beside the loan that cannot be renewed
- **Covers:** Main, E2, E3
- **Sources:** S1, S2

### AC-3: Renewing extends the loan to 21 days after today

- **Given** a loan that can be renewed
- **When** the borrower renews it
- **Then** its due date becomes 21 days after today
- **Not** the due date of any other loan changes
- **Covers:** Main
- **Sources:** S2

### AC-4: The confirmation names the item and its new due date

- **Given** a loan the borrower has just renewed
- **When** the renewal completes
- **Then** a confirmation names the item and its new due date
- **Covers:** Main, A1
- **Sources:** S1

### AC-5: Renew all renews every loan that can be renewed

- **Given** loans of which some can be renewed and some cannot
- **When** the borrower chooses Renew all
- **Then** each loan that can be renewed has a due date 21 days after today
- **Not** a loan that cannot be renewed changes its due date
- **Covers:** A1
- **Sources:** S1, S2

### AC-6: A loan that cannot be renewed shows why

- **Given** a loan that cannot be renewed because its item is reserved, its renewal limit is reached, or renewals are blocked by fines
- **When** the borrower views it or tries to renew it
- **Then** the catalogue states that reason beside the item
- **Not** a reason other than the one that applies is shown
- **Covers:** A1, E1, E2, E3
- **Sources:** S1, S2

### AC-7: An item reserved since the list was shown is not renewed

- **Given** a loan whose item another borrower reserved after the loans page was shown
- **When** the borrower chooses Renew beside it
- **Then** the loan's due date is unchanged
- **Not** a confirmation of renewal is shown
- **Covers:** E1
- **Sources:** S2

### AC-8: A loan renewed twice cannot be renewed again

- **Given** a loan that has been renewed twice
- **When** the borrower opens their loans page
- **Then** that loan cannot be renewed
- **Covers:** E2
- **Sources:** S2

### AC-9: Unpaid fines over the limit block every renewal

- **Given** a borrower who owes fines over the library's limit
- **When** they open their loans page
- **Then** no loan can be renewed
- **Covers:** E3
- **Sources:** S2

### AC-10: Loan records unavailable changes nothing

- **Given** the catalogue cannot reach the loan records
- **When** the borrower opens their loans page
- **Then** the catalogue says renewals are unavailable for now
- **Not** any loan's due date changes
- **Covers:** E4
- **Sources:** S1

## Quality Criteria

### QC-1: Renewal answers within two seconds

- **Given** the catalogue under its usual daily load
- **When** borrowers renew loans
- **Then** the new due date is shown within 2 seconds for at least 95 of every 100 renewals
- **Sources:** S1

### QC-2: No accessibility violations

- **Given** the loans page on a phone and on a computer
- **When** it is scanned with axe for the WCAG 2.2 A and AA rules
- **Then** no violations are reported
- **Sources:** S3

## Constraints

### C-1: Renewals change the library's own loan records

- **Constraint:** A renewal changes the due date in the library's existing loan records, never in a copy kept by the catalogue.
- **Reason:** The desks and the self-service machines read the loan records, so a copy could show them a different due date.
- **Sources:** S1

## Out of Scope

### OS-1: Paying fines online

- **Target:** The borrower pays outstanding fines from the loans page, so a block on renewing can be lifted without visiting a desk.
- **Reopens when:** The library adopts a payment provider.
- **Gap meanwhile:** A borrower blocked by fines pays at a desk, then renews (E3).
- **Sources:** S1

### OS-2: Renewing automatically

- **Target:** A loan that can be renewed renews itself on its due date, and the borrower is told the new date.
- **Reopens when:** Late returns of loans that could have been renewed exceed one in ten in a month.
- **Gap meanwhile:** Borrowers renew by hand; a loan not renewed in time is returned late.
- **Sources:** S1

## Open Questions

### Q-1: Is renewing by telephone wanted, as a use case of its own?

- **Affects:** None
- **Settles it:** The member who requested this use case.

## Sources

- **S1** request: request record `5037b601-7862-466e-ae99-4fa4a6cd6d0d`
- **S2** ruling: {document_kind: decision, document_uuid: 3c6a3a26-0f31-4e0d-bd61-3bcfdcee5ff4, document_title: "Loans renew for 21 days, at most twice, unless reserved or blocked by fines"}
- **S3** ruling: {document_kind: decision, document_uuid: 2d0556e0-969b-44f5-82e0-49c19840dc33, document_title: "The catalogue meets WCAG 2.2 A and AA"}
