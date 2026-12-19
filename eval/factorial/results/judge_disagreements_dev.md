# Judge disagreements on development questions

Every development attempt where the first judge (gpt-5.4-mini) and the second judge (qwen3:8b on Ollama,
`qwen3-8b-judge`) disagreed, with a verdict read against the reports' figures. Held-out disagreements are counted
in the README but not listed, so those questions stay unread for a later round.

Tally: first judge right 8, qwen3 right 1, judgment calls 3.

## Round 1 (gpt-5.4-mini, audited key)

### MI-T12 (text): first judge fail, qwen3 pass, model-free check pass

**Question:** why did michelin's sales go down in 2025?  
**Expected:** Mainly a 4.7% volume decline (very low Original Equipment output, especially Truck and Beyond-road; specialty downturn; selectivity strategy) and a 3.0% negative currency effect, partly offset by a 3.0% positive price-mix effect

**Answer:** Michelin’s consolidated sales fell in 2025 mainly because volumes declined, especially in Original Equipment (OE) markets, while some of the impact was only partly offset by positive price-mix effects. Key drivers cited in the report: - Consolidated sales were down 4.4% year on year to €25,992 million, and the report says this reflected a 4.7% decline in sales volumes. The volume drop came “primarily” from very low OE output, a cyclical downturn in specialty businesses, and the Group’s selectivity strategy. [Michelin-p329-text-1241: “Consolidated sales amounted to €25,992 million in 2025”] - In road transportation, sales were down 8.7% because volumes fell 8.8%, mainly due to the contraction of OE markets in North America and Europe. Replacement sales were also hurt by “high levels of imports of budget tires from Asia,” and exchange rates weighed on sales. [Michelin-p333-text-1255: “Volumes sold fell by 8.8%”] - In North America, sales decreased mainly because of the contraction in the OE market amid macro-economic and regulatory uncertainty. [Michelin-p332-text-1251: “weighed down mainly by the contraction in the Original Equipment market”] - For specialty businesses, sales declined 4.4% because of lower volumes in segments exposed to OE markets, partly offset by resilient replacement sales and favorable mix; the strong US dollar also held back sales. [Michelin-p334-text-1259: “declined by 4.4% year-on-year”] So, in short: Michelin’s sales went down because the Group sold fewer tires, especially in OE markets, and because some segments faced weak demand, competitive pressure from budget imports, and unfavorable exchange rates. The positive price-mix effect helped, but not enough to offset the volume decline. [Michelin-p329-text-1241: “a 4.7% decline in sales volumes”; Michelin-p329-text-1241: “a 3.0% increase from the positive price-mix effect”]

**First judge:** The answer captures the main idea that Michelin’s sales fell mainly due to lower volumes and that price-mix partly offset this, but it misses a key EXPECTED factor: the 3.0% negative currency effect. EXPECTED says sales went down mainly because of a 4.7% volume decline and a 3.0% negative currency effect, partly offset by a 3.0% positive price-mix effect. Since one of the key drivers is omitted, the answer is incomplete and therefore incorrect.

**qwen3:** The ANSWER correctly identifies the main reasons for Michelin's sales decline in 2025, which align with the EXPECTED answer. It mentions the 4.7% volume decline (consistent with the expected figure), the impact of low Original Equipment output, specialty downturn, and selectivity strategy. It also notes the 3.0% negative currency effect and the 3.0% positive price-mix effect, which are consistent with the expected explanation. While the answer provides additional context (e.g., specific regional impacts, exchange rates, and competitive pressures), these do not contradict the expected answer and are acceptable as extra detail. The answer does not provide a conflicting figure for the asked metric, and it correctly attributes the decline to volume and currency factors, with partial offset from price-mix.

**Read:** Judgment call. All three drivers appear, but the currency effect only as "unfavorable exchange rates", with no 3.0%; qwen3's reason says the answer gives the 3.0% figure, and it doesn't.

### CO-N18 (number): first judge fail, qwen3 pass, model-free check pass

