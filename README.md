# Lebaran food price spikes: who pays and who profits?

[![CI](https://github.com/reubennf/lebaran-food-prices/actions/workflows/ci.yml/badge.svg)](https://github.com/reubennf/lebaran-food-prices/actions/workflows/ci.yml)

Everyone in Indonesia "knows" food gets expensive before Lebaran (Idul Fitri). This case study checks that claim with **2 million daily prices from Bank Indonesia** covering 10 foods, 34 provinces and three steps of the supply chain, across **nine Lebarans (2018 to 2026)**.

**Live website with interactive charts: https://reubennf.github.io/lebaran-food-prices/**

[![Website preview](docs/site.png)](https://reubennf.github.io/lebaran-food-prices/)

## Questions

1. Which foods really get pricier before Lebaran, beyond normal price swings?
2. When prices rise, who gets the extra money: farmers, wholesalers or market traders?
3. Which provinces are hit hardest?
4. Is it worth stocking up early, and when?

## Key findings

| | Finding |
|---|---|
| 🐔 | **Only chicken (+7%), beef (+4%) and eggs (+4%) rise more than chance allows** in the last week before Lebaran. Beef rose before all nine Lebarans. |
| 🌶️ | **Chili, shallots and garlic show no Lebaran effect.** They swing so much anyway (a random 7 weeks can move bird's eye chili by -28% to +61%) that the holiday is lost in the noise. Rice, sugar and cooking oil barely move. |
| 💰 | **Farmers get about half of the chicken and beef rise**; the retail market keeps most of the rest, and its margin over the farm gate widens by 13% (chicken) and 20% (beef). For eggs, the farm-gate price rises as much as the retail price. |
| 🚗 | **It is about cooking, not travelling.** In 2020 and 2021, when the mudik trip was banned, chicken rose *more* (+12% vs +6%). |
| 🗺️ | **Hot spots differ by food.** Chicken jumps most in Sulawesi Selatan and Central and East Java (+14 to +16%). Eggs barely move in Java, where they are produced, but jump 13 to 15% in Gorontalo, West Kalimantan and North Sulawesi. |
| 🛒 | **Stocking up saves little.** Freezing chicken bought about 7 weeks ahead saved 7.5% in a typical year, eggs about 5.5%. By 30 days before Lebaran most of the saving is gone. There is no reason to hoard rice, sugar or oil. |

![Which foods really get pricier](reports/figures/spike_vs_placebo.png)

![Price path around Lebaran](reports/figures/event_curves.png)

![Who gets the extra rupiah](reports/figures/who_gets_the_money.png)

<details>
<summary>Province heatmap</summary>

![Provinces](reports/figures/provinces.png)

</details>

## Recommendations

1. **Target pre-Lebaran market operations (operasi pasar) at chicken, beef and eggs.** Chili needs a weather-based early warning, not a holiday one.
2. **Monitor traditional-market margins in the last 10 days.** That is where about half of the chicken and beef rise is added.
3. **Move eggs to Sulawesi and Kalimantan earlier.** A spike far from the farms points to a distribution bottleneck.
4. **For households and warung owners:** buy and freeze chicken 5 to 7 weeks before Lebaran 2027 (10 March 2027). Don't bother hoarding staples.

## Method

* **Event study.** Lebaran moves about 11 days earlier each year, so nine Lebarans fall between mid-March and mid-June. Each is lined up on "days before Lebaran", and prices are compared with the **baseline**: the average 60 to 46 days before, about two weeks before Ramadan. The **uplift** is the average change over the last week (7 to 1 days before).
* **Is it more than chance?** The same uplift is measured at every ordinary week at least 100 days from any Lebaran. This placebo includes inflation, harvests and other holidays. The p-value is the share of 20,000 random sets of nine ordinary windows whose average rose at least as much as the nine Lebarans did. Chicken (p < 0.001) and beef (p < 0.001) survive a Bonferroni correction for testing 10 foods; eggs (p = 0.04) do not, so treat eggs as likely rather than certain.
* **Supply chain split.** At each tier the last-week price minus the baseline, in rupiah per kg, averaged over the nine years. This splits price *changes*, not profit, because traders' own costs (transport, labour, THR bonuses) also rise before Lebaran.
* **Cleaning.** One-off reporting glitches (more than 15% away from the 9-day rolling median) are dropped; weekend and holiday gaps are filled with the last price for up to a week.

### Limitations

* PIHPS is an average of reporting markets. Around Lebaran some markets don't report, which can move the average. Province-level results point the same way (chicken rises in 33 of 34 provinces, beef in all 34), which is reassuring.
* Nine Lebarans is a small sample, and some years had their own crises (garlic and chili in 2019, cooking oil in 2022).
* This is observational data: the analysis shows *when* prices move, not *why*.

## Data

Daily prices from **Bank Indonesia's PIHPS** (Pusat Informasi Harga Pangan Strategis, https://www.bi.go.id/hargapangan), downloaded through the community archive [v0rein/harga-pangan](https://github.com/v0rein/harga-pangan), which republishes the full history as Parquet. Source: Bank Indonesia.

That archive is updated daily, so this repo commits a **pinned extract** (`data/prices.parquet`, 2 MB): 10 foods × 3 tiers (traditional retail, wholesale, producer) × national + 34 provinces, 1 Jan 2018 to 30 Nov 2026. `python -m lebaran.download` rebuilds it.

| Food | PIHPS product |
|---|---|
| Rice (medium) | Beras Kualitas Medium I |
| Chicken | Daging Ayam Ras Segar |
| Beef | Daging Sapi Kualitas 1 |
| Eggs | Telur Ayam Ras Segar |
| Shallots | Bawang Merah Ukuran Sedang |
| Garlic | Bawang Putih Ukuran Sedang |
| Red chili | Cabai Merah Keriting |
| Bird's eye chili | Cabai Rawit Merah |
| Cooking oil (bulk) | Minyak Goreng Curah |
| Sugar | Gula Pasir Lokal |

## Reproduce

```bash
pip install -e ".[dev]"
python -m lebaran.report     # numbers -> reports/results.json, charts -> reports/figures/, website data -> site/data.json
make notebook                # re-run notebooks/case_study.ipynb
pytest                       # unit tests on synthetic data with a planted spike
make site                    # preview the website at http://localhost:8000
```

CI re-runs the whole report on every push and fails if `results.json` changes, so the numbers in this README always match the code.

## Project layout

```
data/prices.parquet          pinned PIHPS extract (committed)
src/lebaran/
  config.py                  foods, tiers, Lebaran dates
  download.py                build the pinned extract from the archive
  analysis.py                event study, placebo test, supply chain split, provinces, stock-up
  charts.py                  README charts (matplotlib)
  report.py                  runs everything
notebooks/case_study.ipynb   the analysis as a narrative
site/                        the website (plain HTML + SVG, no frameworks), deployed to GitHub Pages
tests/                       pytest
```

## Licence

Code: MIT. Price data: Bank Indonesia (PIHPS); redistribution with attribution.
