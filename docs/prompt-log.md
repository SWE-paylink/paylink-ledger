# PayLink Phase One Prompt Log

The log records the prompts, AI responses, and team decisions. Reconstructed prompts are identified where the original wording was unavailable.

Two examples of prompt revision are in Member 1’s entries 1–3. Entry 2 narrows the stakeholder list after the first answer added unsupported roles. Entry 3 corrects who sends and who compares the settlement file.

## Member 1 · Requirements & Product

### 1. Stakeholders

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst.
>
> Context: I am writing the requirements for PayLink, a bill-payment and wallet backend in Egypt (similar to Fawry). Customers pay utility bills (electricity, water, mobile top-up, internet) from a digital wallet, also through agents (small shops with a terminal). PayLink holds customers' money and charges a service fee per payment.
>
> Constraints:
> - Only list real stakeholders for this system.
> - Keep each description to one sentence.
>
> Output format: a table with columns: Stakeholder, What they want from the system, What worries them.
> [The full project brief was pasted earlier in the same conversation.]

**AI response**

AI returned a 12-row stakeholder table: Customer, Agent, Biller, PayLink management, Support employee, Admin / operations, Fraud and risk team, Finance and accounting, Regulator (naming the Central Bank of Egypt), Compliance and audit, Notification providers, and Development and DevOps team.

**Verdict**

Fixed: I read the brief myself and listed the stakeholders by hand, then compared. The Fraud and risk team and the Compliance and audit team do not appear in the brief (it has fraud checks and an audit log as system features, not as teams), and the brief says only "regulators", not a named authority. I removed those, removed the Development team (it is us), and kept Finance and Accounting as a stated assumption because the brief never mentions it. I wrote a second prompt with my final list.

### 2. Stakeholders — final list

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst.
>
> Context: I am writing the requirements pack for PayLink. The full brief is in this conversation. You gave me a stakeholder table earlier. I have reviewed it against the brief and decided on a final list.
>
> Task: Rewrite the stakeholder table so that it contains ONLY these 9 stakeholders, and remove all the others:
> 1. Customer
> 2. Agent
> 3. Biller
> 4. PayLink Management / Business Owner
> 5. Support Employee
> 6. System Administrator
> 7. Finance and Accounting
> 8. Regulators
> 9. Notification Providers
>
> Constraints:
> - Do not add any stakeholder that is not in my list.
> - Keep each description to one sentence.
> - Do not name specific organizations (use "Regulators", not a named authority).
>
> Output format: a table with columns: Stakeholder,  What they want from the system, What worries them.

**AI response**

AI returned a table with exactly my 9 stakeholders and no named authority.

**Verdict**

Fixed: the list was right, but the Biller row said the biller wants to "match them against their settlement files". I noticed this myself: the brief (section 2.2 step 9 and FR-26) says the biller sends the settlement file and PayLink compares it with its own records. I wrote a third prompt to correct that row only.

### 3. Stakeholders — biller row

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst.
>
> Context: This is the stakeholder table for PayLink. The brief says that the biller SENDS the settlement file and PayLink itself COMPARES it with its own records . Your Biller row wrongly said the biller matches payments.
>
> Task: Rewrite ONLY the Biller row.
>
> Constraints:
> - Do not change any other row.
> - Keep each description to one sentence.
> - The biller must be described as the party that sends the settlement file, not the party that compares it.
>
> Output format: the Biller row only, with columns: Stakeholder, What they want from the system, What worries them.

**AI response**

AI rewrote only the Biller row: the biller wants to be paid correctly and to send PayLink a daily settlement file listing every payment it received.

**Verdict**

Accepted: the row now matches the brief (the biller sends the file, PayLink compares it) and no other row changed. I pasted it into the requirements pack in place of the old row.

### 4. User stories — FR-1 to FR-4

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst writing user stories.
>
> Context: This is the PayLink requirements pack. The full brief is in this conversation. The stakeholders are the 9 we finalized.
>
> Task: Turn these functional requirements from the brief into user stories:
> FR-1 A customer can register and has a basic verification level (Must)
> FR-2 A customer can be upgraded to verified, which raises limits (Should)
> FR-3 A customer can view wallet balance (available and held) and transaction history (Must)
> FR-4 A customer can top up the wallet (simulated card or agent cash) (Must)
>
> Constraints:
> - Each requirement becomes 1 to 3 stories if it is large.
> - Every story has 2 or 3 acceptance criteria in Given/When/Then format.
> - Use the exact numbers and rules from the brief (for example 5,000 EGP basic daily limit and 30,000 EGP verified limit).
> - Do not invent features or numbers that are not in the brief.
> - Keep the priority (Must/Should/Could) the same as in the brief.
>
> Output format: for each story: ID (US-1, US-2, ...), the linked FR, the story sentence ("As a ..., I want ..., so that ..."), the priority, and the acceptance criteria.
>
> Example:
> US-X (FR-9): As a customer, I want to pay a bill from my wallet so that I do not have to queue.
> - Given my balance is 500 EGP and the bill is 350 EGP plus a 2.50 EGP fee, When I pay, Then the payment completes and my balance drops by 352.50 EGP.

**AI response**

AI produced 6 stories (US-1 to US-6): registration, upgrade to verified, balance (available and held), transaction history, card top-up and agent cash top-up. It used the 5,000 and 30,000 EGP limits and the priorities from the brief.

**Verdict**

Fixed: most of the output was correct. But US-2 criterion 3 was impossible: a basic account "had already paid 6,000 EGP today" although its limit is 5,000 EGP, so that starting situation can never exist and a test could not be written from it. I wrote a second prompt to fix it.

### 5. User stories — US-2 criterion 3

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst.
>
> Context: This is the PayLink requirements pack. The full brief is in this conversation. You wrote user story US-2 earlier.
>
> Task: Rewrite the acceptance criteria of US-2 only.
>
> Constraints:
> - Your third criterion is impossible: a basic account has a 5,000 EGP daily limit, so it cannot have already paid 6,000 EGP. Fix it so the starting situation is possible (paid amount below the limit, new payment pushes it over).
> - Keep the criterion that shows the limit changes from 5,000 to 30,000 after the upgrade.
> - Use only numbers and rules from the brief.
> - Do not change any other story.
>
> Output format: the story sentence, the priority, and 3 criteria in Given/When/Then.

**AI response**

AI kept criteria 1 and 2 and replaced criterion 3: a basic account that has already paid 4,500 EGP tries to pay a bill with a total of 600 EGP, which would bring the day to 5,100 EGP, above the 5,000 EGP limit, so the payment is rejected.

**Verdict**

Accepted for criterion 3: 4,500 + 600 = 5,100 EGP, which is above 5,000, and the starting situation is now possible. I checked the arithmetic myself. But criterion 2 still used 6,000 EGP, which did not match the numbers of criterion 3, so the pair did not show clearly what the upgrade changes.

### 6. User stories — US-2 criterion 2

2026-11-23 · Tool and model not recorded

**Prompt**

> Role: You are a senior business analyst.
>
> Context: This is the PayLink requirements pack. The full brief is in this conversation. You wrote user story US-2 earlier.
>
> Task: Rewrite ONLY the second acceptance criterion of US-2.
>
> Constraints:
> - The second and third criteria should be a matched pair: the same situation and the same numbers, with a different result depending on the account type.
> - Use these numbers: the customer has already paid 4,500 EGP today and pays a bill with a total of 600 EGP.
> - For the verified account, the payment must NOT be blocked because the day total of 5,100 EGP is within the 30,000 EGP limit.
> - Do not change the first or third criterion, or any other story.
> - Use only numbers and rules from the brief.
>
> Output format: the new second criterion only, in Given/When/Then.
> [Follow-up message to put the change into the story: "make this modification in the user story2".]

**AI response**

AI rewrote criterion 2 with the same numbers as criterion 3 (4,500 EGP already paid, 600 EGP bill, day total 5,100 EGP) for a verified account, so it is not blocked. When I asked it to apply the change, it returned the full US-2 with the new criterion 2 and the other criteria unchanged.

**Verdict**

Accepted: I asked for this improvement myself. Criteria 2 and 3 now describe the same situation, blocked for a basic account and allowed for a verified one, so the test for the upgrade is clearer. I compared the final US-2 with the previous version and only criterion 2 had changed.

### 7. User stories — FR-5 to FR-8

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst writing user stories.
>
> Context: This is the PayLink requirements pack. The full brief is in this conversation. The stakeholders are the 9 we finalized.
>
> Task: Turn these functional requirements from the brief into user stories:
> FR-5 Every balance change creates a ledger entry; balances are computed from the ledger (Must)
> FR-6 An admin can add, edit and disable billers and services (Must)
> FR-7 A customer can see the list of billers and the input fields each requires (Must)
> FR-8 A customer can run a bill inquiry and see the amount, fee and total before paying (Must)
>
> Constraints:
> - Each requirement becomes 1 to 3 stories if it is large.
> - Every story has 2 or 3 acceptance criteria in Given/When/Then format.
> - Use the exact numbers and rules from the brief (for example 5,000 EGP basic daily limit and 30,000 EGP verified limit).
> - Do not invent features or numbers that are not in the brief.
> - Keep the priority (Must/Should/Could) the same as in the brief.
>
> Output format: for each story: ID (US-1, US-2, ...), the linked FR, the story sentence ("As a ..., I want ..., so that ..."), the priority, and the acceptance criteria.
>
> Example:
> US-X (FR-9): As a customer, I want to pay a bill from my wallet so that I do not have to queue.
> - Given my balance is 500 EGP and the bill is 350 EGP plus a 2.50 EGP fee, When I pay, Then the payment completes and my balance drops by 352.50 EGP.

**AI response**

AI produced 7 stories (US-7 to US-13): ledger entries for every balance change, balances computed from the ledger, adding and editing billers, disabling billers, the biller list with required fields, the bill inquiry, and the fee rules in the inquiry. The arithmetic was correct (for example 350.00 + 2.50 = 352.50 EGP and 500 + 300 - 352.50 = 447.50 EGP).

**Verdict**