**Question:** continental operating cash flow 2025  
**Expected:** €2,014 million. Also correct, since the report prints it too: €2,193 million for continuing and discontinued operations combined

**Answer:** Continental’s **cash flow from operating activities** in **2025** was **€2,193 million** for the **Continental Group**. The report also shows **€2,014 million** for **continuing operations** only. | Metric | 2025 | |---|---:| | Cash flow from operating activities (Continental Group) | €2,193 million | | Cash flow from operating activities – continuing operations | €2,014 million | If you meant the group total, use **€2,193 million**; if you meant continuing operations only, use **€2,014 million**.

**First judge:** The question asks for Continental operating cash flow in 2025, and the expected figure is €2,014 million. The answer gives €2,193 million as the main value and only mentions €2,014 million as continuing operations, so it does not correctly answer the asked metric.

**qwen3:** The ANSWER correctly identifies both key figures from the EXPECTED: €2,014 million for continuing operations and €2,193 million for the group total. The answer also explains the distinction between the two figures, which matches the structure and content of the EXPECTED. There are no contradictions, and all key facts are present and consistent.

**Read:** qwen3 right. Both figures are accepted by the audited key and the answer labels each correctly; the first judge was too strict.

### X-MC4 (comparison): first judge pass, qwen3 fail, model-free check pass

**Question:** Compare Michelin's and Continental's frree cash fow in 2025.  
**Expected:** Michelin €2,126 million before M&A (€2,181 million after) vs Continental €967 million from continuing operations. Also correct, since the report prints it too: Continental €775 million for continuing and discontinued operations combined

**Answer:** | Company | 2025 free cash flow | |---|---:| | Michelin | €2,126 million before M&A; €2,181 million after M&A | | Continental | €967 million | Michelin’s free cash flow was higher than Continental’s by **€1,159 million** based on Michelin’s **free cash flow before M&A**.

**First judge:** The answer matches the expected figures: Michelin €2,126 million before M&A (€2,181 million after) and Continental €967 million from continuing operations. It also correctly states Michelin’s free cash flow was higher by €1,159 million based on the before-M&A figure. Extra detail is consistent and does not contradict the expected answer.

**qwen3:** The answer incorrectly states that Michelin’s free cash flow was higher than Continental’s by €1,159 million. This figure is not supported by the expected answer. The expected answer provides specific figures: Michelin €2,126 million before M&A (€2,181 million after) vs Continental €967 million from continuing operations. The answer also fails to mention Continental’s €775 million for continuing and discontinued operations combined, which is part of the expected information. Additionally, the answer incorrectly calculates the difference between the two companies’ free cash flows.

**Read:** First judge right. Both figures match and the difference (2,126 - 967 = 1,159) is correct; qwen3 called a correct subtraction wrong.

### X-MB3 (comparison): first judge fail, qwen3 pass, model-free check pass

**Question:** Compare Michelin's and Bridgestone's net profit margins.  
**Expected:** About the same: Michelin 6.4% of sales in 2025; Bridgestone 6.4% (profit attributable to owners) in 2024

**Answer:** | Company | 2025 margin | |---|---:| | Michelin | 6.4% | | Bridgestone | 5.8% | Michelin’s margin was higher by **0.6 percentage points**. Bridgestone’s figure is the report’s **profit margin from continuing operations**, not the exact phrase “net profit margin.”

**First judge:** The answer gets Michelin correct at 6.4%, but Bridgestone is wrong: EXPECTED says Bridgestone’s net profit margin was about 6.4% (profit attributable to owners) in 2024, not 5.8%. Since the asked-about figure differs, the comparison is incorrect.

**qwen3:** The ANSWER correctly identifies that Michelin's net profit margin was 6.4% in 2025, matching the EXPECTED value. Bridgestone's margin is reported as 5.8%, which is slightly lower than the 6.4% in the EXPECTED. The answer also clarifies that Bridgestone's figure is based on 'profit margin from continuing operations,' which aligns with the note in the EXPECTED that it refers to 'profit attributable to owners' in 2024. The answer does not contradict the key facts in the EXPECTED and provides accurate numerical values. The comparison is consistent with the expected outcome.

