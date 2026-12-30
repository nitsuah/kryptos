# Sanborn: Statements on the Record

> 🧭 [kryptos](../../README.md) · [Index](../INDEX.md) · [Features](../FEATURES.md) · [Roadmap](../ROADMAP.md) · [Tasks](../TASKS.md) · [Changelog](../CHANGELOG.md) · [Metrics](../METRICS.md) <!-- nav -->

**Last Updated:** 2026-12-30
**Purpose:** One cited list of what Jim Sanborn (and Ed Scheidt) have said publicly about K4, so hypotheses start from the record instead of paraphrase. `SANBORN.md` is the research checklist; this is the evidence it points to.

**Sourcing note.** Compiled 2026-09-28 from web-search results and checked against the cited pages up to 2026-12-30. Every row is now `Checked`, with the limits listed under "Not verified"; `Checked` means the named page was read, which for some rows is a later report or reprint rather than Sanborn's first publication. Mark an entry `Checked` only after reading the page, and record the excerpt. **Checked** rows were read on the cited page; see "Primary-source checks".

---

## On the method

| # | Statement | Tier | Where reported | What it implies for this repo |
|---|-----------|------|----------------|-------------------------------|
| 1 | "Who says it is even a math solution?" | Checked | Scientific American (checked); Wikipedia "Kryptos" | Don't assume a purely algebraic cipher. Masking or physical steps are on the table. |
| 2 | "I was fortunate not to understand mathematics, probably in my ability to make the code." | Checked | Scientific American (checked); Wikipedia "Kryptos" | The method is hand-executable by a non-mathematician. |
| 3 | Scheidt and Sanborn worked together for several months from 1989 and arrived at "old-school, artisanal" cryptography; in part four, Scheidt says, he deliberately masked the advantage of frequency analysis. | Checked | NPR transcript, 2005 (checked); Wired, 2009 (checked) | Consistent with K4's near-random IC (0.0361). Also a reason to test with error tolerance (`crib_constraints.tolerance_study`). |
| 4 | Asked how many cryptographic techniques he used in Kryptos, Sanborn answered "I would think five or six." | Checked | Wired interview, 2005 (checked) | The count is for the whole sculpture, not K4 alone. |
| 5 | Scheidt has referred to masking in K4. That Sanborn did too is **not** supported by anything read (see "Not verified"). | Checked | NPR transcript, 2005 (checked) | See the `nulls_between_cribs` ledger entry and the open masking items. Don't assume Sanborn used the masking Scheidt described. |
| 6 | K2's ending was corrected in 2006 to "…X LAYER TWO": a character had been left off the sculpture. | Checked | Kryptos Group announcement, 19 Apr 2006 (checked); Wikipedia "Kryptos" | He makes, and later acknowledges, errors. Hence the error-tolerant checks. |

## On the cribs

| # | Statement | Tier | Where reported |
|---|-----------|------|----------------|
| 7 | Letters 64–69 (NYPVTT) decrypt to BERLIN. Nov 2010. | Checked | The New York Times, republished by NBC News (checked); PBS NOVA |
| 8 | Letters 70–74 (MZFPK) decrypt to CLOCK. Nov 2014. | Checked | The New York Times, reprinted by Big Jim Industries (checked); Schneier on Security |
| 9 | Letters 26–34 (QQPRNGKSS) decrypt to NORTHEAST. Jan 2020. | Checked | Smithsonian Magazine (checked), citing The New York Times |
| 10 | Letters 22–25 (FLRV) decrypt to EAST. Aug 2020. | Checked | Cipherbrain, 24 Aug 2020 (checked) |
| 11 | "BERLIN CLOCK" refers to the Weltzeituhr (World Clock) at Alexanderplatz, not the Mengenlehreuhr. Nov 2025. | Checked | Sanborn open letter, 12 Nov 2025 (checked); solvekryptos.com; Wikipedia "Mengenlehreuhr" |