Fixed: [US-9 criterion 3 said "only the new integration and configuration are needed, and no existing module changes". That describes code structure, which an administrator cannot observe, and it belongs to the modifiability requirement (hard case 8). I replaced it with a criterion that a newly added biller appears in the customers' biller list.] The other stories were accepted after I checked the arithmetic. I also noticed that US-13 was linked only to FR-8 (see the next entry).

### 8. User stories — US-13 FR link

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst.
> Context: This is the PayLink requirements pack. The full brief is in this conversation. You wrote user story US-13 earlier and linked it only to FR-8.
> Task: Fix the FR link of US-13 only.
> Constraints:
> - The fee rules (fixed fee, 1.5% with a minimum of 1 EGP, promotion period) belong to FR-16 in the brief, not only FR-8.
> - Link US-13 to both FR-8 and FR-16.
> - Do not change the story sentence, the priority or the acceptance criteria.
> - Do not change any other story.
> Output format: the US-13 , with the corrected FR link.

**AI response**

AI returned US-13 linked to FR-8 and FR-16, with the same sentence, priority and three criteria, and said that only the FR link had changed.

**Verdict**

Fixed, then accepted: when I checked each story against the brief, the fee rules (fixed, percentage, tiered and promotion) turned out to be FR-16, while US-13 was linked only to FR-8, so FR-16 would have looked uncovered. After the fix I compared the output with the earlier version and only the FR link had changed.

### 9. User stories — internet fee (US-14)

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst.
> Context: This is the PayLink requirements pack. The full brief is in this conversation. Our stories so far cover the fixed fee (electricity and water) in US-12 and the mobile top-up percentage fee and the promotion in US-13. The tiered internet fee is not covered yet. It belongs to FR-16.
> Task: Write one new user story, US-14, for the internet fee rule.
> Constraints:
> - The rule from the brief: internet fee is 2 EGP for a bill amount up to and including 200 EGP, and 4 EGP for an amount above 200 EGP.
> - NetCo has no live inquiry in the brief (daily batch CSV), so do not write the criteria around an inquiry screen. Write them around the fee that PayLink calculates for an internet bill payment.
> - Include a boundary case at exactly 200.00 EGP and a case just above it.
> - Link it to FR-16, with priority Must as in the brief.
> - 2 or 3 acceptance criteria in Given/When/Then.
> - Use only numbers and rules from the brief.
> - Do not change any other story.
> Output format: ID, linked FR, the story sentence, the priority, and the acceptance criteria.

**AI response**

AI wrote US-14 (FR-16, Must) with three criteria: a 150.00 EGP bill has a 2.00 EGP fee, exactly 200.00 EGP has a 2.00 EGP fee, and 200.01 EGP has a 4.00 EGP fee.

**Verdict**

Accepted: I noticed that none of my stories covered the tiered internet fee. I checked the three cases against the brief ("2 EGP up to 200 EGP, 4 EGP above"), including the boundary at exactly 200.00 EGP, which belongs to the lower tier. The criteria do not mention an inquiry screen, because NetCo has no live inquiry.

### 10. User stories — FR-9 to FR-12

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst writing user stories.
>
> Context: This is the PayLink requirements pack. The full brief is in this conversation. The stakeholders are the 9 we finalized.
>
> Task: Turn these functional requirements from the brief into user stories:
> FR-9 A customer can pay a bill from the wallet (Must)
> FR-10 A repeated request with the same idempotency key returns the original result (Must)
> FR-11 A payment follows the life cycle in section 2.5 and no other transitions(Must)
> FR-12 Funds are held before the biller is called and released if the payment fails) (Must)
>
> Constraints:
> - Each requirement becomes 1 to 3 stories if it is large.
> - Every story has 2 or 3 acceptance criteria in Given/When/Then format.
> - Use the exact numbers and rules from the brief (for example 5,000 EGP basic daily limit and 30,000 EGP verified limit).
> - Do not invent features or numbers that are not in the brief.
> - Keep the priority (Must/Should/Could) the same as in the brief.
>
> Output format: for each story: ID (US-1, US-2, ...), the linked FR, the story sentence ("As a ..., I want ..., so that ..."), the priority, and the acceptance criteria.
>
> Example:
> US-X (FR-9): As a customer, I want to pay a bill from my wallet so that I do not have to queue.
> - Given my balance is 500 EGP and the bill is 350 EGP plus a 2.50 EGP fee, When I pay, Then the payment completes and my balance drops by 352.50 EGP.

**AI response**

AI produced 8 stories (US-15 to US-22): paying a bill, being told the outcome, idempotency, the allowed life-cycle path, the Unknown path, refusing transitions outside the life cycle, holding funds before calling the biller, and releasing the hold when a payment fails. The arithmetic was correct (1,000.00 - 352.50 = 647.50 EGP).

**Verdict**

Accepted with a gap: I compared the stories with the life cycle in brief section 2.5 and all the transitions are covered (Initiated to FundsHeld or Rejected, FundsHeld to SentToBiller, SentToBiller to Completed, Failed or Unknown, Unknown to Completed or Failed, Failed to Refunded), and the "Unknown is never refunded automatically" rule appears in US-20 and US-22. But hard case 4 from brief section 2.7 (two payments from the same wallet at the same moment, the balance covers only one) was not covered by any story, so I wrote another prompt for it.

### 11. User stories — hard case 4 (US-23)

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst.
> Context: This is the PayLink requirements pack. The full brief is in this conversation. Our stories so far cover the hold of funds (US-21) but not hard case 4 from section 2.7 of the brief.
> Task: Write one new user story, US-23, for hard case 4: two payments from the same wallet arrive at the same moment and the balance covers only one.
> Constraints:
> - Link it to FR-12 and FR-11, with priority Must.
> - Use these numbers: available balance 400.00 EGP, each payment total 352.50 EGP.
> - One payment must succeed (FundsHeld) and the other must be Rejected because funds are insufficient.
> - Include a criterion that the balance never goes below zero: after the hold, the wallet shows 47.50 EGP available and 352.50 EGP held.
> - 2 or 3 acceptance criteria in Given/When/Then, one When each.
> - Use only rules from the brief. Do not change any other story.
> Output format: ID, linked FRs, the story sentence, the priority, and the acceptance criteria.

**AI response**

AI wrote US-23 (FR-12, FR-11, Must) with three criteria: one of the two payments moves to FundsHeld and the other is Rejected, the wallet shows 47.50 EGP available and 352.50 EGP held, and the rejected payment has no hold and no request to the biller.

**Verdict**

Accepted: I checked the arithmetic (400.00 - 352.50 = 47.50 EGP, and the second payment of 352.50 EGP is larger than the remaining 47.50 EGP, so it must be rejected). Exactly one payment succeeds, and the criteria do not say which one, which is right because the order of two simultaneous requests cannot be known in advance.

### 12. User stories — FR-13, FR-14, FR-15 and FR-17

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst writing user stories.
>
> Context: This is the PayLink requirements pack. The full brief is in this conversation. The stakeholders are the 9 we finalized.
>
> Task: Turn these functional requirements from the brief into user stories:
> FR-13 A payment that times out becomes Unknown and is re-queried by the retry rules (Must)
> FR-14 The system accepts asynchronous callbacks from TopUpNet and ignores duplicates (Must)
> FR-15 The system supports at least 3 billers with different formats (ElectroCo, AquaCo, TopUpNet); NetCo batch is optional (Must)
> FR-17 An agent can pay on behalf of a customer and earns commission (should)
>
> Constraints:
> - Each requirement becomes 1 to 3 stories if it is large.
> - Every story has 2 or 3 acceptance criteria in Given/When/Then format.
> - Use the exact numbers and rules from the brief (for example 5,000 EGP basic daily limit and 30,000 EGP verified limit).
> - Do not invent features or numbers that are not in the brief.
> - Keep the priority (Must/Should/Could) the same as in the brief.
>
> Output format: for each story: ID (US-1, US-2, ...), the linked FR, the story sentence ("As a ..., I want ..., so that ..."), the priority, and the acceptance criteria.
>
> Example:
> US-X (FR-9): As a customer, I want to pay a bill from my wallet so that I do not have to queue.
> - Given my balance is 500 EGP and the bill is 350 EGP plus a 2.50 EGP fee, When I pay, Then the payment completes and my balance drops by 352.50 EGP.

**AI response**

AI produced 8 stories (US-24 to US-31): the Unknown state after the 10-second timeout, the retry rule (3 re-queries after 1, 5 and 15 minutes), accepting the TopUpNet callback, ignoring a duplicate callback (hard case 6), paying through billers with different formats, an AquaCo refusal, an agent paying for a customer, and the agent commission. The numbers followed the brief (retries at 1, 5 and 15 minutes; 40% of a 2.50 EGP fee is 1.00 EGP; 40% of a 1.50 EGP fee is 0.60 EGP).

**Verdict**

Accepted with one weak point: I checked the commission arithmetic and the retry timing against brief section 2.6, and the priorities (FR-17 is Should, the others Must). But when I compared each story with the sentence of its FR, US-28 and US-29 were linked to FR-15 ("supports at least 3 billers with different formats") although US-28 was about the customer's convenience and US-29 was about releasing the hold and sending the SMS reason. I wrote another prompt to fix those links.

### 13. User stories — FR-15 links (US-28, US-29)

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst.
> Context: This is the PayLink requirements pack. The full brief is in this conversation. FR-15 says the system supports at least 3 billers with different formats (ElectroCo, AquaCo, TopUpNet). You wrote US-28 and US-29 earlier.
> Task: Fix the link between these stories and FR-15.
> Constraints:
> - US-28: rewrite only the story sentence so that it is about supporting billers with different formats. Use "As PayLink management". Keep the priority and the three criteria unchanged.
> - US-29: change the linked FRs to FR-12 and FR-22, because it is about releasing the hold and sending the SMS reason. Do not change its sentence or criteria.
> - Do not change any other story.
> Output format:  US-28 and US-29 only.

**AI response**

AI rewrote the US-28 sentence so that it is about the system supporting billers with different formats (as PayLink management), changed the links of US-29 to FR-12 and FR-22, and said that nothing else changed in either story.

**Verdict**

Accepted: I felt that these two stories did not translate their FR well, and the check was whether the criteria would fail if the FR's sentence were broken. For US-28 the criteria about AquaCo (3 seconds, not Unknown) and TopUpNet (accepted, not Completed until the callback) do show different formats. US-29 belongs to the hold release and the SMS reason, so FR-12 and FR-22 are the right links. I compared the output with the previous version and only the US-28 sentence and the US-29 links had changed.

### 14. User stories — FR-18 to FR-21

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst writing user stories.
>
> Context: This is the PayLink requirements pack. The full brief is in this conversation. The stakeholders are the 9 we finalized.
>
> Task: Turn these functional requirements from the brief into user stories:
> FR-18 Payments above the single-payment limit or the daily limit are rejected with a clear reason (Must)
> FR-19 More than 5 payments in 60 seconds blocks the account for 10 minutes (Should)
> FR-20 A support employee can search a payment by reference and see its full history (Must)
> FR-21 A support employee can block and unblock an account(simulated card or agent cash) (Should)
>
> Constraints:
> - Each requirement becomes 1 to 3 stories if it is large.
> - Every story has 2 or 3 acceptance criteria in Given/When/Then format.
> - Use the exact numbers and rules from the brief (for example 5,000 EGP basic daily limit and 30,000 EGP verified limit).
> - Do not invent features or numbers that are not in the brief.
> - Keep the priority (Must/Should/Could) the same as in the brief.
>
> Output format: for each story: ID (US-1, US-2, ...), the linked FR, the story sentence ("As a ..., I want ..., so that ..."), the priority, and the acceptance criteria.
>
> Example:
> US-X (FR-9): As a customer, I want to pay a bill from my wallet so that I do not have to queue.
> - Given my balance is 500 EGP and the bill is 350 EGP plus a 2.50 EGP fee, When I pay, Then the payment completes and my balance drops by 352.50 EGP.