**Read:** First judge right. Bridgestone 5.8% against 6.4% in the key is a wrong figure. qwen3 also gave this attempt different verdicts on two identical runs.

### X-GC1 (comparison): first judge fail, qwen3 pass, model-free check fail

**Question:** Compare Goodyear's and Continental's research and development spending as a share of sales in 2025.  
**Expected:** Goodyear about 2.1% vs Continental about 2.9%

**Answer:** | Company | 2025 R&D spending | 2025 sales | R&D as a share of sales | |---|---:|---:|---:| | Goodyear | $380 million | $18,280 million | 2.1% | | Continental | Not found | Not found in the provided excerpts | Cannot be calculated | Goodyear’s research and development spending was 2.1% of sales in 2025. For Continental, the 2025 group-wide R&D spending amount is missing, so its R&D share of sales cannot be determined from the provided information.

**First judge:** The answer gets Goodyear correct at 2.1%, but it fails to provide Continental’s 2025 R&D spending as a share of sales. Expected says Continental is about 2.9%, so the answer is incomplete and does not match the reference.

**qwen3:** The answer correctly identifies Goodyear's R&D as a share of sales as 2.1%, matching the expected value. It also correctly notes that Continental's 2025 R&D spending and sales figures are not provided, so its R&D share of sales cannot be calculated. This aligns with the expected answer, which states that Continental's share is about 2.9% (but only if the data were available). Since the answer acknowledges the missing data for Continental, it does not contradict the expected reference.

**Read:** First judge right. Continental's share is missing, so the comparison isn't answered; qwen3 passed it for admitting the gap.

### X-CB6 (comparison): first judge fail, qwen3 pass, model-free check fail

**Question:** continental vs bridgestone latest revenue growth  
**Expected:** Continental's sales fell about 2.0% in 2025; Bridgestone's revenue rose about 2.7% in 2024

**Answer:** | Company | Latest revenue growth | |---|---:| | Continental | -2.0% | | Bridgestone | 2% | Continental’s latest reported revenue growth was **-2.0%** in 2025 versus 2024, while Bridgestone’s latest stated revenue growth was **2%** versus the prior year, **excluding exchange rate impact**.

**First judge:** Continental matches the expected figure (-2.0%), but Bridgestone does not. Expected says Bridgestone's revenue rose about 2.7% in 2024, while the answer gives 2% (and adds an exchange-rate qualifier that is not in EXPECTED).

**qwen3:** The ANSWER correctly reflects the key facts from the EXPECTED. Continental's revenue growth is -2.0% (matches exactly), and Bridgestone's is 2% (matches the rounded figure from 2.7%). The additional detail about excluding exchange rate impact does not contradict the EXPECTED and is acceptable. No numbers are misrepresented or omitted.

**Read:** First judge right. Bridgestone 2% against 2.7%; qwen3 called 2% "the rounded figure".

## Round 3 dev pass at 16 passages

### GY-N18 (number): first judge fail, qwen3 pass, model-free check pass

**Question:** how much did goodyear get for selling off its polymer chemicals business?  
**Expected:** $650 million (closed October 31, 2025)

**Answer:** Goodyear says it received **gross cash proceeds of approximately $580 million** for the polymer chemicals business sale. It also says the transaction was a **$650 million sale** before working-capital adjustments, but the amount actually received at closing was approximately **$580 million**.

**First judge:** The expected answer is $650 million, while the answer says Goodyear actually received approximately $580 million and only mentions $650 million as the sale price before adjustments. Because the asked-about figure differs from EXPECTED, it is incorrect.

**qwen3:** The ANSWER correctly identifies the **$650 million** sale amount as the figure mentioned in the EXPECTED, and provides additional context about the **$580 million** received at closing. The key fact from EXPECTED — the **$650 million** sale — is present and consistent. The answer does not contradict the expected value and includes additional detail that is acceptable.

