# PayLink - Requirements Pack

**Phase 1**

---

## Table of Contents

1. [Problem Summary](#1-problem-summary)
2. [Stakeholders](#2-stakeholders)
3. [User Stories (US-1 to US-51)](#3-user-stories-us-1-to-us-51)
4. [Priorities](#4-priorities)
5. [Non-Functional Requirements](#5-non-functional-requirements)
6. [Questions, Ambiguities and Decisions](#6-questions-ambiguities-and-decisions)

---

## 1. Problem Summary

PayLink is a company in Egypt, similar to Fawry or Vodafone Cash. Millions of people use it every month to pay utility bills (electricity, water, mobile, and internet) from a digital wallet, through a mobile app or through agents who have a PayLink terminal. Customers avoid queues, and billers get paid quickly.

PayLink earns money from a small service fee on each payment, and it pays a commission to agents. Because it holds customers' money in wallets, it must be very careful. If a customer is charged twice, or charged for a payment the biller never received, the company loses trust and money and may face regulators.

Our task is to build the backend for PayLink. It must be correct with money, easy to extend with new billers, and able to handle the busiest day of the month. Every step of a payment can fail, so most of the work is deciding what the system does when it does.

---

## 2. Stakeholders

| Stakeholder | What they want from the system | What worries them |
|---|---|---|
| Customer | To pay bills quickly from the wallet and get clear confirmation of every payment. | Being charged twice, or charged for a payment the biller never received. |
| Agent | To take payments on behalf of customers and earn the correct commission. | Missing or late commission, or a terminal payment that fails with no clear outcome. |
| Biller | To receive correct payments quickly and to send PayLink a daily settlement file that accurately lists every payment they received. | Payments that are lost or duplicated, or a settlement file that PayLink's records contradict, leaving them blamed for a difference they did not cause. |
| PayLink Management / Business Owner | A correct, extensible platform that earns fees and handles peak-day load. | Losing customer trust or money through payment errors, or being slow to add new billers. |
| Support Employee | To find any payment by reference, see its full history, and block or unblock accounts. | Unclear payment states (like Unknown) and not having enough information to answer customers. |
| System Administrator | To manage billers, services, fees and limits without redeploying. | Misconfiguration that breaks billing, and billers going down. |
| Finance and Accounting | A trustworthy ledger, daily reconciliation reports and accurate fee and commission totals. | Unexplained differences between PayLink's records and the billers' settlement files. |
| Regulators | Safe handling of customer funds, with complete audit trails and proper verification. | Customer money being mishandled, or missing records of who did what and when. |
| Notification Providers | Valid, well-formed message requests sent at a manageable rate. | Misuse of their services, or outages that cause failed deliveries and retry storms. |

---

## 3. User Stories (US-1 to US-51)

**US-1 (FR-1): As a customer, I want to register an account so that I can use PayLink to pay my bills.**  
Priority: Must

- Given I am a new customer, When I register with valid details, Then my account is created with the basic verification level.
- Given my account was just created, When I check my verification level, Then it shows basic, with a daily payment limit of 5,000 EGP.
- Given I submit incomplete registration details, When I try to register, Then no account is created and I am told which details are missing.

**US-2 (FR-2): As a customer, I want to be upgraded to verified so that I can pay higher amounts each day.**  
Priority: Should

- Given I have a basic account with a daily limit of 5,000 EGP, When my account is upgraded to verified, Then my daily limit becomes 30,000 EGP.
- Given I am verified and have already paid 4,500 EGP today, When I try to pay a bill with a total of 600 EGP, Then the payment is not blocked by the daily limit check because the day total of 5,100 EGP is within the 30,000 EGP limit.
- Given I have a basic account and have already paid 4,500 EGP today, When I try to pay a bill with a total of 600 EGP, Then the payment is rejected with a clear reason because it would bring my day to 5,100 EGP, above the 5,000 EGP daily limit.


**US-3 (FR-3): As a customer, I want to see my available and held balance so that I know how much I can spend and how much is reserved for payments in progress.**  
Priority: Must

- Given my wallet has 1,000 EGP and a 352.50 EGP payment is in the FundsHeld state, When I view my balance, Then I see 647.50 EGP available and 352.50 EGP held.
- Given I have no payments in progress, When I view my balance, Then my held balance is 0.00 EGP.

**US-4 (FR-3): As a customer, I want to see my transaction history so that I can check what happened to every payment and top-up.**  
Priority: Must

- Given I have made a top-up and a payment, When I open my transaction history, Then I see both entries with their amounts and dates.
- Given one of my payments is in the Unknown state, When I open my transaction history, Then that payment is shown as still being processed and its money is shown as held.

**US-5 (FR-4): As a customer, I want to top up my wallet with a simulated card so that I have money available to pay bills.**  
Priority: Must

- Given my available balance is 200.00 EGP, When I top up 300.00 EGP with a simulated card and it is accepted, Then my available balance becomes 500.00 EGP.
- Given I top up with a simulated card and it is declined, When I check my wallet, Then my balance is unchanged and I see a clear reason for the failure.
- Given my top-up succeeded, When I open my transaction history, Then the top-up appears as an entry with its amount.

**US-6 (FR-4): As an agent, I want to top up a customer's wallet with the cash they give me so that customers without cards can fund their wallets.**  
Priority: Must

- Given a customer hands me 300.00 EGP in cash, When I submit the cash top-up for their wallet, Then their available balance increases by 300.00 EGP.
- Given I completed a cash top-up, When the customer opens their transaction history, Then the top-up appears as an entry showing it was made through an agent.


**US-7 (FR-5): As a finance and accounting employee, I want every balance change recorded as a ledger entry so that every money movement can be traced and explained.**  
Priority: Must

- Given a customer's available balance is 200.00 EGP, When they top up 300.00 EGP, Then a ledger entry of +300.00 EGP is created for their wallet.
- Given a customer's available balance is 1,000.00 EGP and a payment passes the fraud checks, When 352.50 EGP is moved to the held balance, Then a ledger entry is created for the hold.
- Given a payment has failed, When its hold is released to the wallet, Then a ledger entry is created for the release.

**US-8 (FR-5): As a finance and accounting employee, I want wallet balances computed from the ledger entries so that a balance can never be changed without a recorded reason.**  
Priority: Must

- Given a wallet has two top-ups of 500.00 EGP and 300.00 EGP and a 352.50 EGP hold, When I view the balance, Then it shows 447.50 EGP available and 352.50 EGP held, equal to the sum of the ledger entries.
- Given any operation changes a wallet's balance, When the operation completes, Then the change exists only as a new ledger entry and no balance value was overwritten directly.

**US-9 (FR-6): As a system administrator, I want to add and edit billers and their services so that customers can pay new billers and the biller details stay correct.**  
Priority: Must

- Given I am logged in as an administrator, When I add a new biller with a service, its required input fields and its minimum and maximum amounts, Then the biller and service are saved in the biller catalog.
- Given an existing service has a required input field, When I edit that service and save, Then the catalog shows the updated details.
- Given I have added and saved a new biller with an active service, When a customer opens the biller list, Then the new biller and its service appear in the list together with the input fields it requires.

**US-10 (FR-6): As a system administrator, I want to disable a biller or a service so that customers cannot pay it while it is unavailable.**  
Priority: Must

- Given a biller is active, When I disable it, Then its status in the catalog becomes disabled.
- Given a biller is disabled, When a customer tries to start a payment to it, Then the payment is not started and the customer is told the biller is not available.
- Given a disabled biller, When I set it back to active, Then it is available to customers again.

**US-11 (FR-7): As a customer, I want to see the list of billers and the input fields each one requires so that I know what information to enter before I pay.**  
Priority: Must

- Given I am logged in, When I open the biller list, Then I see all active billers and their services.
- Given I select ElectroCo, When I view its required fields, Then I see that a meter number is required.
- Given I select TopUpNet, When I view its required fields, Then I see that a phone number is required.

**US-12 (FR-8): As a customer, I want to run a bill inquiry and see the amount, the fee and the total before I pay so that there are no surprises when I confirm.**  
Priority: Must

- Given I enter a valid meter number for ElectroCo and the bill is 350.00 EGP, When I run the inquiry, Then I see an amount of 350.00 EGP, a fee of 2.50 EGP and a total of 352.50 EGP.
- Given I run an inquiry for a water bill of 120.00 EGP from AquaCo, When the result is shown, Then I see a fee of 2.50 EGP and a total of 122.50 EGP.
- Given I have run an inquiry but not confirmed payment, When I check my wallet, Then no money has been held or charged.

**US-13 (FR-8, FR-16): As a customer, I want the fee shown in the inquiry to follow PayLink's fee rules so that the total I see is the total I will be charged.**  
Priority: Must

- Given I run an inquiry for a TopUpNet mobile top-up of 100.00 EGP, When the result is shown, Then the fee is 1.50 EGP (1.5% of the amount) and the total is 101.50 EGP.
- Given I run an inquiry for a TopUpNet mobile top-up of 50.00 EGP, When the result is shown, Then the fee is 1.00 EGP (the minimum) and the total is 51.00 EGP.
- Given a promotion is active for the biller I chose, When I run an inquiry, Then the fee is 0.00 EGP and the total equals the bill amount.

**US-14 (FR-16): As a customer, I want PayLink to charge me the correct tiered service fee on an internet bill so that I pay a fair, predictable fee based on the size of my bill.**  
Priority: Must

- Given an internet bill payment with an amount of 150.00 EGP, When PayLink calculates the service fee, Then the fee is 2.00 EGP and the total charged is 152.00 EGP.
- Given an internet bill payment with an amount of exactly 200.00 EGP, When PayLink calculates the service fee, Then the fee is 2.00 EGP (the "up to 200 EGP" tier) and the total charged is 202.00 EGP.
- Given an internet bill payment with an amount of 200.01 EGP, When PayLink calculates the service fee, Then the fee is 4.00 EGP (the "above 200 EGP" tier) and the total charged is 204.01 EGP.

**US-15 (FR-9): As a customer, I want to pay a bill from my wallet so that I do not have to queue.**  
Priority: Must

- Given my available balance is 1,000.00 EGP, the ElectroCo bill is 350.00 EGP plus a 2.50 EGP fee, and the fraud checks pass, When I pay and ElectroCo confirms, Then the payment is Completed, 352.50 EGP is charged, and my balance shows 647.50 EGP available and 0.00 EGP held.
- Given my available balance is 300.00 EGP and the total is 352.50 EGP, When I try to pay, Then the payment is Rejected because funds are insufficient, and no money is held.
- Given I pay a bill, When the biller has not yet answered, Then I can see that the payment is still in progress.

**US-16 (FR-9): As a customer, I want to be told the outcome of my payment so that I know whether it was completed, failed or is still being processed.**  
Priority: Must

- Given the biller confirms my payment, When the payment becomes Completed, Then I am shown that it was completed.
- Given ElectroCo takes 12 seconds to answer, When the 10-second timeout passes, Then I am told the payment is being processed and my money stays held.
- Given AquaCo refuses my payment with an error code, When the payment becomes Failed, Then I am shown a clear reason for the failure.

**US-17 (FR-10): As a customer, I want a repeated request with the same idempotency key to return the original result so that a slow network never charges me twice.**  
Priority: Must

- Given my app sent a payment with idempotency key K and it was Completed, When the app sends the same request with key K again, Then no new payment is created and I receive the original result.
- Given my available balance is 1,000.00 EGP and the payment total is 352.50 EGP, When the same request with the same key arrives twice, Then I am charged once and my available balance is 647.50 EGP.
- Given my first request with key K is still in progress (for example in the Unknown state), When the same request with key K arrives again, Then I receive the first request's result and no second hold is made.

**US-18 (FR-11): As PayLink management, I want each payment to be in exactly one state and follow the allowed path through the life cycle so that the payment status can always be trusted.**  
Priority: Must

- Given a payment is Initiated, When the fraud checks pass and the wallet has enough funds, Then it moves to FundsHeld, and when the request is sent to the biller it moves to SentToBiller.
- Given a payment is Initiated, When a fraud check fails, Then it moves to Rejected.
- Given a payment is SentToBiller, When the biller confirms, Then it moves to Completed, and when the biller refuses, it moves to Failed.

**US-19 (FR-11): As a support employee, I want a payment with no biller answer to follow the Unknown path so that I can tell a payment waiting for confirmation from one that has failed.**  
Priority: Must

- Given a payment is SentToBiller, When there is no answer within the 10-second timeout, Then it moves to Unknown.
- Given a payment is Unknown, When the biller later confirms (callback, retry or settlement file), Then it moves to Completed.
- Given a payment is Unknown, When the biller later refuses or reconciliation finds no payment, Then it moves to Failed.

**US-20 (FR-11): As PayLink management, I want any transition outside the life cycle to be refused so that a payment can never reach a state it should not be in.**  
Priority: Must

- Given a payment is Completed, Rejected or Refunded, When anything tries to change its state, Then the change is refused and the payment keeps its final state.
- Given a payment is Initiated, When something tries to move it directly to Completed, Then the change is refused and it stays Initiated.
- Given a payment is Unknown, When no confirmation has arrived, Then it is not refunded automatically and stays Unknown until the system is sure the biller did not receive it.

**US-21 (FR-12): As a customer, I want my money held before the biller is called so that the funds are reserved for my payment and cannot be spent twice.**  
Priority: Must

- Given my available balance is 1,000.00 EGP and the payment total is 352.50 EGP, When the fraud checks pass and the payment moves to FundsHeld, Then my balance shows 647.50 EGP available and 352.50 EGP held before the request is sent to the biller.
- Given my available balance is less than the payment total, When I try to pay, Then the funds are not held and no request is sent to the biller.
- Given my payment is Unknown, When I view my balance, Then the 352.50 EGP is still shown as held.

**US-22 (FR-12): As a customer, I want my held money released if the payment fails so that I get back money for a bill that was not paid.**  
Priority: Must

- Given 352.50 EGP is held for my payment, When the biller refuses and the payment becomes Failed, Then the hold is released, my balance shows 1,000.00 EGP available and 0.00 EGP held, and the payment becomes Refunded.
- Given my payment is Unknown, When the biller later refuses or reconciliation finds no payment, Then the payment becomes Failed and only then is the hold released.
- Given my payment is Completed, When I view my wallet, Then no hold has been released and the money stays charged.

**US-23 (FR-12, FR-11): As a customer, I want two payments that arrive at the same moment from my wallet to be handled safely so that my balance never goes negative and I am never charged for money I do not have.**  
Priority: Must

- Given my available balance is 400.00 EGP and two payments from my wallet, each with a total of 352.50 EGP, arrive at the same moment, When both are processed, Then one payment moves to FundsHeld and the other is Rejected because funds are insufficient.
- Given the same two payments have been processed, When I view my wallet, Then it shows 47.50 EGP available and 352.50 EGP held, and the available balance is not below zero.
- Given the Rejected payment was stopped because funds are insufficient, When I check its status, Then it is Rejected, no money was held for it, and no request was sent to the biller for it.

**US-24 (FR-13): As a customer, I want a payment that gets no answer from the biller in time to be marked Unknown, with my money kept held, so that I am not wrongly charged or refunded while PayLink finds out what really happened.**  
Priority: Must

- Given my payment to ElectroCo is SentToBiller and 352.50 EGP is held, When 10 seconds pass without an answer, Then the payment becomes Unknown, I am told it is being processed, and the 352.50 EGP stays held.
- Given my payment is Unknown, When PayLink re-queries the biller and the biller confirms, Then the payment becomes Completed and the held 352.50 EGP becomes a final charge.
- Given my payment is Unknown, When the biller's answer has not arrived, Then my money is not refunded automatically.

**US-25 (FR-13): As a support employee, I want an Unknown payment to be re-queried automatically by fixed retry rules so that I can see that PayLink is actively finding the outcome before it waits for reconciliation.**  
Priority: Must

- Given a payment is Unknown and the biller keeps giving no answer, When the re-queries are done, Then PayLink has re-queried it exactly 3 times, after 1, 5 and 15 minutes.
- Given a payment is Unknown, When any re-query returns a confirmation or a refusal, Then the payment becomes Completed or Failed and no further re-queries are made.
- Given the 3 re-queries have all gone unanswered, When the 15-minute re-query ends, Then the payment stays Unknown, its money stays held, and it waits for reconciliation.

**US-26 (FR-14): As a customer, I want PayLink to accept TopUpNet's later callback so that my mobile top-up payment ends as completed or failed once TopUpNet decides.**  
Priority: Must

- Given TopUpNet replied "accepted" to my top-up payment, When it calls the callback URL with "success", Then the payment becomes Completed and the held amount becomes a final charge.
- Given TopUpNet replied "accepted" to my top-up payment, When it calls the callback URL with "failed", Then the payment becomes Failed and the hold is released to my wallet.
- Given TopUpNet replied "accepted" and the callback has not arrived yet, When I view my wallet, Then the money is still shown as held and the payment is not shown as completed.

**US-27 (FR-14): As a biller (TopUpNet), I want PayLink to ignore a repeated callback so that sending the same result twice never causes a second charge or a second change.**  
Priority: Must

- Given my payment was Completed by a "success" callback, When TopUpNet calls the callback with "success" a second time, Then the payment stays Completed and the second callback is ignored.
- Given the second callback was ignored, When support reviews the payment, Then the duplicate callback is recorded in the log.
- Given my available balance after the first "success" callback is 647.50 EGP, When the duplicate callback arrives, Then my balance is still 647.50 EGP and no new ledger entry is created.

**US-28 (FR-15): As PayLink management, I want the system to support billers with different formats (ElectroCo, AquaCo and TopUpNet) so that customers can pay electricity, water and mobile top-up bills whatever protocol each biller uses.**  
Priority: Must

- Given the ElectroCo bill is 350.00 EGP plus a 2.50 EGP fee, When I pay and ElectroCo confirms immediately, Then the payment becomes Completed and 352.50 EGP is charged.
- Given the AquaCo bill is 120.00 EGP plus a 2.50 EGP fee, When I pay and AquaCo confirms after 3 seconds, Then the payment becomes Completed and does not become Unknown.
- Given I top up 100.00 EGP of mobile credit with a 1.50 EGP fee, When I pay and TopUpNet replies "accepted", Then the payment is not Completed until the callback arrives.

**US-29 (FR-12, FR-22): As a customer, I want a refusal from AquaCo to be explained to me and my money returned so that I understand why my water bill was not paid and I am not charged for it.**  
Priority: Must

- Given 122.50 EGP is held for my AquaCo payment, When AquaCo refuses with an error code, Then the payment becomes Failed and the hold is released to my wallet.
- Given AquaCo refused my payment, When the payment becomes Failed, Then I receive an SMS with a clear reason for the failure.
- Given AquaCo and ElectroCo use different error codes, When either one refuses a payment, Then I see a clear reason in the same style for both.

**US-30 (FR-17): As an agent, I want to pay a bill on behalf of a customer so that customers who come to my shop can pay without using the app.**  
Priority: Should

- Given a customer asks me to pay an ElectroCo bill of 350.00 EGP plus a 2.50 EGP fee, When I submit the payment from my terminal and ElectroCo confirms, Then the payment becomes Completed and is recorded as made through an agent.
- Given I submit a payment on behalf of a customer, When a fraud check fails, Then the payment becomes Rejected and no money is held.

**US-31 (FR-17): As an agent, I want to earn commission on payments I make so that I am paid for serving customers.**  
Priority: Should

- Given I pay an ElectroCo bill with a 2.50 EGP service fee on behalf of a customer, When the payment becomes Completed, Then 1.00 EGP (40% of the fee) is credited to my agent wallet.
- Given I pay a 100.00 EGP mobile top-up with a 1.50 EGP service fee on behalf of a customer, When the payment becomes Completed, Then 0.60 EGP (40% of the fee) is credited to my agent wallet.
- Given a payment I made on behalf of a customer is Failed or still Unknown, When I check my agent wallet, Then no commission has been credited for it.

**US-32 (FR-18): As a customer, I want a payment outside the allowed single-payment range to be rejected with a clear reason so that I know what amount I may pay.**  
Priority: Must

- Given I am a verified customer with enough balance, When I pay a bill of 10,000.00 EGP, Then the single-payment limit does not block the payment.
- Given I am a customer with enough balance, When I try to pay a bill of 10,000.01 EGP, Then the payment is Rejected with a reason that the maximum single payment is 10,000 EGP, and no money is held.
- Given I am a customer, When I try to pay a bill of 4.99 EGP, Then the payment is Rejected with a reason that the minimum single payment is 5 EGP, and no money is held.

**US-33 (FR-18): As a customer, I want a payment that would exceed my daily limit to be rejected with a clear reason so that I understand why it did not go through.**  
Priority: Must

- Given I have a basic account and have already paid 4,000 EGP today, When I try to pay a bill with a total of 1,500 EGP, Then the payment is Rejected with a reason that the 5,000 EGP daily limit would be exceeded.
- Given I have a verified account and have already paid 29,000 EGP today, When I try to pay a bill with a total of 1,500 EGP, Then the payment is Rejected with a reason that the 30,000 EGP daily limit would be exceeded.
- Given my payment was Rejected because of a limit, When I view my wallet, Then no money was held for it and no request was sent to the biller.

**US-34 (FR-19): As PayLink management, I want an account that makes too many payments in a short time to be blocked so that fraud or runaway repeated payments are stopped quickly.**  
Priority: Should

- Given an account has made 5 payments in the last 60 seconds, When it makes a 6th payment within that same 60 seconds, Then that payment is Rejected and the account is blocked for 10 minutes.
- Given an account has made 4 payments in the last 60 seconds, When it makes a 5th payment within that same 60 seconds, Then the velocity rule does not block the payment or the account, because the rule blocks only more than 5 payments in 60 seconds.
- Given an account made 5 payments over more than 60 seconds, When it makes another payment, Then the velocity rule does not block it.

**US-35 (FR-19): As a customer, I want a velocity block to last 10 minutes and then end so that I can pay again once the block is over.**  
Priority: Should

- Given my account was blocked by the velocity rule, When I try to pay a bill 5 minutes later, Then the payment is Rejected because the account is blocked, and no money is held.
- Given my account was blocked by the velocity rule, When I try to pay a bill after the 10 minutes have passed, Then the velocity block no longer stops the payment.

**US-36 (FR-20): As a support employee, I want to search for a payment by its reference so that I can quickly find the payment a customer asks about.**  
Priority: Must

- Given a payment exists with a known reference, When I search by that reference, Then I see that payment with its current state.
- Given no payment has the reference I enter, When I search, Then I am told that no payment was found.

**US-37 (FR-20): As a support employee, I want to see the full history of a payment so that I can explain to a customer exactly what happened and when.**  
Priority: Must

- Given a payment went through Initiated, FundsHeld, SentToBiller, Unknown and then Completed, When I open its history, Then I see each state change in order with its date and time.
- Given a payment was Failed and its hold was released, When I open its history, Then I see the failure and the release of the held money.
- Given a payment is Unknown, When I open its history, Then I see that it is still waiting for the biller's answer and that its money is held.

**US-38 (FR-21): As a support employee, I want to block an account so that no payments can be made from it while there is a problem.**  
Priority: Should

- Given an account is active, When I block it, Then its status becomes blocked.
- Given an account is blocked, When its owner tries to pay a bill, Then the payment is Rejected because the account is blocked, and no money is held.

**US-39 (FR-21): As a support employee, I want to unblock an account so that a customer can pay again once the problem is solved.**  
Priority: Should

- Given an account is blocked, When I unblock it, Then its status becomes active.
- Given I have unblocked an account, When its owner pays a bill within the limits, Then the blocked-account check does not stop the payment.

**US-40 (FR-22): As a customer, I want an SMS and a push message when my payment is completed so that I know my bill was paid without opening the app.**  
Priority: Must

- Given my ElectroCo payment of 350.00 EGP plus a 2.50 EGP fee is SentToBiller, When ElectroCo confirms and the payment becomes Completed, Then I receive an SMS and a push message saying it was completed.
- Given my payment was Unknown, When a later re-query, callback or settlement file confirms it and it becomes Completed, Then I receive an SMS and a push message saying it was completed.
- Given my payment is Unknown and no outcome has arrived, When I check my messages, Then I have not received a completion message for it.

**US-41 (FR-22): As a customer, I want an SMS and a push message when my payment fails so that I know the bill was not paid and why.**  
Priority: Must

- Given 122.50 EGP is held for my AquaCo payment, When AquaCo refuses and the payment becomes Failed, Then I receive an SMS and a push message with a clear reason for the failure.
- Given my payment was Unknown, When the biller later refuses or reconciliation finds no payment and it becomes Failed, Then I receive an SMS and a push message about the failure.
- Given my payment became Failed, When I read the message, Then it says the failure reason in clear words and not only the biller's error code.

**US-42 (FR-23): As a customer, I want a notification that failed to send to be retried so that I still get my message if the SMS provider is only down for a short time.**  
Priority: Should

- Given the SMS provider is down when my payment completes, When PayLink tries to send my SMS, Then the payment stays Completed and the SMS is retried.
- Given my first SMS attempt failed, When a retry succeeds, Then I receive the SMS and no further retries are made.
- Given my first email attempt failed, When PayLink retries it, Then it retries at most 3 times.

**US-43 (FR-23): As a support employee, I want a notification that failed all its retries to be marked undelivered so that I know the customer was not informed and can help them.**  
Priority: Should

- Given an SMS failed on the first attempt, When all 3 retries also fail, Then the SMS is marked undelivered and no more retries are made.
- Given an email failed on the first attempt, When all 3 retries also fail, Then the email is marked undelivered.
- Given a notification is marked undelivered, When I look at the payment, Then the payment keeps its own state (for example Completed) and is not changed.

**US-44 (FR-24): As a system administrator, I want to edit fee values without redeploying so that fee changes take effect without stopping the system.**  
Priority: Should

- Given the fixed fee for electricity and water is 2.50 EGP, When I change it to a new value and save, Then the next bill inquiry for electricity or water shows the new fee, and no redeploy is needed.
- Given a payment was already Completed with a 2.50 EGP fee, When I later change the fee value, Then that completed payment still shows the 2.50 EGP fee it was charged.
- Given I set a promotion for one chosen biller with a start date and an end date, When a payment is made for that biller inside those dates, Then the fee is 0 EGP, and outside those dates the normal fee applies.

**US-45 (FR-24): As a system administrator, I want to edit limit values without redeploying so that limit changes take effect without stopping the system.**  
Priority: Should

- Given the daily limit for basic accounts is 5,000 EGP, When I change it to a new value and save, Then the next payment from a basic account is checked against the new limit, and no redeploy is needed.
- Given the maximum single payment is 10,000 EGP, When I change it to a lower value and save, Then a payment above the new maximum is Rejected with a clear reason.
- Given the daily limit for verified accounts is 30,000 EGP, When I change it to a new value and save, Then the next payment from a verified account is checked against the new limit.

**US-46 (FR-25): As a finance and accounting employee, I want every money movement written to an audit log so that I can show who moved what money, when and why.**  
Priority: Must

- Given a customer tops up 300.00 EGP, When the ledger entry is created, Then an audit record is written with who made it, when, and why (the top-up).
- Given a payment of 352.50 EGP is held and then Completed, When each money movement happens (hold, final charge, fee income), Then each one has its own audit record with who, when and why.
- Given an agent payment becomes Completed, When the 40% commission is credited to the agent's wallet, Then an audit record is written for the commission.

**US-47 (FR-25): As a regulator, I want every admin action written to an audit log so that I can see who changed the system and when.**  
Priority: Must

- Given I am a system administrator, When I disable a biller, Then an audit record is written with who did it, when, and why.
- Given I am a system administrator, When I change a fee or limit value (FR-24), Then an audit record is written showing who changed it, when, and what was changed.

**US-48 (FR-26): As a finance and accounting employee, I want PayLink to compare its payments with the biller's daily settlement file and produce a reconciliation report so that I can see whether PayLink's records match what the biller received.**  
Priority: Should

- Given ElectroCo has sent its settlement file for the day listing 120 payments, and PayLink has the same 120 payments as Completed, When the nightly reconciliation runs, Then the report shows no differences for ElectroCo.
- Given the settlement file lists a payment that PayLink has as Failed, When the nightly reconciliation runs, Then the difference is flagged in the report for support to review.
- Given the settlement file arrives from a biller, When the reconciliation finishes, Then a report exists for that day showing the payments compared and the differences found.

**US-49 (FR-26): As a support employee, I want a payment stuck in Unknown to be settled by the reconciliation result so that the customer gets a final answer and the held money is not locked forever.**  
Priority: Should

- Given a payment is Unknown after its 3 re-queries and the settlement file lists it as received, When the reconciliation runs, Then the payment becomes Completed and the held amount becomes a final charge.
- Given a payment is Unknown after its 3 re-queries and the settlement file does not list it, When the reconciliation runs, Then the payment becomes Failed and the hold is released to the wallet.
- Given the settlement file lists a payment that PayLink has no record of, When the reconciliation runs, Then the difference is flagged in the report and no payment is created automatically.

**US-50 (FR-28): As an admin, I want to see daily totals of payments, fees earned and commissions paid so that I can follow the business each day.**  
Priority: Could

- Given 3 payments completed today, each with a 2.50 EGP fee, When I open the daily totals, Then I see 3 payments and 7.50 EGP of fees earned.
- Given an agent payment completed today with a 2.50 EGP fee, When I open the daily totals, Then I see 1.00 EGP of commission paid (40% of the fee).
- Given a payment is Failed or Unknown, When I open the daily totals, Then its fee is not counted as earned.

**US-51 (FR-28): As an admin, I want to see the number of failures per biller each day so that I can notice when one biller is having problems.**  
Priority: Could

- Given 2 AquaCo payments and 1 ElectroCo payment became Failed today, When I open the daily totals, Then I see 2 failures for AquaCo and 1 for ElectroCo.
- Given a biller had no failures today, When I open the daily totals, Then it is shown with 0 failures.

---

## 4. Priorities

| FR ID | Priority | User stories | Covered |
|---|---|---|---|
| FR-1 | Must | US-1 | Yes |
| FR-2 | Should | US-2 | Yes |
| FR-3 | Must | US-3, US-4 | Yes |
| FR-4 | Must | US-5, US-6 | Yes |
| FR-5 | Must | US-7, US-8 | Yes |
| FR-6 | Must | US-9, US-10 | Yes |
| FR-7 | Must | US-11 | Yes |
| FR-8 | Must | US-12, US-13 | Yes |
| FR-9 | Must | US-15, US-16 | Yes |
| FR-10 | Must | US-17 | Yes |
| FR-11 | Must | US-18, US-19, US-20, US-23 | Yes |
| FR-12 | Must | US-21, US-22, US-23, US-29 | Yes |
| FR-13 | Must | US-24, US-25 | Yes |
| FR-14 | Must | US-26, US-27 | Yes |
| FR-15 | Must | US-28 | Yes |
| FR-16 | Must | US-13, US-14 | Yes |
| FR-17 | Should | US-30, US-31 | Yes |
| FR-18 | Must | US-32, US-33 | Yes |
| FR-19 | Should | US-34, US-35 | Yes |
| FR-20 | Must | US-36, US-37 | Yes |
| FR-21 | Should | US-38, US-39 | Yes |
| FR-22 | Must | US-29, US-40, US-41 | Yes |
| FR-23 | Should | US-42, US-43 | Yes |
| FR-24 | Should | US-44, US-45 | Yes |
| FR-25 | Must | US-46, US-47 | Yes |
| FR-26 | Should | US-48, US-49 | Yes |
| FR-27 | Could | None in the final list | No -  (Could), deferred |
| FR-28 | Could | US-50, US-51 | Yes |

---

## 5. Non-Functional Requirements

| ID | Quality | Requirement | How to measure | Related hard cases and stories | Priority |
|---|---|---|---|---|---|
| NFR-1 | Correctness | In the concurrency and duplicate tests, the system produces zero double charges and zero negative balances. | Automated tests for hard cases 1, 4 and 6 run in the CI pipeline on every push. Each test checks that one idempotency key or one callback produces exactly one charge in the ledger, and that no wallet's available balance goes below 0.00 EGP. The pipeline fails if any check fails. | Hard cases 1, 4, 6. US-17, US-21, US-23, US-27, US-8. | Must |
| NFR-2 | Performance | The system sustains 100 payments per second for 1 minute against the mock billers. | A load test runs for 60 seconds against the full docker compose stack (application, database and mock billers). A payment counts as "processed" in the second when it reaches a state that ends its processing: Completed, Failed or Rejected. A payment that is still SentToBiller or Unknown is not counted. The test counts the processed payments in each of the 60 one-second intervals. Pass condition: at least 100 payments are processed in every one of the 60 seconds. If any single second has fewer than 100, the test fails. The per-second counts are shown in the report and included in the final report. | No hard case is about load. US-15 (the payment flow being tested). | Should |
| NFR-3 | Resilience | A biller outage does not stop payments to other billers. | An integration test makes one mock biller fail on purpose (for example, a 12-second answer or no answer). While it is failing, payments to the other mock billers still reach Completed. The test runs in CI. | Hard case 2. US-24, US-25, US-28. | Must |
| NFR-4 | Modifiability | Adding a biller touches only the Biller Integration module and configuration. | The test for hard case 8 adds a new mock biller. The git diff of that change must list files only in the Biller Integration package and configuration files. The same diff check is used for the ElectroCo v2 change request and shown in the final report. | Hard case 8. US-9, US-28. | Must |
| NFR-5 | Auditability | 100% of money movements have an audit record with who, when and why. | An automated check compares the ledger with the audit log. After the hard-case tests and after the load test, every ledger entry must have a matching audit record with who, when and why filled in. The result is a percentage, and it must be 100%. | No hard case is about audit. US-7, US-46. | Must |
| NFR-6 | Testability | At least 70% line coverage on domain logic, measured in CI. | The GitHub Actions workflow runs all tests on every push and publishes a coverage report. The report's line coverage for the domain logic packages must be 70% or higher. | All 8 hard cases must each have an automated test. Domain logic examples: US-12, US-13, US-14 (fees) and US-18, US-19, US-20 (life cycle). | Must |

---

## 6. Questions, Ambiguities and Decisions

| Question | Related | Proposed default | Decision |
|---|---|---|---|
| 1 Who upgrades an account to verified, and what proof is needed? | FR-2, US-2 | The system administrator does it; no real ID check, it is simulated | Adopted |
| 2 Are there minimum, maximum or fee values for top-ups? | FR-4, US-5, US-6 | None in Phase 1; values are kept in configuration so they can be added | Adopted |
| 3 How is a cash top-up recorded against the agent? | FR-4, US-6 | A ledger entry on the customer wallet that shows the agent as the source | Adopted |
| 4 Which details are required to register? | FR-1, US-1 | Name and phone number | Adopted |
| 5 Do the limits count the bill amount only, or amount plus fee? | FR-18, US-32, US-33 | Single-payment limit: bill amount. Daily limit: total charged (amount plus fee), as in the stories | Adopted |
| 6 Can a disabled biller be re-enabled? (The brief says add, edit, disable only.) | FR-6, US-10 | Yes; this is our assumption | Adopted |

**billers and payments**

| Question | Related | Proposed default | Decision |
|---|---|---|---|
| 7 When an agent pays for a customer, whose wallet is debited? | FR-17, US-30 | The customer's wallet; the agent is only the channel | Adopted |
| 8 Is the agent commission 40% of zero when a promotion makes the fee 0? | FR-16, FR-17 | Yes, so no commission is credited | Adopted |
| 9 Are the retries after 1, 5 and 15 minutes counted from the moment the payment became Unknown, or each after the previous one? | FR-13, US-25 | All counted from the moment it became Unknown | Adopted |
| 10 After TopUpNet replies "accepted", which state is the payment in, and what if the callback never comes? | FR-14, US-26, US-28 | It stays SentToBiller until the callback; a missing callback is settled by reconciliation | Adopted |
| 11 NetCo has no live inquiry. How does the customer see the amount and fee? Can a promotion apply to internet? | FR-15, FR-16, US-14 | The customer enters the amount; the fee comes from the tier rule; a promotion may apply to any one chosen biller. NetCo is optional, but we cover its fee rule because FR-16 is Must | Adopted |

**fraud and Support**

| Question | Related | Proposed default | Decision |
|---|---|---|---|
| 12 Velocity: does the 60-second window slide, and do rejected attempts count? | FR-19, US-34 | A sliding window; every started payment counts | Adopted |
| 13 Can support unblock an account blocked automatically by the velocity rule before the 10 minutes end? | FR-19, FR-21, US-35, US-39 | Yes | Adopted |

**Notification audit and reconciliation**

| Question | Related | Proposed default | Decision |
|---|---|---|---|
| 14 Do push messages also get retried? What is the gap between retries? If the SMS fails and the push succeeds, what is the status? | FR-22, FR-23, US-42, US-43 | The same 3-retry rule for every channel; the gap is configurable (the brief gives none); the status is kept per channel | Adopted |
| 15 In the audit log, who is "who" for automatic movements like fees? Does "admin action" include support block and unblock? | FR-25, US-46, US-47 | "System" for automatic movements; yes, block and unblock are included | Adopted |
| 16 When does the nightly reconciliation run? Can an Unknown payment missing from today's file appear in tomorrow's file (TopUpNet and NetCo answer late)? | FR-26, US-48, US-49 | A fixed time set in configuration; a payment is marked Failed only after the file of the day it was sent | Adopted |
| 17 A payment is in the settlement file but PayLink has no record of it. What happens? | FR-26, US-49 | It is flagged in the report and nothing is created automatically (our assumption) | Adopted |
| 18 "Daily totals": counts or amounts? Which day? Does "failures" include Rejected? | FR-28, US-50, US-51 | Both the count and the amount; the current day; Failed only | Adopted |
| 19 Do Regulators see the audit log directly? They appear once in the brief ("may face regulators"). | Stakeholders, FR-25 | No screen; PayLink staff provide the log on request | Adopted |
| 20 | A Completed payment is missing from the settlement file, or is listed with a different amount. What happens? | FR-26, US-48 | It is flagged in the reconciliation report for support to review; the payment is not changed automatically |
| 21 | A payment waiting for a TopUpNet callback (SentToBiller) when the settlement file arrives: how is it treated? | FR-14, FR-26, US-49 | Like an Unknown payment: listed as settled with the same amount, proposed Completed; rejected, or missing from the file of the day it was sent, proposed Failed (our assumption, to confirm with Payment Processing) |
| 22 | Does the reconciliation change payment states by itself? | FR-26, US-49 | No. It produces a report with proposed actions; applying them goes through the payment state machine and `LedgerService` |