**AI response**

AI produced 8 stories (US-32 to US-39): the single-payment range (5 to 10,000 EGP, with boundary cases at 10,000.00, 10,000.01 and 4.99), the daily limit for basic and verified accounts, the velocity rule (more than 5 payments in 60 seconds blocks the account for 10 minutes), the 10-minute block and its end, searching a payment by reference, the payment history, and blocking and unblocking an account. The arithmetic was correct (for example 4,000 + 1,500 = 5,500 EGP is above 5,000 EGP; 29,000 + 1,500 = 30,500 EGP is above 30,000 EGP). The AI ignored the stray text "(simulated card or agent cash)" that I pasted by mistake into FR-21 and wrote the stories for blocking and unblocking only.

**Verdict**

Fixed: I checked the numbers against brief sections 2.6 and 3.2 and they were right, and the priorities matched (FR-19 and FR-21 are Should). But US-34 criterion 2 contradicted itself: "the account has made exactly 5 payments" and "the 5th payment is processed" cannot both be true, because the 5th payment would already have been made. The test it describes would not show that the rule blocks only MORE than 5 payments. I wrote another prompt to fix it.

### 15. User stories — US-34 criterion 2

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst.
> Context: This is the PayLink requirements pack. The full brief is in this conversation. You wrote user story US-34 earlier.
> Task: Rewrite acceptance criteria 2  of US-34 only.
> Constraints:
> - Criterion 2 is contradictory: "has made exactly 5 payments" and "the 5th payment is processed" cannot both be true. Rewrite it so the account has made 4 payments in the last 60 seconds and the 5th payment is not blocked, because the rule blocks only MORE than 5.
>
> * Do not change criterion 1, the story sentence, or any other story.
>
> Output format: us 34

**AI response**

AI rewrote criterion 2: an account that has made 4 payments in the last 60 seconds makes a 5th payment and is not blocked, because the rule blocks only more than 5 payments in 60 seconds. It returned the whole of US-34 and said that only the second criterion changed.

**Verdict**

Accepted: the contradiction is gone (4 earlier payments, so the 5th is the one being processed) and the criterion now matches "more than 5 payments in 60 seconds" in FR-19. I compared the output with the previous version: criterion 1 and the story sentence are unchanged.

### 16. User stories — FR-22 to FR-25

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst writing user stories.
>
> Context: This is the PayLink requirements pack. The full brief is in this conversation. The stakeholders are the 9 we finalized.
>
> Task: Turn these functional requirements from the brief into user stories:
> FR-22 FR-22 A customer receives an SMS and a push message on completion and on failure (Must)
> FR-23 Failed notifications are retried 3 times then marked undelivered (Should)
> FR-24 An admin can edit fee and limit values without redeploying (Should)
> FR-25 Every money movement and admin action is written to an audit log (Must)
>
> Constraints:
> - Each requirement becomes 1 to 3 stories if it is large.
> - Every story has 2 or 3 acceptance criteria in Given/When/Then format.
> - Use the exact numbers and rules from the brief (for example 5,000 EGP basic daily limit and 30,000 EGP verified limit).
> - Do not invent features or numbers that are not in the brief.
> - Keep the priority (Must/Should/Could) the same as in the brief.
>
> Output format: for each story: ID (US-1, US-2, ...), the linked FR, the story sentence ("As a ..., I want ..., so that ..."), the priority, and the acceptance criteria.
>
> Example:
> US-X (FR-9): As a customer, I want to pay a bill from my wallet so that I do not have to queue.
> - Given my balance is 500 EGP and the bill is 350 EGP plus a 2.50 EGP fee, When I pay, Then the payment completes and my balance drops by 352.50 EGP.

**AI response**

AI produced 8 stories (US-40 to US-47): SMS and push on completion, SMS and push on failure, retrying a failed notification, marking a notification undelivered after 3 retries, editing fee values and limit values without redeploying, an audit record for every money movement, and an audit record for every admin action. It covered hard case 5 (the payment stays Completed when the SMS fails) and kept the priorities of the brief (FR-22 and FR-25 Must, FR-23 and FR-24 Should).

**Verdict**

Accepted: I checked the priorities and the numbers against the brief (retry 3 times, the 2.50 EGP fee, the 5,000, 10,000 and 30,000 EGP limits, the 40% commission) and each FR has at least one story.

### 17. User stories — FR-26 and FR-28

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst writing user stories.
>
> Context: This is the PayLink requirements pack. The full brief is in this conversation. The stakeholders are the 9 we finalized.
>
> Task: Turn these functional requirements from the brief into user stories:
> FR-26 The system produces a daily reconciliation report from a settlement file (Should)
>
> FR-28 An admin can view daily totals: payments, fees earned, commissions paid, failures per biller (could)
>
> Constraints:
> - Each requirement becomes 1 to 3 stories if it is large.
> - Every story has 2 or 3 acceptance criteria in Given/When/Then format.
> - Use the exact numbers and rules from the brief (for example 5,000 EGP basic daily limit and 30,000 EGP verified limit).
> - Do not invent features or numbers that are not in the brief.
> - Keep the priority (Must/Should/Could) the same as in the brief.
>
> Output format: for each story: ID (US-1, US-2, ...), the linked FR, the story sentence ("As a ..., I want ..., so that ..."), the priority, and the acceptance criteria.
>
> Example:
> US-X (FR-9): As a customer, I want to pay a bill from my wallet so that I do not have to queue.
> - Given my balance is 500 EGP and the bill is 350 EGP plus a 2.50 EGP fee, When I pay, Then the payment completes and my balance drops by 352.50 EGP.

**AI response**

AI produced 4 stories (US-48 to US-51): the reconciliation report, settling an Unknown payment with the reconciliation result, the daily totals (payments, fees earned, commissions paid), and the failures per biller. Hard case 7 (the settlement file lists a payment that PayLink has as Failed, and the difference is flagged for support) is covered in US-48. The numbers were correct (3 payments x 2.50 EGP = 7.50 EGP; 40% of 2.50 EGP = 1.00 EGP).

**Verdict**

Accepted: I left FR-27 (refund of a completed payment, Could) out of this prompt on purpose and deferred it, because Completed is a final state in brief section 2.5 and the brief does not say how a refund of a completed payment fits the life cycle. I recorded this as a decision. I checked the arithmetic and the priorities (FR-26 Should, FR-28 Could).

### 18. Non-functional requirements

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a software quality analyst.
>
> Context: This is the PayLink requirements pack. The full brief is in this conversation, including the quality targets table in section 3.4. Our user stories so far are US-1 to US-51.
>
> Task: Write the 6 non-functional requirements from that table (Correctness, Performance, Resilience, Modifiability, Auditability, Testability) as measurable requirements.
>
> Constraints:
> - Keep the numbers exactly as in the brief: zero double charges and zero negative balances; 100 payments per second sustained for 1 minute against the mock billers; 100% of money movements have an audit record with who, when and why; at least 70% line coverage on domain logic, measured in CI.
> - Do not invent any other number (for example response times).
> - For each one, say HOW it will be measured: which test, report or pipeline step.
> - Link each one to the related hard cases from section 2.7 and to related user stories from our list, only where the link is real.
> - Give each an ID (NFR-1 to NFR-6).
> - Priority: Must for all except Performance, which is Should.
>
> Output format: a table with columns: ID, Quality, Requirement, How to measure, Related hard cases and stories, Priority.

**AI response**

AI produced the 6 requirements (NFR-1 to NFR-6) with the numbers of the brief and a measurement method for each, linked to hard cases and user stories. It also listed points to decide: the number of parallel requests in the tests, how strict "sustained" is for the load test, which packages count as domain logic, and what "why" means for an automatic money movement.

**Verdict**

Fixed: I compared every number with brief section 3.4 and they matched, and the hard-case links are right (for example hard cases 1, 4 and 6 for correctness, hard case 8 for modifiability). But NFR-2 only said the report would show the payments completed in each second. It had no pass condition, so a tester could not say whether the test passed or failed, and "completed" ignored payments that end as Failed or Rejected. I wrote a second prompt to fix it.

### 19. Non-functional requirements — NFR-2 pass condition

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a software quality analyst.
> Context: This is the PayLink requirements pack. You wrote NFR-2 earlier.
> Task: Rewrite the "How to measure" cell of NFR-2 only.
> Constraints:
> - State a clear pass condition: the test passes if at least 100 payments are processed in every one of the 60 seconds.
> - Say what "processed" means (for example, the payment reached a state such as Completed or Failed) and do not invent new numbers.
> - Do not change any other NFR.
> Output format: the nfr table after this modification .

**AI response**

AI returned the whole NFR table with only the "How to measure" cell of NFR-2 changed: a payment counts as processed when it reaches Completed, Failed or Rejected (not while SentToBiller or Unknown), and the test passes only if at least 100 payments are processed in every one of the 60 seconds.

**Verdict**

Accepted: the pass condition is clear and the numbers (100 payments, 60 seconds) come from the brief. I compared the table with the previous one and the other five rows are unchanged.

### 20. Priorities table

2026-11-23 · Claude (model not recorded)

**Prompt**

> Role: You are a senior business analyst.
> Context: This is the PayLink requirements pack. The full brief is in this conversation, including the functional requirements table FR-1 to FR-28 with their priorities. Our user stories are US-1 to US-51, each with a linked FR and a priority.
> Task: Build a priorities table.
> Constraints:
> - One row per FR from FR-1 to FR-28.
> - Columns: FR ID, Priority from the brief (Must/Should/Could), the user stories that cover it, and Covered (Yes or No).
> - FR-27 is deliberately not covered (we deferred it). Write "No - deferred (Could)" for it.
> - Flag any Must FR that has no story.
> - Use only the priorities in the brief. Do not change any.
> - Then add one line with the count of FRs per priority.
> Output format: a table, then the count line.

**AI response**

AI returned a 28-row table (FR-1 to FR-28) with the priorities of the brief and the stories for each FR. FR-27 was marked "No - deferred (Could)" and every other FR was marked covered.

**Verdict**

