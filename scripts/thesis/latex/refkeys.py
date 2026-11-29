"""Map the reference numbers of the Word edition (docs/working/06-thesis/references.md,
numbered by first appearance there) to the BibLaTeX keys of thesis-latex/references.bib."""
KEYS = """degemmis2004hybrid hu2008implicit kuzilek2017oulad hassan2019withdrawal waheed2020predicting
jha2019oulad talaghzi2023combined nafea2019felder zriaa2022trace yuan2025fthan krichene2020sampled
mediani2022interactive costa2025graph praveen2026hybrid hidasi2016session jannach2017rnn
ludewig2018evaluation li2023nbr hu2020tifu kshirsagar2025multimodel chavhan2026ltr kumar2023song
gao2022cnn sabitha2022uirs amin2023mooc chandna2026behavior errakha2026context yang2026english
butmeh2024attribute li2025implicit jia2022vocational person2026block wang2025hmstnet wang2026japanese
boubaker2024kg smirani2024saudi huang2019amre chaudhary2019elearning liang2017profile ansari2016coders
zhang2015hybrid joshi2020web dias2020merlot lu2016evolution zhu2018group rahman2018group
sergis2016teachers zhang2019hrl qi2018bandit urdaneta2021review krauss2019timeliness ji2020popularity
wang2022sbrs sarwar2001item rendle2009bpr adomavicius2011context cho2014gru jarvelin2002ndcg
dacrema2019progress steck2019ease kingma2015adam arthur2007kmeanspp rousseeuw1987silhouettes
davies1979cluster hubert1985comparing breiman1984cart efron1993bootstrap holm1979simple
drachsler2016delicate dsdm2014moscow w3c2023wcag22 iso29148 iso25010 tintarev2015explaining""".split()
assert len(KEYS) == 74
KEY = {i + 1: k for i, k in enumerate(KEYS)}
# the 38 works analysed in the literature study (Word-edition numbers)
ANALYSED = [1, 7, 8, 9, 10, 12, 13, 14] + list(range(20, 50))
assert len(ANALYSED) == 38
