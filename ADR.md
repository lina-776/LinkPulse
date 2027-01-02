# Architecture Decision Records

Decisions for analytics and deployment. Other members can add theirs.

## 1. Look up the country in the background with QStash

**Context:** Asking ipwho.is during a redirect would make the visitor wait.

**Decision:** The redirect sends a message to Upstash QStash, which calls our worker to look up the country.

**Alternative:** Look up the country inside the redirect. Simpler, but slower.

**Consequences:** The country appears a few seconds later. We depend on an external service, and the worker must be reachable from the internet.

## 2. Keep creating the click during the redirect

**Context:** The click record and click limit logic already worked.

**Decision:** Save the click as before, then let the worker fill in only the country.

**Alternative:** Create the whole click in the worker.

**Consequences:** Click limits are unchanged and repeated messages cannot create duplicates. Browser, device and operating system detection still runs during the redirect, unlike the team guide's recommendation.

## 3. Publish after the transaction and accept missed lookups

**Decision:** Send the message after the database transaction, with a short timeout. A failure is logged and the redirect continues.

**Alternative:** A transactional outbox that stores unsent messages and retries.

**Consequences:** Less code. If sending fails, that click keeps an empty country.

## 4. Do not store visitor IP addresses

**Decision:** The IP is sent in the QStash message and only the country is saved.

**Consequences:** Less personal data in our database. The IP still passes through QStash and ipwho.is.

## 5. Check who is calling the worker

**Decision:** The worker verifies the QStash signature, including the worker URL.

**Consequences:** Unsigned requests are rejected. The signing keys and URL must be configured correctly.

## 6. Trust a fixed number of proxies

**Context:** Visitors can forge the `X-Forwarded-For` header.

**Decision:** Read the address at a fixed position from the end, set by `TRUSTED_PROXY_COUNT` (3 on Render).

**Consequences:** A forged address was ignored in our test. The number must be checked again if the hosting changes.

## 7. Separate live and test databases

**Decision:** One Neon project for the live app and another for the concurrency test.

**Consequences:** Tests cannot touch live data.