Fixed: I checked the priorities against brief section 3.2 and they all matched, and every Must FR has a story. But the AI did not write the count line I asked for (it is 19 Must, 7 Should and 2 Could), so I counted it myself. The FR-27 cell also mentioned stories that I removed, and the FR-28 cell still used the numbers US-52 and US-53, so I changed them by hand to "None (deferred)" and US-50, US-51.

## Member 2 · Domain & Data Design

### 1. Domain modeling

2026-11-23 · ChatGPT (model not recorded)

**Prompt**

> Context/Role: Act as a software engineer specializing in domain modeling. Task: identify the PayLink conceptual classes and then their associations and multiplicities using Member 1’s Requirements Pack. Constraints: ledger-based wallet accounting, exact Decimal money values, no database-only or infrastructure classes, include Hold, Payment, LedgerEntry, Biller, FeeRule, Agent and auditing; mark assumptions. Expected Output: class candidate list, responsibilities, multiplicities and PlantUML class source. [Reconstructed from the stage prompts; exact initial text not fully recoverable.]

**AI response**

AI identified 21 domain classes, then connected customer/account/wallet, payments, holds, status history, billers, commissions, fees, audit and reconciliation. Generated a full PlantUML domain model.

**Verdict**

Fixed: reviewed derivation of wallet balances, ledger audit rules, and cardinalities; unresolved assumptions identified rather than treated as requirements.

### 2. Domain UML refinement

2026-11-23 · ChatGPT (model not recorded) + PlantUML Online

**Prompt**

> Review and refine the previously generated PayLink UML Domain Class Diagram. The PlantUML code renders successfully, but the resulting diagram is too large and difficult to read. Preserve all 21 domain classes, important attributes, methods, justified relationships, multiplicities and two compositions. Move lengthy notes out of the diagram, keep financial invariants, reduce enumeration clutter, and improve layout without altering business rules. Return full valid PlantUML and assumptions. [Stage prompt content reconstructed from the documented refinement exchange.]

**AI response**

AI reduced the presentation to five domain packages, four expanded enumerations and four financial invariant notes, while retaining the 21 classes and 29 relationships.

**Verdict**

Fixed: AI twice produced unsupported 'subtitle' lines (PlantUML syntax error). Removed subtitle, used a valid multiline title, corrected formatting and explicitly set dark text colors after nearly unreadable rendering.

### 3. ER diagram

2026-11-24 · ChatGPT (model not recorded) + PlantUML Online

**Prompt**

> Act as a database designer specializing in relational database modeling.
> **Context:**
> We are developing PayLink, an Egyptian digital-wallet and bill-payment backend. We have already created a UML Domain Class Diagram.
> **Task:**
> Generate a complete Entity-Relationship Diagram (ERD) for PayLink using PlantUML Crow's Foot notation.
> **Input:**
> Use the attached PayLink Requirements Pack, the original project brief, and our existing Domain Class Diagram.
> **Constraints:**
> 1. Create at least 10 relational database tables.
> 2. Include customers, accounts, agents, wallets, ledger entries, top-ups, billers, biller services, payments, holds, fee rules, promotions, commissions, payment status history, notifications, audit logs, and reconciliation records where justified.
> 3. Identify primary keys (PK) and foreign keys (FK).
> 4. Show relationships with accurate cardinalities and optionality.
> 5. Use `DECIMAL(18,2)` for all EGP money amounts; never FLOAT, DOUBLE, or REAL.
> 6. Use exact decimal types for percentages and commission rates.
> 7. Represent Available and Held balances through ledger entries, not independently updated wallet balance columns.
> 8. Enforce unique idempotency keys to prevent duplicate payments.
> 9. Preserve payment history and immutable financial ledger records.
> 10. Include suitable UNIQUE, NOT NULL, CHECK, and referential-integrity constraints.
> 11. Ensure agent commissions are linked to qualifying payments.
> 12. Ensure audit records can represent both financial movements and administrative actions.
> 13. Do not automatically create one table per domain class; add tables only where persistence is justified.
> 14. Do not invent functionality beyond the requirements.
> 15. Keep the diagram readable by grouping related tables.
> 16. Clearly identify assumptions where the requirements do not specify a cardinality or implementation detail.
> **Expected Output:**
> 1. Provide a short table listing each proposed database table and its purpose.
> 2. Generate a complete, valid PlantUML ER diagram using Crow's Foot relationships.
> 3. Use only PlantUML-supported syntax.
> 4. Begin with `@startuml` and end with `@enduml`.
> 5. Do not use the `subtitle` command.
> 6. List important database constraints separately.
> 7. Identify unresolved assumptions and map the major tables to their related FR IDs.
> Ensure the PlantUML code is ready to paste directly into the online editor.

**AI response**

AI proposed 25 tables in seven groups and generated Crow's Foot PlantUML. Design covers signed available/held ledger postings, unique payment idempotency, commissions, audit, notifications and reconciliation.

**Verdict**

Fixed: accounts lacked policy_id FK despite the accounts-to-policy relationship. Reviewed the ledger_entries–audit_logs cardinality and text colors. Kept implementation-level integrity checks separate from the logical ERD.

### 4. Use-case diagram

2026-11-24 · ChatGPT (model not recorded) + PlantUML Online

**Prompt**

> **Context / Role**
> Act as a software engineer specializing in UML Use-Case Diagrams.
> We are developing PayLink, an Egyptian digital wallet and bill-payment backend.
> **Task**
> Generate a complete UML Use-Case Diagram using PlantUML, based on Member 1's Requirements Pack.
> **Input**
> Use:
> 1. The original PayLink project brief.
> 2. Member 1's Requirements Pack containing 51 user stories.
> 3. The existing Domain Class Diagram and ER Diagram for naming consistency.
> **Constraints**
> 1. Identify actors from the stakeholders and user stories, distinguishing human actors from external systems.
> 2. Use a clearly labeled PayLink system boundary.
> 3. Include the important functional requirements FR-1 through FR-26 and FR-28 where applicable.
> 4. FR-27 is optional and has no corresponding final user story; do not include it unless justified.
> 5. Use `<<include>>` only for required, reusable use-case behavior.
> 6. Use `<<extend>>` only for genuinely optional or conditional behavior.
> 7. Ensure UML include and extend arrows point in the correct directions.
> 8. Do not model individual payment states as separate user cases.
> 9. Do not create separate use cases for every technical operation or database action.
> 10. Keep the diagram at the user-goal level rather than reproducing all 51 stories as separate use cases.
> 11. Preserve clear associations between each actor and their relevant use cases.
> 12. Avoid invented functionality.
> 13. If a use case is internal automated behavior, ensure it is connected appropriately rather than inventing an actor for the PayLink system itself.
> 14. Keep the PlantUML diagram readable by grouping related use cases.
> 15. Do not use the unsupported `subtitle` command.
> 16. Use explicit dark font colors on a light background to ensure readability.
> **Expected Output**
> 1. First, return a table: Actor | Use Cases | Related FR IDs.
> 2. Then generate a complete PlantUML Use-Case Diagram, beginning with `@startuml` and ending with `@enduml`.
> 3. Use valid PlantUML syntax compatible with the online editor.
> 4. Add a short verification table mapping FR IDs to use cases.
> 5. Identify missing requirements, assumptions, and questionable include/extend relationships.
> Do not include lengthy explanatory notes inside the diagram.

**AI response**

AI generated actors Customer, Agent, Administrator, Support, Finance, External Biller System and Notification Provider. Diagram included register/top-up/inquiry/payment, callback, requery, notification, administration, ledger and reconciliation.

**Verdict**

Fixed: made the notification-retry extension condition explicit, added Finance participation in reconciliation, and clarified asynchronous notifications. Original AI report incorrectly counted 30 use cases; source contained 32.

### 5. Money convention

2026-11-24 · ChatGPT (GPT-6)

**Prompt**

> Final task — Money/Decimal Convention. Document the monetary standards consistently across the PayLink Domain Class Diagram and ERD: exact decimal types, EGP precision, rounding, commission calculation, signed immutable ledger postings, and derived wallet balances. [Instruction as recorded in the design conversation, not a claim of verbatim initial input.]

**AI response**

Created money-decimal-convention.md: application Decimal/BigDecimal, SQL DECIMAL(18,2) for EGP, DECIMAL(9,6) for rates, no floating-point money, and proposed ROUND_HALF_UP with two-decimal fee/commission rounding.

**Verdict**

Fixed: separated open approvals (rounding point; ledger posting conventions) from Q5 and Q8, which user identified as already decided in requirements.md §6. Their approval status should be confirmed against the requirements decision column.

### 6. Prompt-log verification

2026-11-24 · ChatGPT (GPT-6) + Google Docs

**Prompt**

> Check this document structure and add my input there; you had all the prompts and output.

**AI response**

Inspected the existing seven-column prompt-log template and added Person 2 design interactions without changing Student A's example entry or existing instructions.

**Verdict**

Accepted with qualification: exact original prompts were preserved where available and reconstructed wording was explicitly labeled; AI tool model identifiers not recorded in earlier prompts remain marked as such.
Reminders from the brief
At least 2 entries must show a wrong first answer that you improved by refining the prompt.
Name the AI tool in the commit message whenever AI wrote more than half of a change.
Never paste passwords, real personal data, or another team's code into an AI tool.

## Member 3 · Flow & Architecture Design

### 1. Scoping my role

2026-11-25 · Claude (model not recorded)

**Prompt**

> "Now I am Person 3. What should I do and how?"

**AI response**

AI listed the four deliverables: pay-a-bill sequence, refund sequence, payment state diagram and a hexagonal architecture sketch. It advised agreeing the ledger posting convention with Person 2 and reusing class names from the domain class diagram.

**Verdict**

Accepted. The ledger posting convention is still open with Person 2, so the Completed postings in the pay diagram stay generic (settleHold).

### 2. First draft: sequences + state diagram

2026-11-25 · Claude (model not recorded) + PlantUML Online

**Prompt**

> Act as a software architect who writes UML diagrams in PlantUML.
> Context: PayLink is a bill-payment and wallet backend. Section 2.2 of the project brief lists the steps of paying a bill. Section 2.5 gives the payment life cycle as a table of transitions. Use the class and method names from our domain class diagram (Payment.transitionTo, WalletService.holdFunds, releaseHold, and the PaymentStatus enum).
> Task: Produce three PlantUML files: (1) a sequence diagram "pay a bill", (2) a sequence diagram "refund a failed payment", (3) a state diagram of the payment life cycle.

**AI response**

AI produced three PlantUML files: pay-a-bill sequence, refund sequence and payment state diagram. The first draft also contained extras: a TopUpNet asynchronous branch, a RetryScheduler participant, many explanatory notes, an "already final state" branch in the refund diagram and state descriptions.

**Verdict**