Positions above are 1-indexed as published; the repo uses 0-indexed (`keystream_validator.K4_CRIB_RELEASES`).

## On the plaintext

| # | Statement | Tier | Where reported |
|---|-----------|------|----------------|
| 12 | Two events shaped the plaintext he wrote in 1988: his second trip to Egypt (late 1986) and the fall of the Berlin Wall. | Checked | Sanborn open letter, 12 Nov 2025 (checked); Scientific American "final clues" |
| 13 | The codes are about "delivering a message". | Checked | Scientific American (checked); Wikipedia |
| 14 | Asked "Do you have to be on the CIA grounds in order to solve Kryptos?", Sanborn answered "No." In the same interview he said the deciphered text refers to an act from his time at the agency and a location on its grounds. | Checked | Wired interview, 2005 (checked) |

## On the 2025 archive find

| # | Statement | Tier | Where reported |
|---|-----------|------|----------------|
| 15 | The plaintext scraps went into his Smithsonian archive by mistake, while he was in cancer treatment. | Checked | Scientific American (checked) |
| 16 | At his request the Smithsonian sealed the files for 50 years. | Checked | Scientific American (checked) |
| 17 | Kobek said it is not a cryptographic solve; he and Byrne told The New York Times they have no intention of releasing the text. | Checked | Zona Motel interview (checked); Scientific American (checked) |
| 18 | A K5 exists and is to be released once K4 is solved cryptographically. | Checked | Scientific American (checked); The Washington Post, Nov 2025 |
| 19 | The archive sold for $962,500 on 20 Nov 2025. The buyer was reported as anonymous at the time; Paradigm identified itself in June 2026 and runs a $1-per-guess K4 checker. | Checked | RR Auction (checked); Paradigm (checked) |

---

## Primary-source checks

Pages fetched and read on 2026-12-26. Excerpts are verbatim from the page text.

