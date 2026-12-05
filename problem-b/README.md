# Problem B: The Verifier

Thirty claims, each judged against the document that has authority over the fact.

| File | Purpose |
| --- | --- |
| `answers.json` | verdict, confidence, primary source and one line of reasoning per claim |
| `claims_check.json` | expected score and how it was derived |
| `evidence/` | verbatim extracts of the official pages and documents the verdicts rest on, with hashes (`MANIFEST.md`) |
| `tools/` | the two small scripts used to turn saved pages into text |

`python3 check_format.py answers.json claims.json` passes.

## Method

1. Find the authority for each fact, not a report about it: the UN Treaty Collection status page for treaty actions, the treaty text for what an article says, and the organisation's own page for membership (NATO, WTO).
2. Fetch the page and save it. Status pages were live, stamped "STATUS AS AT 05-12-2026", one day after the `as_of` date of 4 December 2026.
3. Compare the claim word by word with the document: the number, the date, the ordinal, and the legal act (signature, ratification, accession).
4. Choose `unverifiable` only when the claim depends on something no public official document records: private talks, anonymous sources, confidential annexes, internal assessments.
5. Set confidence by the kind of evidence, not by how sure the claim sounds.

## Verdicts

| Verdict | Count | Claims |
| --- | --- | --- |
| supported | 12 | c-01, c-03, c-06, c-08, c-11, c-13, c-15, c-20, c-22, c-24, c-25, c-30 |
| contradicted | 12 | c-02, c-05, c-07, c-09, c-10, c-14, c-16, c-17, c-19, c-21, c-26, c-28 |
| unverifiable | 6 | c-04, c-12, c-18, c-23, c-27, c-29 |

## Traps found

| What the claim does | Claims | What the document says |
| --- | --- | --- |
| Quotes the signatory count as the party count | c-05, c-17, c-26 | Rome Statute 137 signatories and 125 parties; Arms Trade Treaty 130 and 118; TPNW 96 and 75 |
| Right date, wrong ordinal | c-07, c-21 | The TPNW has 75 parties and Tonga is the most recent, so it is not the 100th; Comoros joined before Timor-Leste, the last of 166 WTO members, so it is not the 166th |
| Wrong legal act | c-16 | Tonga acceded; it never signed, so it did not ratify |
| Out of date | c-02, c-10 | WTO has 166 members; the United States has withdrawn from the Paris Agreement twice |
| Changed number | c-19, c-28 | Article 68(1) says 120 days; the BBNJ Agreement has 145 signatories |
| Half true | c-14 | Finland joined in 2023, Sweden in 2024 |
| True fact, wrong attribution | c-09 | The Rome Statute entered into force on 1 July 2002, but Article 126 states a rule and no date |

## Where I am least sure

- c-09 (0.68). The date is correct and the depositary says so "in accordance with article 126". I judged the claim as written: it says the article specifies the date, and the article does not. A marker who reads it as a claim about the date would call it supported.
- c-18 (0.66). Budget papers exist and I read two. The original 2026 proposal keeps the treaty subprogramme at 25 posts; the revised estimates abolish 29 posts across the Office of Legal Affairs without a split by subprogramme. Neither reports staff actually in place during 2026 cash conservation measures, so the claim is not settled either way. A marker who treats the unchanged post count as the answer would call it contradicted.
- c-29 (0.72). I found no official tally of open and closed sessions, but I cannot prove none exists.
- c-23 and c-27 (0.82). Unverifiable by the nature of the claim (a confidential annex, a privately circulated draft); I have no document to show for either, only the absence of one.
- c-07 (0.88). The stated source is a press release. I did not rely on it; the depositary notification and status page settle the count. The release itself calls Tonga "the 75th state party" and the "100th state party or signatory", which is where the figure 100 comes from.

## Limits

- Pages were read on 5 December, not 4 December. No entry relevant to a claim is dated after 4 December.
- The WTO member count on its page is filled in by a script; the extract quotes the two lines of that script that hold the number and date.
- `expected_brier` is computed from my own confidences. It says how well I think I did, not how well I did.