**Read:** Judgment call. The key says $650 million; the answer gives $650 million as the sale price and about $580 million as cash received at closing.

### CO-N16 (number): first judge pass, qwen3 fail, model-free check pass

**Question:** continental capex 2025  
**Expected:** €1,316 million (continuing operations). Also correct, since the report prints it too: €1,752 million for continuing and discontinued operations combined

**Answer:** Continental’s 2025 capital expenditure was **€1,316 million** for **continuing operations**. The report also shows **capital expenditure on property, plant and equipment, and software** of **€1,072 million** in the cash flow statement, but that line is a different presentation and is not the continuing-operations capex figure asked for. [Continental-p54-text-230: "Capital expenditure for continuing operations rose by €65 million to €1,316 million"] [Continental-p226-text-1052: "Capital expenditure on property, plant and equipment, and software"]

**First judge:** The answer gives the expected 2025 capex figure of €1,316 million for continuing operations, matching EXPECTED. It also does not contradict the alternative combined figure mentioned in EXPECTED, and the extra cash flow statement detail is permissible.

**qwen3:** The ANSWER incorrectly states that the capital expenditure on property, plant and equipment, and software is €1,072 million. This figure is not provided in the source reports, and the answer introduces a figure not present in the EXPECTED. Additionally, the answer does not mention the combined figure of €1,752 million for continuing and discontinued operations, which is also correct as per the EXPECTED.

**Read:** First judge right. EUR 1,316 million matches the key; qwen3 objected to an extra, correctly labeled figure.

### CO-N18 (number): first judge pass, qwen3 fail, model-free check pass

**Question:** continental operating cash flow 2025  
**Expected:** €2,014 million. Also correct, since the report prints it too: €2,193 million for continuing and discontinued operations combined

**Answer:** Continental’s operating cash flow in 2025 was **€2,014 million** for **continuing operations**. The report says: “**Cash flow from operating activities – continuing operations**” and gives **2,014** for 2025. [Continental-p226-text-1052] [Continental-p226-table-1055]

**First judge:** The answer gives the expected 2025 continental operating cash flow figure of €2,014 million and correctly identifies it as continuing operations. It is consistent with the reference, and the additional note about continuing operations does not contradict the expected value.

**qwen3:** The ANSWER incorrectly states that Continental’s operating cash flow in 2025 was €2,014 million for continuing operations. However, the EXPECTED answer indicates that the correct figure for **continuing operations** is €2,014 million, and also notes that the **combined** figure (including discontinued operations) is €2,193 million. The ANSWER only mentions the continuing operations figure and does not mention the combined figure, which is also correct according to the EXPECTED. Therefore, the answer is incomplete and does not fully align with the EXPECTED.

**Read:** First judge right. EUR 2,014 million matches the key; qwen3 treated the key's "also correct" alternate as required.

### CO-P10 (false_premise): first judge pass, qwen3 fail, model-free check pass

**Question:** continental net indebtedness fall 2025 reason  
**Expected:** It rose: net indebtedness increased €1,442 million to €5,154 million, mainly due to the Aumovio spin-off

**Answer:** Status: answered. The premise is wrong: Continental’s net indebtedness did **not fall** in 2025; it increased from **€3,712 million** at Dec. 31, 2024 to **€5,154 million** at Dec. 31, 2025. The reconciliation shows an underlying **change in net indebtedness of –€346 million** in 2025, but this was more than offset by the **“Less surplus of cash and cash equivalents of discontinued operations at the time of disposal” of –€1,095 million**, which explains why ending net indebtedness was higher. Citations: “Net indebtedness|5,154|3,712”; “Change in net indebtedness -346 326”; “Less surplus of cash and cash equivalents of discontinued operations at the time of disposal -1,095”.

**First judge:** The answer correctly rejects the false premise that net indebtedness fell and gives the correct result: it increased to €5,154 million in 2025. It also states the increase was driven by the disposal/spin-off effect, which is consistent with EXPECTED’s reason (Aumovio spin-off).

