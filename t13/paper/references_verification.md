# Reference verification log (paper step 5, 6 Dec 2026)

Rule: an entry goes into `references.bib` only after its metadata was checked against the DOI record or the
publisher's page. "Content" = what was read to make sure the sentence citing it matches the paper
(abstract, unless stated). Nothing is cited from memory alone.

| Key | Metadata checked at | Content read |
|---|---|---|
| souza2026unimneuron | Crossref DOI 10.1109/FUZZ69877.2026.11626369 (pages 1–8 added) | course baseline paper |
| gama2012survey, babcock2002models, domingos2000mining, welford1962note | Crossref DOI (course kit entries; all fields match) | kit core set |
| gama2014survey | Crossref DOI 10.1145/2523813 | survey (cited for forgetting / adaptation taxonomy) |
| lu2019learning | Crossref DOI (early-access record) + IEEE Xplore doc. 8496795: TKDE 31(12):2346–2363, Dec 2019 | abstract (OpenAlex) |
| gama2013evaluating | Crossref DOI + SpringerLink | abstract (SpringerLink) |
| bifet2015efficient | Crossref DOI 10.1145/2783258.2783372 | abstract (OpenAlex) |
| zliobaite2015evaluation | Crossref DOI + SpringerLink | abstract (SpringerLink) |
| zliobaite2013electricity | arXiv API, id 1301.3524 | title/abstract page |
| morenotorres2012unifying | Crossref DOI 10.1016/j.patcog.2011.06.019 | (ScienceDirect blocked) cited only for the term "prior probability shift" it defines |
| saerens2002adjusting | Crossref DOI 10.1162/089976602753284446 | abstract (Crossref) |
| widmer1996learning | Crossref DOI + SpringerLink | abstract (SpringerLink) |
| page1954continuous | Crossref DOI + JSTOR 2333009: Biometrika 41(1/2):100–115 | — (cited as the Page–Hinkley origin) |
| gama2004learning | Crossref DOI + SpringerLink chapter page: LNCS 3171, SBIA 2004, eds. Bazzan & Labidi | abstract (SpringerLink) |
| bifet2007learning | Crossref DOI 10.1137/1.9781611972771.42 | already used in M8 and in `t13/core.py` |
| angelov2004approach | Crossref DOI 10.1109/TSMCB.2003.817053 | — (cited as eTS origin) |
| angelov2008evolving | Crossref DOI 10.1109/TFUZZ.2008.925904 | abstract (OpenAlex): eClass0 consequent = class label |
| lughofer2011evolving | Crossref DOI 10.1007/978-3-642-18087-3 (book) | — (cited as EFS monograph) |
| skrjanc2019evolving | Crossref DOI 10.1016/j.ins.2019.03.060 | — (cited as survey) |
| yager1996uninorm | Crossref DOI 10.1016/0165-0114(95)00133-6 | — (cited for the uninorm / neutral element) |
| lughofer2011handling | Crossref DOI 10.1016/j.asoc.2010.07.003 | abstract via web search of the Lancaster repository record (eprints 33824); the repository page itself could not be opened |
| shaker2014selfadaptive | Crossref DOI + SpringerLink | abstract (SpringerLink): regression context, adaptive + local forgetting factors, extended Page–Hinkley |
| lughofer2021online | Crossref DOI 10.1016/j.ins.2021.04.041 | abstract (OpenAlex) |
| ge2020learning | Crossref DOI 10.1016/j.ins.2019.08.036 (found by Crossref title search) | ScienceDirect blocked; cited only for what its title states (self-learning/adaptive thresholds) |
| crammer2006online, montiel2021river, demsar2006statistical | jmlr.org paper pages (authors, volume(issue):pages, year) | — |
| agrawal1993database, street2001streaming | Crossref DOI | — (cited as generator origins, as in River) |
| cohen1960coefficient, efron1979bootstrap | Crossref DOI | — (method origins) |
| wilcoxon1945individual | Crossref DOI + JSTOR 3001968: Biometrics Bulletin 1(6):80–83 | — |
| holm1979simple | JSTOR 4615733 (no DOI): Scand. J. Stat. 6(2):65–70 | — |

Not cited (could not be verified at a publisher or DOI): Harries 1999, *Splice-2 comparative evaluation:
electricity pricing* (technical report, original Elec2 source). Left as `% TODO verify` in `main.tex`.
Blocked to automated access and not worked around: dblp.org (bot check), ScienceDirect (HTTP 403).