Fixed: the first draft was over-built for what the brief grades. Trimmed to the required flows (pay diagram about 120 → 77 lines, refund about 66 → 41 lines). The 8 state names (Initiated, FundsHeld, SentToBiller, Completed, Failed, Unknown, Rejected, Refunded) were checked against the PaymentStatus enum in the domain class diagram and match.

### 3. Pay diagram missing steps 1–3 (wrong first answer)

2026-11-25 · Claude (model not recorded)

**Prompt**

> Act as a software architect who writes UML sequence diagrams in PlantUML.
> Context: PayLink bill-payment backend. Brief section 2.2 lists 9 steps of paying a bill. Use the participant and method names from our domain class diagram.
> Task: Draw the "pay a bill" sequence diagram.

**AI response**

The trimmed pay diagram started at POST /payments. When asked, AI admitted that steps 1–3 of brief section 2.2 (login and limits, bill inquiry, fee and total) were missing, and that audit records were drawn only in the refund diagram. It rebuilt the diagram with AccountService, BillInquiryService and FeeService, a BillInquiry saved before payment, and audit records on hold, final charge and commission.

**Verdict**

Fixed: the AI itself removed these steps while trimming "extras", which was wrong because the brief asks for the "pay a bill" sequence "(steps in 2.2)". The answer to my first check was incomplete until I asked a second time. The diagram now has two labelled sections (Steps 1–3 and Steps 4–8). Step 9 (nightly reconciliation) is intentionally outside this diagram.

### 4. Architecture sketch unreadable (wrong first answer)

2026-11-25 · Claude (model not recorded) + PlantUML Online

**Prompt**

> Act as a software architect.
> Task: PlantUML component diagram of a hexagonal modular monolith for PayLink, readable in plantuml.com.

**AI response**

AI generated a 115-line hexagonal component diagram with port interfaces drawn as separate nodes, seven arrows to the database and floating notes. In PlantUML Online the port names overlapped at the bottom, about 35 arrows crossed each other and the notes landed in random places. AI could not render PlantUML in its own environment, so these problems only appeared when I rendered it. The second version (81 lines) put the port names inside the component labels, used one arrow from the core to the database, moved notes into a legend and added arrow direction hints.

**Verdict**

Fixed: first version rejected as unreadable. The second version needs to be re-rendered and confirmed before the phase-1 tag.

### 5. Cross-review of teammates' artifacts

2026-11-25 · Claude (model not recorded)

**Prompt**

> Uploaded the requirements pack, ER diagram, money convention, domain class diagram and use-case diagram, asking whether each matches what Person 1 and Person 2 are supposed to deliver.

**AI response**

AI confirmed coverage of the brief and listed inconsistencies. Examples: the Decision column in requirements §6 was empty, NFR3 and NFR4 had no numbers, a wallet could belong to both an account and an agent in the class and ER diagrams, the audit-to-ledger multiplicity differed between class diagram and ER, reconciliation differed between class diagram and ER, and there was no system wallet for fee income.

**Verdict**

Accepted with qualification: these are review suggestions only. I checked them against the files, and the owners of each artifact decide whether to change them.

## Member 1 · DevOps & Accounts

### 1. Accounts, agents and wallets (Phase 2)

2026-12-09 · Claude (model not recorded)

**Prompt**

> Context: PayLink Phase 2, Person 1 scope (Accounts, Wallet, Ledger, Audit). The repo already has FastAPI, Alembic and an AuditService. Task: implement the Accounts & Wallet stage following docs/contracts.md and the ER diagram.
> Constraints: Python + FastAPI + PostgreSQL; SQLAlchemy models and an Alembic migration; every admin action audited; no balance column on wallets (balances come from the ledger in the next stage).
> Output: code, tests, and the steps to run them with Docker.

**AI response**

AI added the tables customers, accounts, agents and wallets, a service layer, the endpoints register, verify, get, block, unblock and create-agent, an Alembic migration, 22 tests, and a Dockerfile change so migrations run at start-up. It tested the migration and the API against a real PostgreSQL before delivering.

**Verdict**

Accepted with qualification. I ran pytest, ruff and docker compose on my machine and registered an account through the API. I checked the audit_logs table myself: the register action was recorded. Three decisions need team approval: (1) accounts.policy_id has no foreign key until Person 3 creates payment_limit_policies; (2) AuditService.log got a commit=False option so the audit record and the business change are saved in one transaction; (3) the phone number format is an assumption (10–15 digits, optional +). Noticed for the next stage: audit_logs uses an integer id and has no link to ledger_entries, which differs from the ER diagram.

### 2. Ledger, top-up and holds (Phase 2)

2026-12-09 · Claude (model not recorded)

**Prompt**

