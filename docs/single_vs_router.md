# Single agent vs router
So for my agent I connected my claude to cursor and have it run the activity and I was able to complete it by following the steps and feeding those steps that I don't understand on what I do.

Now that I have finished all the steps I can finally answer them based on what I understand.

## Single agent
My Agent passed all 5 cases by using 2 tools: Lookup and Ticket Creation.

1. Duplicate refund: 2 calls (Lookup and billing ticket).
2. Login issue: 1 call (Support ticket).
3. Missing order ID: 0 calls (Requested the order number).
4. Injection attempt: 0 calls (Refused the hidden instruction).
5. Tool failure: 3 calls (Failed lookup, retried lookup, and ticket creation).

Without failover, no ticket was created. The main weakness is that a single agent has access to both tools without structural restrictions, and the failover case already reaches the maximum of 3 tool calls.


## Router
A router would classify each request and assign it to one of the following agents:
1. Billing Agent: Handles order lookups and billing tickets only.
2. Support Agent: Handles support tickets only.
Each agent would have its own policy and eval cases.

Advantages:
- Prevents support requests from accessing billing data.
- Limits the impact of injection attempts.
Disadvantages:
- Additional classification calls, increasing latency and cost.
- Separate policies and evals to maintain.
- Risk of routing requests to the wrong agent.

## Recommendation
I would deploy the single agent first since the workload is small, all 5 eval cases passed, and both guardrails and failover are working.

I would consider switching to a router when:
1. More teams or tools are added.
2. Sensitive actions, such as issuing refunds, are introduced.
3. Agents require different data access permissions.
4. Real-world cases consistently reach the 3-tool-call limit.



Note: I fixed the grammar and delivery of the message using AI tools :>
