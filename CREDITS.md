# Credits

This repository stands on the work of the people and projects below. Thank you to all of them.

## Contributors

- **Stuart P. Bentley** ([@stuartpb](https://github.com/stuartpb)) created the original [`wordles`](https://github.com/stuartpb/wordles) package and its two word lists, taken from the Wordle game's own source code in early 2022.
- **Stephen Davis** ([@nativeit](https://github.com/nativeit)) maintains a fork at [`silverXnoise/wordles`](https://github.com/silverXnoise/wordles) which uses updated versions of [@stuartpb's](https://github.com/stuartpb) dataset to publish an interactive analysis and explorer at [wordle.foldingtable.games](https://wordle.foldingtable.games).

## Additional Data sources

| Source | License | What it supplied |
| --- | --- | --- |
| [Wordle](https://www.nytimes.com/games/wordle/index.html), The New York Times | Word lists are commonly considered public domain; the game itself is © The New York Times Company | The original answer list and accepted-guess list, and every daily answer. All of the sources below take their data from the game. |
| [JeremyKGalownia/Wordle-Word-List](https://github.com/JeremyKGalownia/Wordle-Word-List) | MIT | The current list of 14,855 accepted guesses (`valid-guesses.json`), which added 1,908 words to `nonwordles.json`, and dated daily answers (`daily_words.json`) used to find answers missing from `wordles.json`. |
| [ramkrishna3245/wordle-answers](https://github.com/ramkrishna3245/wordle-answers) | MIT | Dated daily answers (`data/wordle-answers.json`), used as the second independent source for every answer added. |
| [tabatkins/wordle-list](https://github.com/tabatkins/wordle-list) | MIT | The accepted-guess list taken from the game's source (last changed September 2022). It matches JeremyKGalownia's list word for word, which confirmed it. |
| [eithan/wordlelist](https://github.com/eithan/wordlelist) | No license stated | Dated answers (`answers.txt`), including days when the Times changed the answer partway through the day. Used only to cross-check; no files were copied. |
| [cnqso/wordle-data](https://github.com/cnqso/wordle-data) | No license stated | Dated answers through Wordle #1860 (July 2026). Used only to cross-check; no files were copied. |
| [Try Hard Guides](https://tryhardguides.com/wordle-1995-answer/) and [Rosenberry Rooms](https://www.rosenberryrooms.com/wordle-answer-guide-december-6-2026/) | Web pages, cited as facts | Confirmed *cress* as the answer for Wordle #1995 (December 5, 2026), where the sources above disagreed. |

All sources were read on December 20, 2026.

## How the December 2026 update was checked

- An answer was added to `wordles.json` only when at least two independent sources gave the same word for the same date. Every added answer was confirmed by JeremyKGalownia's and ramkrishna3245's lists, and every one except *nexus* (which it had not recorded yet) by eithan's list as well.
- No answer dated after December 20, 2026 was added, even where a source already listed future puzzles.
- **December 5, 2026:** ramkrishna3245's list gives *knish*; every other source gives *cress*, which is used here. *knish* stays an accepted guess in `nonwordles.json`.
- **Mid-day answer changes in 2022:** on February 15, March 30, May 9 and May 10, 2022, some players on an older copy of the game got *agora*, *harry*, *fetus* and *butch*, while the Times' answers were *aroma*, *stove*, *shine* and *gecko*. Only the Times' answers count here, so *agora* was not added to `wordles.json`; it is an accepted guess in `nonwordles.json`.
- **Puzzle numbers:** the Times numbers puzzles from #0 (*cigar*, June 19, 2021), so December 20, 2026 is #2010. ramkrishna3245's list numbers from 1, so its numbers are one higher.