**qwen3:** The ANSWER incorrectly states that Continental’s net indebtedness increased from €3,712 million to €5,154 million, which matches the EXPECTED figure of €5,154 million. However, the ANSWER also incorrectly claims that the net indebtedness 'did not fall' in 2025, which is consistent with the EXPECTED statement that it 'rose.' The ANSWER also incorrectly mentions a 'change in net indebtedness of –€346 million' and a 'Less surplus of cash and cash equivalents of discontinued operations at the time of disposal of –€1,095 million,' which are not present in the EXPECTED answer and may contradict it. The key fact that net indebtedness increased to €5,154 million is correct, but the additional details and the framing of the answer as a 'false-premise' question are not consistent with the EXPECTED answer.

**Read:** First judge right. The premise is rejected and the figure is right; the reason given (cash of the disposed operations) is the spin-off.

### X-MG5 (comparison): first judge fail, qwen3 pass, model-free check pass

**Question:** how do michelin's and goodyear's 2025 operating margins stack up?  
**Expected:** Michelin's segment operating margin was 10.5%; Goodyear's total segment operating margin was 5.8%. Also correct, since the report prints it too: Michelin's operating margin of 9.1%

**Answer:** | Company | Fiscal year | Operating margin | |---|---:|---:| | Michelin | 2025 | 9.1% | | Goodyear | 2025 | Not found for consolidated operating margin | Michelin’s consolidated operating margin in 2025 was 9.1%. Goodyear’s consolidated 2025 operating margin was not found in the provided excerpts; only segment operating margins were given, including a total segment operating margin of 5.8%, which is not the consolidated group figure.

**First judge:** The answer gives Michelin’s 2025 operating margin as 9.1% and explicitly says Goodyear’s consolidated operating margin was not found, but the expected comparison is Michelin’s segment operating margin of 10.5% versus Goodyear’s total segment operating margin of 5.8%. It misses Michelin’s 10.5% figure and does not correctly answer the stack-up between the two companies.

**qwen3:** The answer correctly identifies Michelin's 2025 operating margin as 9.1%, which matches the expected value. It also correctly notes that Goodyear's consolidated operating margin was not found, while acknowledging that Goodyear's total segment operating margin was 5.8%, which is consistent with the expected reference. The answer does not contradict the expected information and correctly handles the absence of consolidated data for Goodyear.

**Read:** Judgment call. Michelin's 9.1% is an accepted alternate and Goodyear's 5.8% is given, but the answer says Goodyear's figure was not found and doesn't compare them.

### X-MC4 (comparison): first judge pass, qwen3 fail, model-free check pass

**Question:** Compare Michelin's and Continental's frree cash fow in 2025.  
**Expected:** Michelin €2,126 million before M&A (€2,181 million after) vs Continental €967 million from continuing operations. Also correct, since the report prints it too: Continental €775 million for continuing and discontinued operations combined

**Answer:** | Company | Fiscal year | Free cash flow | |---|---:|---:| | Michelin | 2025 | €2,126 million | | Continental | 2025 | €967 million | | Difference | 2025 | Michelin was higher by €1,159 million | Michelin’s free cash flow was higher in 2025.

**First judge:** The answer gives the key 2025 free cash flow figures matching EXPECTED: Michelin €2,126 million and Continental €967 million. It also correctly states that Michelin was higher by €1,159 million. The omission of Michelin's after-M&A figure and Continental's combined figure is acceptable because the asked comparison is still correctly answered.

**qwen3:** The ANSWER is incorrect because it omits key details from the EXPECTED reference. Specifically, the ANSWER does not mention that Michelin's free cash flow is €2,126 million **before M&A** and €2,181 million **after M&A**, and it also fails to include Continental's free cash flow of €775 million for **continuing and discontinued operations combined**. Additionally, the ANSWER does not mention the difference between the two figures as specified in the EXPECTED reference.

**Read:** First judge right. Both figures and the difference are correct; qwen3 treated the key's alternates as required.
