# Review Helper — ChatGPT V.4

Most of the code is sloppy, not very modern, not subject to modernizing. Very minimalistic. Strictly Python, slightly cramped, and so on as far as the UI is concerned. Was unable to extract the entire database, it seems.

What to copy from it:

1) While creating a new review for a multi-season series, rather than having a large scrolling page, there's a more compact page for each Installment (Season 1, 2, and Average for example) which can be swapped between in tabs. The relevant information is also in that tab.
2) When rating Arcs, the user rates an entire installment's worth of arcs in one operation, rather than opening and completing a separate form for every arc. Meaning, if there are 4 arcs in one season, there isn't 4 separate text boxes you need to fill, only one. So, one box for all Arc ratings in a given season, separated by a comma (similar to how Seasons are rated). One box for all the arc names of the given season separated by a comma (similar to Installment name in Seasons). One box for the official MVPs of the arcs of the given season, separated by commas. Finally, and I think most importantly, only one box for all arc reviews, each review separated by "---", similar to Music Renamer (or Average Review being separated by ===x===, it's the same principle).

Run from the repository root:

```bash
python -m unittest discover -s tests -v
```
