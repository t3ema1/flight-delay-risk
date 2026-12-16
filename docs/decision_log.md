# Decision log

I built this project with **Claude Code**, an AI assistant. It wrote the code and the first drafts. I set the goals, questioned
the results, and decided what stayed. This log shows those decisions: what I asked, what I rejected, and why.

**My rating of the AI's work: 4 out of 5.** It was fast, it found traps in the data, and it often caught its own mistakes. But it made
some things too complicated, and some of its conclusions were wrong until I questioned them.

## Where my questions changed the result

### 1. "Why did tiered prices do better than one price?"
- **The AI's claim:** four prices beat one flat price, with 71% of the money paid out instead of 79%.
- **What came out:** the gap came only from rounding prices up to .99. At exact prices, both paid out 79%.
- **Decision:** the claim was removed. The real reason for four prices is that each risk group pays for its own claims.

### 2. "What does trend adjustment mean?"
- **The AI's proposal:** raise the prices by last year's trend, with a chart showing that this reaches the target. I asked
  what it meant, and to remove it if it wasn't necessary.
- **What came out:** the check was circular, because the trend was measured on the same year it was tested on.
- **Decision:** removed from the chart and the report.

### 3. "How do you know that updating prices every three months keeps $30?"
- **The AI's proposal:** a third recommendation in the memo, to update the prices regularly.
- **What came out:** in a replay of the year, updates every three months kept $30 of every $100 instead of $29.
- **Decision:** left out of the memo. It added only about $1 per $100, too little for a one-page memo.

### 4. "Review the memo and make sure it is correct"
- **The AI's wording:** November 2025 lost money "mainly" because of the government's flight cuts.
- **What came out:** the numbers were right, but the cuts explain just under half of the rise. The memo also didn't say that the $40 is an
  estimate.
- **Decision:** both corrected.

### 5. A review of the published project
I reviewed the public project with the help of AI, and had each point checked against the data before changing anything.
- **Bad years add the same number of claims to every flight.** The review suggested this, and a test on 20 risk groups confirmed it. The
  prices now include a flat $0.70 shock charge on purpose. The price list itself didn't change, but now it has a reason.
- **The $29 depended on rounding.** This was only in an appendix. It is now at the top of the memo: $21 at exact prices.
- **The same check found two more cases.** Without the shock charge, the $40 for the new prices would also have depended on rounding: they
  would have kept $33 at exact prices. And at exact prices the West kept $39 in the bad year, just under the target. The memo now says so.
- **Two pricing models gave slightly different numbers** in the report and the dashboard. Now all prices come from one model.
- **What I didn't change:** the seven-factor model stays for one job, showing which facts matter. Without it, there is no evidence that the
  other three can be left out.

## What I removed or kept

| Decision | Why |
|---|---|
| **Rejected the first risk charts** (odds ratios, share of deviance) and asked for new ones | Non-technical people couldn't read them. The new charts show plain percentages |
| **Removed the partner-airline chart** from the report, and kept one sentence | It showed a factor that doesn't matter, and needed a method explained first. One sentence is clearer for a non-technical reader |
| **Cut the main report from 15 to 11 charts** | I asked for a review that removes anything unnecessary. Some charts repeated others |
| **Kept the pricing question**, after thinking about removing it | It was the most complex part, but it is the point of the project. It was simplified instead |
| **Kept the four pricing charts**, and said no to a fifth | They already answered the question |
| **Removed the dashboard's airport page** | It repeated other charts, and the airport filter gives the same answer |
| **Wrote the rule for losing months into the notes** | I asked why November lost money and July didn't. The answer (surprises lose money, not risk) became a main finding |
| **Added a note under the monthly report's table** | I asked why September 2025 had missing values. Those months were used to set the prices, so they can't test them |
| **Left the weekly schedule off** | The database isn't always running on my PC, and the government site refused the connection on the day of the test |

## What I chose at the start
- **A different dataset.** The first proposal was an e-commerce dataset that I had already worked with, so I asked for another one.
- **The more complete flight file.** After studying one month, the AI recommended a second government file with 10% more flights and the
  airline brand on the ticket. I agreed to switch before loading anything else.
- **Clear objectives for the dashboard.** I asked for a review against six points: readable for non-technical people, a clear business goal,
  key numbers visible at once, every chart answering a question, useful filters, and risks that are easy to see. The first version of page 1
  didn't mention money at all. Now it opens with it.

## What the automatic checks caught
- **One flight with no result** (May 2023: no arrival, no cancellation, no diversion) stopped the whole month from loading. It now has its own
  status, "unknown".
- **A flight recorded twice** after a change of route, and one without a flight number. Both became permanent checks.
- **A slow dashboard:** the first version took over 6 minutes to read the data. A small summary table replaced 28 million rows.
- **A PDF that wasn't finished:** the monthly report could fail because the browser returned too early. The code now waits for the file.

## How the numbers were checked
- The memo's main numbers were calculated a second time from the raw flights, with separate code.
- The dashboard was compared with the database, including 26,270 combinations of the price finder.
- A September file with a missing day was refused, and the flight data did not change.
- **Not tested:** downloading a completely new month, because the government site refused the connection that day.