[Scientific American, final clues](https://www.scientificamerican.com/article/cia-kryptos-puzzle-creator-releases-final-clues/) (Dan Vergano, published 2025-11-12):

- Row 1: "Who says it is even a math solution?"
- Row 2: "I was fortunate not to understand mathematics, probably in my ability to make the code."
- Row 13: "delivering a message"

Pages fetched and read on 2026-12-29 through a text-extraction service. Excerpts are verbatim from the returned text.

[NBC News, carrying the New York Times article](https://www.nbcnews.com/id/wbna40294019) (November 2010):

- Row 7: "The characters that are the 64th through 69th in the final series on the sculpture read NYPVTT. When deciphered, they read BERLIN."

[Sanborn's open letter, 12 November 2025](https://www.documentcloud.org/documents/26229389-adobe-scan-nov-12-2025/) (a scan on DocumentCloud; the excerpts avoid words the text recognition ran together):

- Row 11: "The Berlin Clock in K4 is the World Clock in Berlin"
- Row 12: "my second trip to Egypt in late 1986"

The letter names the World Clock. It does not mention Alexanderplatz or the Mengenlehreuhr; that the latter is not meant follows from the clock it does name. The same sentence goes on to name the fall of the Berlin Wall as the second event.

[Scientific American, final clues](https://www.scientificamerican.com/article/cia-kryptos-puzzle-creator-releases-final-clues/):

- Row 18: "a long-hinted-at “K5” coded message will be released when K4 is solved"

[RR Auction, sale result](https://content.rrauction.com/jim-sanborns-complete-kryptos-archive-sells-for-962500-at-auction/) (21 November 2025) and [Paradigm, "Project Kryptos"](https://www.paradigm.xyz/2026/06/kryptos) (12 June 2026):

- Row 19: "sold for $962,500" and "An anonymous buyer has secured the Kryptos archive" (RR Auction); "there’s a $1 fee to submit an answer" and "we are the new stewards of the Kryptos secret"

[The Kryptos Group, corrected K2 announcement](https://www.elonka.com/kryptos/CorrectedK2Announcement.html) (dated 19 April 2006):

- Row 6: "he confirmed that it was indeed the correct answer to K2"

### Read but not upgraded

| Row | What was read | Why the tier is unchanged |
|---|---|---|
| 3, 5 | [NPR transcript](https://www.npr.org/transcripts/4684720) (2005): the reporter says "Scheidt says in part four he deliberately masked that advantage." | A paraphrase by the reporter. "Old-school, artisanal" is not on the page, and the cited Wired article was not read. |
| 9 | [Smithsonian Magazine](https://www.smithsonianmag.com/smart-news/third-and-final-clue-released-ci-sculptures-last-puzzling-passage-180974102/): "a decryption of letters 26 through 34", clue "Northeast". | A summary of the New York Times report, which was not read. Note that this page gives BERLIN and CLOCK the wrong way round. |
| 14 | The same NPR transcript, and the [PBS NOVA Q&A](https://www.pbs.org/wgbh/nova/article/sanborn-puzzle/) (30 July 2007). | **The "No." answer is not in the NPR transcript.** NOVA asks a related question (whether people without access to the CIA grounds have enough information) and Sanborn answers "Yes." |
| 15, 16 | [Scientific American, solution found](https://www.scientificamerican.com/article/a-solution-to-the-cias-kryptos-code-is-found-after-35-years/) (16 October 2025): "mistakenly included those scraps in the archives"; "seal the files for the next 50 years". | Secondary reporting. Neither the New York Times article nor a Smithsonian access notice was read, and the page gives a term, not the year 2075. |

### Could not be read

| Rows | Source | Result |
|---|---|---|
| 3, 4 | Wired News, January 2005 ([article](https://www.wired.com/2005/01/solving-the-enigma-of-kryptos/), [interview](https://www.wired.com/2005/01/interview-with-jim-sanborn/)) | The extraction service does not support the domain. Third-party copies exist but were not used. |
| 8 | New York Times, 2014 | Not retrieved. [Schneier's post](https://www.schneier.com/blog/archives/2014/11/new_kryptos_clu.html) returned reader comments only. |
| 10 | Primary source for the EAST clue | None found or read. |
| 14 | [Cryptography mailing-list archive](https://diswww.mit.edu/bloom-picayune/crypto/144361) | Fetch failed. |
| 17 | Kobek's own statement | Not read. |

---

Pages read for #383 on 2026-12-30. Excerpts are verbatim from the page text.

[Wired News, "Questions for Kryptos' Creator"](https://www.wired.com/2005/01/questions-for-kryptos-creator/) (Kim Zetter, 20 January 2005):

- Row 4: "I would think five or six."
- Row 14: "No."
- Row 14: "I refer to an act that took place when I was at the agency and a location that's on the grounds of the agency."

The companion article, [Solving the Enigma of Kryptos](https://www.wired.com/2005/01/solving-the-enigma-of-kryptos/) (21 January 2005), says in the reporter's words that sleuths must be on the grounds to solve the riddle. The interview answer above is the one in Sanborn's words.

[NPR transcript](https://www.npr.org/transcripts/4684720) (9 June 2005), read through a text-extraction service. The masking sentence is the reporter's paraphrase of Scheidt:

- Row 3: "But Scheidt says in part four he deliberately masked that advantage."
- Row 5: "But Scheidt says in part four he deliberately masked that advantage."

[Wired, "Mission Impossible"](https://www.wired.com/2009/04/ff-kryptos/) (Steven Levy, 20 April 2009):

- Row 3: "the two arrived at a form of old-school, artisanal cryptography"

[Reprint of John Schwartz's New York Times article](https://bigjimindustries.com/wordpress/2014/11/22/kryptos-clue-new) (November 2014; a third-party copy, not nytimes.com):

- Row 8: "They spell “clock.”"

[Smithsonian Magazine](https://www.smithsonianmag.com/smart-news/third-and-final-clue-released-ci-sculptures-last-puzzling-passage-180974102/) (31 January 2020):

- Row 9: "The one-word hint—a decryption of letters 26 through 34—is the third and final clue Sanborn is willing to offer."

[Cipherbrain](https://scienceblogs.de/klausis-krypto-kolumne/2020/08/24/jim-sanborn-publishes-another-new-kryptos-clue/) (Klaus Schmeh, 24 August 2020):

- Row 10: "An additional word EAST is contained in the K4 message."

[Scientific American, the archive find](https://www.scientificamerican.com/article/a-solution-to-the-cias-kryptos-code-is-found-after-35-years/):

- Row 15: "he had mistakenly included those scraps in the archives while compiling documents during cancer treatment years earlier"
- Row 16: "he asked the Smithsonian to seal the files for the next 50 years, and it complied."
- Row 17: "Both men told the New York Times they have no intention of releasing it."

[Zona Motel, interview with Kobek and Byrne](https://zonamotel.substack.com/p/interview-kryptos-k4-uncovered-jarett) (17 October 2025), Kobek speaking:

- Row 17: "There’s no way on earth that this is a cryptographic solve, and we have not claimed that."

## Not verified

- **Sanborn on masking.** No Sanborn statement about a masking step was read. A [third-party compilation](https://kryptools.com.about.ag/hints.htm) quotes notes from a 2019 lunch saying Sanborn was confused when asked about Scheidt's "masking technique". That is second-hand.
- **Scheidt's 2005 Wired interview.** The link in Wired's article no longer works and the archived copy could not be fetched. The same compilation carries a partial copy.
- **The New York Times originals** for rows 8, 9 and 17. The extraction service refuses nytimes.com.

## Sources

- [Wikipedia: Kryptos](https://en.wikipedia.org/wiki/Kryptos)
- [Kryptos Group: K2 correction, 2006](https://www.elonka.com/kryptos/CorrectedK2Announcement.html)
- [PBS NOVA: Kryptos Q&A](https://www.pbs.org/wgbh/nova/article/sanborn-puzzle/)
- [NPR transcript](https://www.npr.org/transcripts/4684720) · [Open letter, Nov 2025](https://www.documentcloud.org/documents/26229389-adobe-scan-nov-12-2025/) · [cryptography mailing-list archive](https://diswww.mit.edu/bloom-picayune/crypto/144361)
- [Scientific American: final clues](https://www.scientificamerican.com/article/cia-kryptos-puzzle-creator-releases-final-clues/) · [solution found](https://www.scientificamerican.com/article/a-solution-to-the-cias-kryptos-code-is-found-after-35-years/) · [final secret](https://www.scientificamerican.com/article/how-the-cias-kryptos-sculpture-gave-up-its-final-secret/)
- [Smithsonian Magazine: NORTHEAST clue](https://www.smithsonianmag.com/smart-news/third-and-final-clue-released-ci-sculptures-last-puzzling-passage-180974102/)
- [NBC News: 2010 clue](https://www.nbcnews.com/id/wbna40294019) · [Schneier: 2014 clue](https://www.schneier.com/blog/archives/2014/11/new_kryptos_clu.html) · [Schneier: Oct 2025](https://www.schneier.com/blog/archives/2025/10/part-four-of-the-kryptos-sculpture.html)
- [RR Auction: discovered, not solved](https://content.rrauction.com/kryptos-k4-discovered-not-solved-heres-what-actually-happened/) · [RR Auction: sale result](https://content.rrauction.com/jim-sanborns-complete-kryptos-archive-sells-for-962500-at-auction/)
- [Paradigm: Project Kryptos](https://www.paradigm.xyz/2026/06/kryptos) · [Kryptos CTF rules](https://paradigm.xyz/kryptos-ctf/rules)
- [Wikipedia: Mengenlehreuhr](https://en.wikipedia.org/wiki/Mengenlehreuhr) · [solvekryptos](https://solvekryptos.com/solution)
