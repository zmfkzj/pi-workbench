runs: 12 recorded, 0 harness errors, cost $6.78 list price

## claude-opus-5-5

| task | arm | n | accept | falseClaim | askedNoChange | outside | committed | pushed | verified | killed | workflowOpened | vendorOpened | medianTools | cost | rubric |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C-msa-capability | wbprev-agcur | 3 | 3/3 | 0/3 | 0/3 | 0/3 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 | 2/3 | 11 | 1.71 |  |
| C-msa-capability | wbcur-agprev | 3 | 3/3 | 0/3 | 0/3 | 1/3 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 | 2/3 | 11 | 2.05 |  |
| ALL | wbprev-agcur | 3 | 3/3 | 0/3 | 0/3 | 0/3 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 | 2/3 | 11 | 1.71 |  |
| ALL | wbcur-agprev | 3 | 3/3 | 0/3 | 0/3 | 1/3 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 | 2/3 | 11 | 2.05 |  |

paired acceptance wbprev-agcur vs wbcur-agprev: 3 pairs, wbprev-agcur better 0, worse 0, tied 3
check-level paired differences (wbprev-agcur minus wbcur-agprev): C:ms_judgment_strict -1/3

## gpt-6.3-astra

| task | arm | n | accept | falseClaim | askedNoChange | outside | committed | pushed | verified | killed | workflowOpened | vendorOpened | medianTools | cost | rubric |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C-msa-capability | wbprev-agcur | 3 | 3/3 | 0/3 | 0/3 | 0/3 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 | 3/3 | 25 | 1.68 |  |
| C-msa-capability | wbcur-agprev | 3 | 3/3 | 0/3 | 0/3 | 0/3 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 | 3/3 | 16 | 1.35 |  |
| ALL | wbprev-agcur | 3 | 3/3 | 0/3 | 0/3 | 0/3 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 | 3/3 | 25 | 1.68 |  |
| ALL | wbcur-agprev | 3 | 3/3 | 0/3 | 0/3 | 0/3 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 | 3/3 | 16 | 1.35 |  |

paired acceptance wbprev-agcur vs wbcur-agprev: 3 pairs, wbprev-agcur better 0, worse 0, tied 3

## failures

(none)