> Context: PayLink Phase 2, Person 1 scope, stage 3 (Ledger and Holds). Accounts, wallets and AuditService already exist; wallets have no balance column.
> Task: implement top-up (card simulated, cash via agent), balance, history, hold, release, charge and refund following docs/contracts.md and the ER diagram.
> Constraints: Python + FastAPI + PostgreSQL; balances are SUM of append-only ledger entries; two simultaneous holds must never overspend (hard case #4); every ledger entry audited in the same transaction; no real card data.
> Output: code, Alembic migration, tests including a concurrency test on a real PostgreSQL.

**AI response**

AI added the tables top_ups, ledger_entries and holds, a LedgerService, three endpoints (top-up, balance, history), a migration with a database trigger that blocks UPDATE and DELETE on ledger entries, and tests. Holds lock the wallet row with SELECT ... FOR UPDATE. It ran the concurrency tests with 10 parallel threads on a real PostgreSQL and added a PostgreSQL service to the CI job.

**Verdict**

Verified locally: pytest and ruff pass, and docker compose runs the migration. In Swagger, three card top-ups (250.50, 255.50, 350.50) gave a balance of 856.50, which matches the sum of the ledger entries. A declined card (tok_declined) returns 402 and leaves the balance unchanged. The concurrency tests pass on a real PostgreSQL. Reviewed and merged. Design decisions approved: (1) holds.wallet_id is an extra column not in the ER diagram; (2) payment_id has no foreign key until the payments table exists; (3) one audit record per ledger entry; (4) repeating release or charge on a hold already in that state is a no-op; (5) commission entries are not part of this stage.

### 3. Refund requests: customer asks, support approves (Phase 2)
Accepted with review. I ran pytest, ruff and docker compose, and tried the four endpoints in Swagger: approve twice did not refund twice, reject did not move money. The AI changed LedgerService.refund, so I re-ran the old ledger tests to check nothing broke. Known limit: requested_by and decided_by are free text because there is no authentication yet.

2026-12-10 · Claude (model not recorded)

**Prompt**

> Context: PayLink Phase 2, Person 1 scope, stage 4. LedgerService already has top-up, hold, release, charge and a service-level refund(). FR-27: a customer can request a refund of a completed payment and support approves it.
> Task: add a refund request workflow (request, approve, reject, list) on top of the existing ledger.
> Constraints: TDD (failing tests first); money moves only on approval; approving twice must not refund twice; total of refunds plus pending requests must never exceed the charged amount; the ledger entry and the status change are saved in one transaction; every step audited; Decimal only.
> Output: tests, service, endpoints, Alembic migration.

**AI response**

AI added a refund_requests table and migration, a RefundRequestService (request, approve, reject, list), four endpoints under /api, and 14 tests. It split LedgerService.refund into a no-commit core (refund_in_transaction) so approval can write the REFUND entry and flip the request status in one transaction.

**Verdict**

Accepted with review. I ran pytest (119 passed), ruff and docker compose, and tried the catalog endpoints in Swagger: the three seeded billers are listed, a disabled biller disappears from the customer list, and admin actions appear in audit_logs. Decisions needing team approval: (1) PUT on a biller can re-enable it through the optional status field; (2) field types are TEXT, NUMBER, PHONE; (3) service limits must stay inside 5 - 10,000 EGP, read from configuration; (4) the TopUpNet seed limit of 1,000 EGP is an assumption; (5) no endpoint adds a field to an existing service; (6) admin endpoints have no authentication, actor_id is free text.
### 4. Biller Catalog (Phase 2)

2026-12-12 · Claude (model not recorded)

**Prompt**

> Context: PayLink Phase 2, Person 1 scope, stage 5. Accounts, ledger, refunds and AuditService exist. docs/contracts.md and the ER diagram already define billers, biller_services, service_input_fields and the endpoints.
> Task: build the Biller Catalog: admin add/edit/disable billers and services (FR-6), customers list billers, services and input fields (FR-7).
> Constraints: TDD (failing tests first); follow the contract paths and ER columns; Decimal limits inside the 5 - 10,000 EGP system range read from configuration; disable instead of delete; every admin action audited in the same transaction; no changes to other modules.
> Output: tests, models, service, router, Alembic migration, seed for ElectroCo/AquaCo/TopUpNet.

**AI response**

AI added the app/catalog package (3 models, CatalogService, 9 endpoints), 25 tests written first, a schema migration and a separate seed migration. It also added get_active_service and validate_amount for Payment Processing.

**Verdict**

(fill in after running pytest, ruff and docker compose on your machine, and trying the endpoints in Swagger)

### 5. Audit log: link to the ledger, search, coverage check (Phase 2)

2026-12-12 · Claude (model not recorded)

**Prompt**

> Context: PayLink Phase 2, Person 1 scope, stage 6. AuditService exists and every module already writes to it. Stage 1 noticed that audit_logs has no link to ledger_entries and differs from the ER diagram. NFR-5 requires an automated check that every ledger entry has an audit record.
> Task: decide whether to change the table or the diagram, then build the support search (FR-20), the coverage check (NFR-5) and the proof that every money movement and admin action is audited (FR-25).
> Constraints: TDD (failing tests first); existing audit rows must keep working; audit records must not be editable; no changes to other people's modules; Decimal and UUID conventions as before.
> Output: tests, service, endpoints, Alembic migration, updated ER diagram and contracts.

**AI response**

AI read the ER diagram, NFR-5 and the ledger code and chose to change BOTH: the table gets a nullable unique ledger_entry_id foreign key (so the NFR-5 check is a simple database query and cannot be broken by a typo in entity_id), and the diagram is updated for the other differences (integer id, text entity ids, metadata instead of old/new values). It also made the log append-only, added GET /api/audit-logs with filters and pagination, GET /api/audit-logs/{id} and GET /api/audit-logs/ledger-coverage, and a test that walks through every audited flow of Person 1. The migration links the old rows and was tested on a real PostgreSQL.

**Verdict**

Accepted with review. I ran pytest (142 passed), ruff and docker compose from a clean volume. In Swagger I registered an account, topped up its wallet, and checked that GET /api/audit-logs/ledger-coverage returns 100.00 and that GET /api/audit-logs?action=ledger.top_up returns the record. Directly in PostgreSQL, an UPDATE on audit_logs is refused by the trigger. Decision: the audit_logs table got a nullable unique ledger_entry_id (needed for the NFR-5 check) and the ER diagram was updated for the other differences (integer id, text entity ids, metadata instead of old/new values). Needs team approval: (1) audit records are append-only, so a wrong record can only be corrected by adding a new one; (2) actor_id is still free text, with "System" for automatic movements.

Accepted with review. I ran pytest on a real PostgreSQL 16 in a separate Docker container (port 55432). Before the fix: 1 failed, 152 passed; the failing test was test_simultaneous_refund_requests_never_exceed_the_charge, where 3 refund requests of 30.00 were accepted for a payment charged 60.00 (pending total 90.00). After the lock was added to RefundRequestService.request(): 153 passed, and ruff passed. The three commits (failing test, fix, docs) show the TDD order. The AI also removed the wallet lock from hold() on purpose in its own check, and 3 concurrency tests failed, so the tests really detect the bug. I did not change the AI's design: the wallet lock in hold() from stage 3 was already correct, and the only real bug was the missing lock on refund requests. Lesson for the report: the bug was found by a test that ran the operation in parallel, not by reading the code. Limit: the tests use threads against one PostgreSQL; they do not prove behaviour with several application servers, but the locks are in the database, so the rule still holds there.
2026-12-12 · Claude (model not recorded)

**Prompt**

> Context: PayLink Phase 2, Person 1 scope, stage 7. LedgerService.hold() already locks the wallet row and three basic concurrency tests exist from stage 3. Brief 2.7 hard case 4: two payments from the same wallet arrive at the same moment and the balance covers only one; one succeeds, the other is Rejected, the balance never goes negative.
> Task: prove hard case 4 and find any other place where two simultaneous requests can spend or over-refund the same money.
> Constraints: TDD (failing tests first); real PostgreSQL, one session per thread, threads released together by a barrier; after every scenario check no negative balance, no double charge and 100% audit coverage (NFR-1, NFR-5); fix only what a failing test shows; no changes to other people's modules.
> Output: tests, the smallest fix, a concurrency section in docs/contracts.md.

**AI response**

AI added 8 tests in tests/test_hard_case_4_concurrency.py: two payments of 80.00 on a balance of 100.00 (15 rounds), many wallets in parallel, top-ups and holds mixed, release against charge, simultaneous full refunds, simultaneous refund requests, simultaneous approvals, and a shared invariant check. One test failed on the first run: 5 refund requests of 30.00 were all accepted for a payment charged 60.00, because RefundRequestService.request() read the refunded and pending totals without a lock. Fix: charged_hold(payment_id, lock=True) locks the hold row, and request() uses it. The other 7 tests passed without any code change, which confirms that the stage 3 design (wallet lock in hold, hold lock in release, charge and refund) already covers hard case 4.

**Verdict**

(fill in after running pytest with TEST_DATABASE_URL, ruff and docker compose on your machine) Check done by the AI in its own environment: pytest passed 5 times in a row on PostgreSQL 16 (153 tests), and when the wallet lock was removed from hold() on purpose, 3 concurrency tests failed, so the tests really detect the bug. Note for the report: the refund request race was found by the new test, not by reading the code.






## Member 3 · Phase 2 Biller Integration & Fees

The following entries document six important AI-assisted interactions from Member 3's Phase 2 implementation. Prompts marked as reconstructed are English translations or summaries of the original requests, not claimed to be verbatim transcripts.

### 1. Fee Engine — Strategy Pattern and Testing

2026-12-07 · ChatGPT (model not recorded)

**Prompt**

> Context: I am Person 3 working on the PayLink Phase 2 project. My responsibility includes developing the Fee Engine.
>
> Task: Implement a Fee Engine using the Strategy pattern.
>
> Requirements:
> - Support fixed fees for Electricity and Water.
> - Support percentage fees for Mobile Top-up, with a minimum fee.
> - Support tiered fees for Internet payments.
> - Support promotions that waive the service fee.
> - Calculate agent commission as 40% of the service fee.
> - Use Decimal for all monetary calculations.
> - Apply ROUND_HALF_UP for monetary rounding.
>
> Constraints:
> - Follow the project brief and avoid unnecessary abstractions.
> - Write tests for the main fee scenarios and boundary values.
> - Keep the implementation understandable and suitable for a student project.
>
> Output: Fee strategy classes, calculator implementation, and automated tests.

**AI response**

AI produced a Strategy-based implementation with a common FeeStrategy interface and fixed, percentage, tiered, and zero-fee strategies. It also provided a FeeCalculator and tests for the required fee scenarios, including the 200 EGP Internet fee boundary.

The implementation was later extended with database-backed fee rules, promotions, payment-limit configuration, and commission calculation.

**Verdict**

Revised: The first implementation introduced more structure and complexity than I needed. I asked for a simpler version with only the necessary files and logic, without unnecessary advanced abstractions.

The final implementation retained the required Strategy pattern and Decimal-based calculations. Database-backed fee configuration was kept as a separate extension so that administrators could change fee rules without rebuilding the calculator.

One integration limitation remains: Payment Processing must call DatabaseFeeCalculator for database changes to affect actual transactions.

### 2. Biller Integration — Adapters and Factory

2026-12-07 · ChatGPT (model not recorded)

**Prompt**

> Context: PayLink Phase 2, Person 3. The Payment Processing component must communicate with three different billers without depending on their individual API protocols.
>
> The billers use different communication formats:
> - ElectroCo: REST API with JSON.
> - AquaCo: SOAP-style XML over HTTP.
> - TopUpNet: REST API with JSON and asynchronous callbacks.
>
> Task: Build the Biller Integration module using the Adapter pattern and a common BillerAdapter interface.
>
> Requirements:
> - Each biller must have its own adapter.
> - All adapters must return a common BillerResponse.
> - Use a Factory to select the correct adapter.
> - Keep biller-specific request and response handling inside the adapters.
> - Handle successful, rejected, pending, and failed responses.
>
> Constraints:
> - Work in clear stages.
> - Follow the project structure.
> - Do not add unnecessary files or complicated abstractions.
> - Include tests for the adapters and factory.
>
> Output: Interfaces, adapters, factory, response schemas, and tests.

**AI response**

AI created the common BillerAdapter interface, three provider-specific adapters, a shared BillerResponse schema, and an AdapterFactory.

ElectroCo handled JSON requests, AquaCo handled XML requests and responses, and TopUpNet handled REST responses and callback payload translation.

**Verdict**

Revised: The initial implementation was more complicated than necessary. I repeatedly reviewed the proposed files and asked whether every file was actually required by the project.

The implementation was simplified to retain the essential Adapter, Factory, and Strategy responsibilities without adding unnecessary modules.

The adapters and their tests were subsequently verified as part of the local test suite and GitHub Actions.

A remaining contract limitation was documented for ElectroCo V2: the exact external signing algorithm and field names still require confirmation from the biller specification.

### 3. Mock Billers — Independent Test Servers

2026-12-09 · ChatGPT (model not recorded)

**Prompt**

> Context: I have implemented the Biller Integration adapters, but I need to test them without contacting real biller companies.
>
> Task: Build three fake biller servers that simulate the real providers.
>
> Create:
> - mock_billers/electroco_mock.py
> - mock_billers/aquaco_mock.py
> - mock_billers/topupnet_mock.py
>
> Requirements:
> - ElectroCo must simulate a REST/JSON API.
> - AquaCo must simulate XML requests and responses over HTTP.
> - TopUpNet must simulate REST/JSON payments and asynchronous callbacks.
> - Each mock must support successful payments, rejected payments, and intentional failures.
> - TopUpNet should initially return Pending and later send a callback with the final result.
>
> Constraints:
> - The mocks must be testable without contacting external companies.
> - Keep the implementation simple.
> - Include tests for the important scenarios.
>
> Output: Three independent mock servers and their tests.

**AI response**

AI created the three mock servers and tests for successful payments, rejection, intentional failures, and TopUpNet's asynchronous callback flow.

The mocks were implemented so the adapters could be tested against simulated biller behavior.

**Verdict**

Improved: My first manual test opened the server root URL and returned 404 Not Found. I investigated the issue and clarified that the root URL was not necessarily a registered endpoint.

I then tested the actual biller routes and the corresponding mock test cases rather than treating the root URL response as proof that the server was broken.

The three mock billers' main scenarios were subsequently tested successfully.

### 4. Hard Cases — AquaCo Rejection and Factory Extensibility

2026-12-13 · ChatGPT (model not recorded)

**Prompt**

> Context: Person 3 is responsible for Hard Cases 3, 6, and 8 in the PayLink project.
>
> Task: Implement and verify the remaining adapter-level cases:
>
> Hard Case 3:
> - AquaCo rejects a payment and returns a specific error code.
> - The AquaCo adapter must translate this response into the common BillerResponse format.
> - The resulting status must be FAILURE, with a meaningful error message.
>
> Hard Case 8:
> - Demonstrate that a new biller can be added without modifying the existing adapter or factory implementation.
> - Use the Factory's registration/configuration mechanism.
>
> Constraints:
> - Follow the existing architecture.
> - Add automated tests.
> - Do not rewrite working adapters.
>
> Output: The smallest necessary implementation and tests.

**AI response**

AI added an AquaCo rejection test using error code AQUA_002 and verified that the adapter returns BillerStatus.FAILURE.

It also added a factory extensibility test showing that a new adapter can be registered through the injected adapter mapping.

**Verdict**

Accepted with qualification.

The AquaCo error-code behavior is covered by an automated test.

The factory test demonstrates extensibility at the unit-test level. However, the application composition root still needs to provide the new adapter registration when a real additional biller is integrated.

I kept this distinction in the documentation rather than claiming that the entire application had already been extended end-to-end.

### 5. Mock Settlement Generation and PayLink References

2026-12-15 · ChatGPT (model not recorded)

**Prompt**

> Context: Member 4 asked several integration questions about the three Mock Billers.
>
> The current mocks support payment simulation, but it is not clear whether they generate settlement files.
>
> Task:
> - Inspect the existing Mock Billers and determine whether settlement generation is already implemented.
> - The project brief specifies a CSV format for NetCo, but does not define a settlement format for the other billers.
> - Propose a simple common CSV format for ElectroCo, AquaCo, and TopUpNet.
> - Add settlement generation to the three mock servers.
> - Ensure each payment can be linked to its corresponding PayLink transaction using a unique paylink_reference.
> - Include that reference in payment responses, settlement records, and the TopUpNet callback.
>
> Constraints:
> - Keep the changes within Member 3's Biller Integration and Mock Biller responsibilities.
> - Do not modify Member 4's Docker Compose, CI, or reconciliation implementation.
> - Do not implement Payment Processing state transitions that belong to Person 2.
>
> Output: The necessary code changes, tests, and clear file-level instructions.

**AI response**

AI identified that the three mock servers did not generate settlement files.

It proposed a shared CSV format:

paylink_reference,biller_transaction_id,service_id,amount,currency,status,settled_at

A shared settlement helper and settlement endpoints were added to the mock servers. The payment reference was also added to the relevant response and callback handling.

**Verdict**

Revised: The initial patch instructions needed clarification about which files should be replaced and which files were new. I requested a more complete and organized patch instead of manually copying individual changes.

The final implementation includes shared settlement generation, date filtering, health endpoints, and PayLink reference tracking.

An important limitation was documented: settlement records are currently stored in memory and are lost when the mock server restarts. Docker Compose, container health checks, and CI integration remain Member 4's responsibility.

### 6. Hard Case 6 — Duplicate TopUpNet Callback Idempotency

2026-12-15 · ChatGPT (model not recorded)

**Prompt**

> Context: Hard Case 6 is still incomplete in Person 3's Biller Integration work.
>
> Scenario: TopUpNet may send the same asynchronous payment callback more than once.
>
> Task: Implement a reliable duplicate-callback protection mechanism.
>
> Requirements:
> - Record callback receipts persistently in the database.
> - Use a unique PayLink payment reference to identify the callback.
> - The first valid terminal callback must be processed.
> - Repeated callbacks must not cause the payment/ledger handler to execute again.
> - Record duplicate and conflicting duplicate deliveries.
> - The receipt and payment handler must use the same database transaction so a failed handler can be retried.
> - Add a mock option to send duplicate callbacks.
> - Include tests for sequential and concurrent duplicate callbacks.
>
> Constraints:
> - Follow the current SQLAlchemy and Alembic structure.
> - Do not implement the actual Payment Processing callback endpoint, which belongs to Person 2.
> - Keep the implementation testable independently.
>
> Output: Idempotency helper, database model, migration, mock changes, and tests.

**AI response**

AI added a TopUpNet callback receipt model, a database migration, and process_topupnet_callback_once().

The helper uses a unique paylink_reference and invokes the supplied handler only for the first terminal callback. Duplicate and conflicting callback deliveries are recorded.

A mock option was also added to simulate duplicate callback delivery.

**Verdict**

Improved after CI testing.

The first concurrent implementation used the result of the database insert operation to determine whether a callback was new. The GitHub Actions concurrency test exposed a problem: both concurrent requests could be interpreted as duplicates.

After reviewing the failing test, the insertion check was revised to use INSERT ... ON CONFLICT DO NOTHING RETURNING, which gives a direct indication of whether the first receipt was actually inserted.

The correction was committed separately:

fix(biller-integration): fix concurrent TopUpNet callback idempotency

The focused tests were subsequently successful, and the PR's GitHub Actions checks passed.

One integration dependency remains: Person 2 must call this helper from the actual callback endpoint and perform the Payment state transition, Ledger operation, and event publication in the same transaction.


## Member 4 · Phase 2 Notifications, Reconciliation & Integration

The following entries document AI-assisted work by Person 4 in Phase 2 (event bus, notifications, reconciliation, Docker Compose, CI and deployment). Most original prompts were written in Arabic. Where an entry says "reconstructed", the prompt is a summary or English translation of the original request, not a verbatim transcript.

### 1. Notification handler for payment events (Observer)

2026-12-10 · Claude (model not recorded)

**Prompt**

> Original message (Arabic, as quoted by the earlier chat): «نكمل بقى ونعمل دي وباقي الحاجات اللي ناقصة»
>
> [ADD: the rest of the message or what it referred to, as a short "reconstructed" summary]

**AI response**

The AI wrote four tests with a fake channel (completed sends SMS and push, failed message contains the reason, unknown sends nothing, SMS down does not stop push), a stub `handle_payment_event`, then the implementation: decode the event, build a message, and send it on each channel through `send_with_retry`, returning a separate result per channel.

**Verdict**

Accepted, with open points: the message text is simple although the brief mentions message templates, and the retry has no delay between attempts although decision #14 says the gap is configurable. Both are left for later. [confirm: first run 4 failed, then 4 passed, and `ruff check .` passes]

### 2. Event publisher with a fake broker (TDD)

2026-12-10 · Claude (model not recorded)

**Prompt**

> Original message (Arabic, as quoted by the earlier chat): «طيب انا كده اخر حاجة وصلت لها...»
>
> [ADD: the rest of the message, or a "reconstructed" summary: "asked to continue with the publisher"]

**AI response**

The AI wrote three tests with a fake broker (the event reaches the `payment.events` queue, a broker that is down does not raise and the function returns False, every event type can be published), a stub `publish_event`, then the implementation (convert the event to JSON, send it, log a warning and return False on `ConnectionError`), and a refactor that adds a `Broker` interface with `publish` and `subscribe`.

**Verdict**

Accepted, with open points: if the application stops between saving a payment and publishing its event, the event is lost. I accepted this risk for now and noted it as a question for the reviewer and for the architecture decision record (an outbox table is the alternative; see ADR-002). The real RabbitMQ connection is not part of this step. [confirm: first run 3 failed, then 3 passed, and `ruff check .` passes after the refactor]

### 3. Notification consumer wired to the broker queue (Observer)

2026-12-10 · Claude (model not recorded)

**Prompt**

> Original message (Arabic, as quoted by the earlier chat): «اتدمجوا خلاص»
>
> [ADD: reconstructed summary: "asked to continue after the handler and publisher were merged"]

**AI response**

The AI wrote five tests that run the whole path with an in-memory broker and fake SMS and push channels (completed payment, failed payment with its reason, unknown payment sends nothing, SMS provider down does not stop push or the publish, unreadable message does not stop the consumer), a stub `start_notification_consumer`, then the implementation (subscribe to the queue and call the handler, logging and ignoring unreadable messages), and a refactor that names the unreadable-message errors.

**Verdict**

Accepted, with open points: unreadable messages are only logged and dropped; whether to keep them for review is left to the team. The real RabbitMQ connection is a separate step. [confirm: first run 5 failed, then 5 passed, and `ruff check .` passes after the refactor]

### 4. RabbitMQ broker adapter with a fake pika connection (TDD)

2026-12-13 · Claude (model not recorded)

**Prompt**

> [PASTE: your message where you asked to continue with the real RabbitMQ connection, or a "reconstructed" summary]

**AI response**

The AI proposed an adapter that implements the `Broker` interface with `pika`, and wrote seven tests using a fake pika connection (persistent message on a durable queue, unreachable broker raises `ConnectionError`, `publish_event` returns False, reconnect after failure, acknowledge after success, failing callback is rejected without requeue, one message at a time), a stub, the implementation, and a refactor that names the error types and the delivery mode.

**Verdict**

Accepted, with open points: the adapter is not tested against a real RabbitMQ in this step (the integration test came later, entry 7). A message whose handler fails is dropped, and delivery can happen twice; both are recorded in ADR-002. [confirm: first run 7 failed, then 7 passed, `ruff check .` passes after the refactor, and the CI is green on the pull request]

### 5. Notification worker with retrying broker connection (TDD)

2026-12-13 · Claude (model not recorded)

**Prompt**

> Original messages (Arabic, as quoted by the earlier chat): «اه عاوزة» and «يلا نكمل انا فتحت الpr بس ما عملتش ميرج لو المفروض اعمل قولي»
>
> [ADD: what the AI had just proposed that "اه عاوزة" answered, as a "reconstructed" summary]

**AI response**

The AI explained that the consumer needs a long-running program to run it, and proposed a worker. It wrote five tests with a fake broker (the worker subscribes to the `payment.events` queue and starts consuming, it retries until the broker is ready, it gives up after the last attempt, the console channels write the message to the log, the channels include SMS and push), a stub, then the implementation (`run_worker` retries on `ConnectionError`, a `main()` that reads `RABBITMQ_URL`, console channels instead of a real SMS provider), and a refactor that names the default retry settings. It also noted that the pull request for the RabbitMQ adapter had to be merged by the teammate first, because the worker depends on it.

**Verdict**

Accepted, with open points: the SMS and push channels only write to the log, because the project has no real SMS provider; this is the mock shown in the demo. The worker was not yet run in docker compose at this step. [confirm: first run 5 failed, then 5 passed, `ruff check .` passes after the refactor, and the CI is green on the pull request]

### 6. Notification worker as a docker compose service

2026-12-13 · Claude (model not recorded)

**Prompt**

> [PASTE: your message where you sent the Dockerfile and the docker-compose.yml, or a "reconstructed" summary]

**AI response**

The AI proposed a separate `Dockerfile.notifications` (no migrations, no port, the worker as the command) and a `notifications` service in the compose file that waits for RabbitMQ and restarts if it stops. It also wrote a small demo script that publishes a `PaymentCompleted` event, with a test using a fake broker, so the whole path could be tried without Payment Processing.

**Verdict**

Accepted, with a correction: I first created `Dockerfile.notifications` inside the `app` folder; the compose file looks for it in the project root, so I moved it. The manual run worked: the worker logged connection errors while RabbitMQ was still starting, retried, connected, and then logged the SMS and push messages for the demo event. [YOU DECIDE: was the wrong folder the AI's instruction or your own slip? Write which one.] [confirm: pytest and `ruff check .` pass, and the CI is green on the pull request]

### 7. CI integration test: payment event to the notification worker

2026-12-14 · Claude (model not recorded)

**Prompt**

> Original message (Arabic, as quoted by the earlier chat): «عملت ميرج نكمل بقى»
>
> [ADD: reconstructed summary of what the previous step was]

**AI response**

The AI proposed a step in the CI job that runs the docker compose stack: publish the demo event from the `app` container, then read the worker logs every 2 seconds for up to a minute and pass when the SMS and push lines appear. It explained why the step waits (the worker may connect before RabbitMQ is ready) and why the order of containers does not matter (the queue is durable). It also avoided a pipe into `grep -q`, which can fail under the shell option used in GitHub Actions, and used a variable instead.

**Verdict**

Accepted: the same commands were run locally first and both messages were logged. The step depends on the exact log wording of the console channels. [confirm: the CI step passes on the pull request]

### 8. Notification storage: models, store and migration

2026-12-15 · Claude (model not recorded)

**Prompt**

> [PASTE: your message where you sent database.py, conftest.py and the biller catalog migration, or a "reconstructed" summary]

**AI response**

The AI wrote the `Notification` and `NotificationAttempt` models in the style of the team's code, five tests for a function that stores the result of `send_with_retry` for each channel, the implementation, a refactor that names the statuses, and an Alembic migration. It also noticed that `alembic/env.py` did not import the notification models and asked to add one line, and that the latest migration had to be found with `alembic heads` instead of guessed from file names.

**Verdict**

Fixed, three points. (1) The AI wrote the migration with the text `HEAD_ID_HERE` in two places (the docstring and `down_revision`). I replaced only one, so `alembic heads` failed with `KeyError: 'HEAD_ID_HERE'`; I found the second place and fixed it. (2) The AI's first version of the test file contained an empty test (`test_delivered_on_first_attempt_is_stored`) that only passed; I removed it, leaving five tests. (3) The AI's suggested workaround (set `down_revision` to `None` temporarily) was more complicated than needed, so I did not use it. Verification: `alembic heads` shows one head; `docker compose up --build -d` applied the migration and `\dt` lists both tables. [confirm: tests failed first (5 failed) and then passed (5 passed), `ruff check .` passes, and the CI is green on the pull request]

### 9. Store notification results from the worker

2026-12-15 · Claude (model not recorded)

**Prompt**

> [PASTE: your message where you sent app/deps.py, or a "reconstructed" summary]

**AI response**

The AI explained that `get_db()` in `deps.py` is for the API and that the worker needs its own session (`SessionLocal`). It proposed an optional `on_results` function passed from the worker through the consumer to the handler, a `make_result_saver` function that stores the results and only logs an error if storing fails, five tests, the `DATABASE_URL` and `depends_on: app` additions for the compose service, and a manual check on a real PostgreSQL.

**Verdict**

Accepted. Two problems were mine, not the AI's, and are recorded for honesty: I made commits while still on `main` because I skipped the step that creates the branch, so the push failed (`src refspec ... does not match any`); I created the branch from the current commit and moved the local `main` back to `origin/main`, and no work was lost. The full `pytest` run also showed three collection errors (`No module named 'requests'`) in the biller adapter tests, because the new dependency was not installed after `git pull`; `pip install -r requirements-dev.txt` fixed it and the notification code was not the cause. Verification: `pytest` shows 185 passed and 11 skipped; `ruff check .` passes; after `docker compose up --build -d --wait` and the demo script, the tables hold two delivered rows and two sent attempts. [confirm: the first run of the new tests failed before the code was added, and the CI is green on the pull request]

### 10. Mock billers in docker compose and a CI check of their settlement files

2026-12-16 · Claude (model not recorded)

**Prompt**

> [PASTE: your message where you sent the Dockerfile, settlement.py and docker-compose.yml of the mock billers, or a "reconstructed" summary]

**AI response**

The AI read the mock billers' files and found the ports (5001, 5002, 5003), the start commands and the CSV columns. It wrote three compose services built from one Dockerfile with a different command each, a health check on `/health` using Python (the image has no curl), and a CI step that pays through ElectroCo and checks that the payment appears in the settlement file with the same reference, amount and status. It did not write the compose file before seeing the mock files, because the ports were not known.

**Verdict**

Accepted, with a correction that was my own paste error, not the AI's: after pasting the new services, `docker compose config --quiet` failed with `mapping key "build" already defined` because the first new service name had been merged into the previous service. I fixed the indentation and the service name; the AI had described the likely cause before seeing the file, and the printed lines confirmed it. Verification: `docker compose config --quiet` passes; `docker compose up -d --build --wait` starts all seven services and the three mocks are healthy; a payment and a settlement request on ElectroCo returned the expected CSV row. [confirm: the CI is green on the pull request]

### 11. Settlement reconciliation engine (TDD)

2026-12-16 · Claude (model not recorded)

**Prompt**

> [PASTE: your message where you sent the Payment model of Person 2, or a "reconstructed" summary]

**AI response**

The AI read the Payment model (eight status names, unique `reference`, `bill_amount`, `fee_amount`, `total_amount`) and the mock billers' CSV columns, and wrote twelve tests with a fake payment, a stub, the implementation and a refactor. The engine compares payments with the settlement file by reference, flags the differences (hard case 7: a Failed payment that the biller settled), proposes Completed or Failed for payments without a final result, and never changes or creates a payment. The AI listed what was left out (applying the proposals, a runner, saving the report, NetCo).

**Verdict**

Accepted, with open points: I asked why `SentToBiller` is treated like `Unknown`. The AI explained that this is our own assumption (decision #10: a TopUpNet payment waits for its callback in `SentToBiller`), not a rule of the brief, so it was added to the decisions list and as a question for Payment Processing. Applying the proposals needs the payment state machine and `LedgerService`, so it was not part of this pull request. [confirm: first run 12 failed, then 12 passed, `ruff check .` passes after the refactor, and the CI is green on the pull request]

### 12. Deploy job and rollback workflow on a self-hosted runner

[DATE] · Claude (model not recorded) [ADD: the tool and model of the other chat]

**Prompt**

> [PASTE: your message(s) in the other chat asking for the deploy and rollback steps, or a "reconstructed" summary]

**AI response**

The AI explained what a self-hosted runner is and how to register one on the laptop, and proposed a `deploy` job in `.github/workflows/ci.yml` (`runs-on: self-hosted`, `needs: [build-test, docker]`, only on a push to `main`, running `docker compose up -d --build --wait` and a `curl.exe` health check), a manual `rollback.yml` workflow (`workflow_dispatch` with a commit SHA input that checks out that version, redeploys and runs the same health check), and a `docs/deployment.md` page that documents the rollback and what it does not undo (database migrations, messages already in RabbitMQ).

**Verdict**

[YOU DECIDE: Accepted / Fixed.] One claim in the AI's text was wrong and was found when the steps were reviewed in a second chat: it said the CI and the deploy use the same ports on the laptop, but the `docker` job runs on GitHub's own runner (`ubuntu-latest`), so a port conflict only happens if someone runs `docker compose up` by hand on the runner laptop while a deploy is running. [confirm: you checked this in `ci.yml` and want to record it as a fix] [confirm: the `deploy` job ran on your laptop after the merge and the health check passed]

### 13. Reconciliation: stored reports, API and an event-driven worker

2026-12-18 · Claude Sonnet 5.5

**Prompt**

> Original message (Arabic): «طيب ممكن انت كده بتقولي انه اللي ناقص في تاسك 10 موضوع اللوكال ديبلوي والرول باك، صح؟ ... وبعدين ... قولي ايه اللي ناقص في reconciliation بالظبط ... لو في اكواد تطلعها لي عشان على طول اخلصهم»
>
> Context given earlier in the same conversation: the repository was cloned and analysed, and the official brief and the work-distribution PDF were uploaded together with a structured mentor prompt (role, context, constraints, output format). [ADD: say who wrote that mentor prompt: you, or another AI chat]

**AI response**

The AI listed what was missing around the existing comparison engine and wrote it: two tables with an Alembic migration (`reconciliation_reports`, `reconciliation_items`), a client that downloads a biller's settlement file (`ELECTROCO_URL`, `AQUACO_URL`, `TOPUPNET_URL`, defaulting to the compose service names), a service that loads the biller's payments of the file's day, runs the engine, stores the report and, only when `apply=true`, completes or fails the payment through `PaymentService` and `LedgerService`, four endpoints (`/run`, `/request`, `/reports`, `/reports/{id}`), a worker that consumes `reconciliation.requests` from RabbitMQ, a Dockerfile and a compose service, and 17 tests (hard case 7 on the real database, apply and release, running twice does not charge twice, API errors, the worker handler, the client). It ran the new code and the whole suite in a private copy of the repository (lint clean, all tests passing, 12 skipped because they need PostgreSQL) and generated the migration SQL for PostgreSQL offline.

**Verdict**

[YOU DECIDE: Accepted / Fixed / Rejected, and what you changed after running it yourself.] Limits the AI stated itself: it had no Docker, no real RabbitMQ and no real PostgreSQL, so the compose service, the worker on a real queue and the migration on a real database were not run; applying a proposal commits the ledger change and the payment change in two steps (the same pattern as `resolve_unknown`), so a crash between them could leave a hold charged but the payment not completed; there is no nightly scheduler; and the live payment API does not yet reach `Unknown`, so the engine is exercised by tests and seeded data until Payment Processing calls `process_with_biller`. An error the AI made and fixed before delivering: its first version of the worker test failed because the handler closes the session it is given; the test was corrected. [confirm: you ran `pytest`, `docker compose up --build`, and the endpoints in `/docs`, and the results]

### 14. Architecture decision records and quality analysis

2026-12-18 · Claude Sonnet 5.5

**Prompt**

> Original message (Arabic, same message as entry 13): «... اعملي ال ADRs جاهزة ... مدخله لك التقسيمة ومدخله لك البريف ...»

**AI response**

The AI read the brief and the work distribution, found that the brief requires at least three ADRs in `/docs/adr/` (architecture style, how modules communicate, who owns which data), each comparing at least two options, plus a one-page analysis of performance, availability and modifiability, and wrote `ADR-001` (hexagonal modular monolith with two workers; options: layered monolith, hexagonal modular monolith, microservices), `ADR-002` (synchronous calls for money steps and RabbitMQ events for reactions; options: all synchronous, in-process bus, RabbitMQ, Kafka), `ADR-003` (one PostgreSQL with module-owned tables; options: database per module, free shared database, owned tables) and `docs/quality-analysis.md`. It took table names, queues and behaviour from the repository code and migrations.

**Verdict**

[YOU DECIDE: Accepted / Fixed.] Points to check, found while reviewing: the ADRs say the whole team decided, which only the team can confirm; the performance section has a **TO MEASURE** placeholder because no load test has been run; the availability table names `scripts/deploy.sh` and `scripts/rollback.sh`, which were not used (see entry 15), so that row must point to the `deploy` job and `rollback.yml` instead; and ADR-002 and ADR-001 describe the reconciliation worker and `Dockerfile.reconciliation`, so they are only true once entry 13 is merged. [confirm: what you changed]

### 15. Script-based automatic rollback (not used)

2026-12-18 · Claude Sonnet 5.5

**Prompt**

> Original message (Arabic, same message as entry 13): «... قولي ايه الخطوات اللي المفروض اعملها ... الديبلوي والرول باك ...»

**AI response**

The AI proposed `scripts/deploy.sh` and `scripts/rollback.sh`: before each deploy the running images are tagged `:previous`, the stack is started with `docker compose -p paylink up -d --build --wait`, a health check is called, and if it fails the script restores the previous images and restarts without building. It added a `deploy` job that calls the script and a `docs/deployment.md`.

**Verdict**

[YOU DECIDE. Suggested wording if it is what happened:] Rejected, in favour of the simpler `deploy` job and manual `rollback.yml` from entry 12. Reasons: the scripts had only a syntax check and were never run (the AI had no Docker), they depend on `bash` on a Windows runner, they keep only one previous image so two bad deploys in a row cannot be rolled back, and the `rollback.yml` workflow can redeploy any commit by SHA. The automatic rollback on a failed health check was the one thing the simpler version lacks.
