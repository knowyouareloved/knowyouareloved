<img src="assets/wave-top.svg" width="100%" alt="">

# motivated & aspiring big data engineer (with ML focus)

<img src="assets/typing.svg" alt="pipelines that hold up when the data gets big · machine learning on top, honest numbers first · tokyo → madrid → next stop: big data × ml · know you are loved. know it, own it.">

**big data engineering × machine learning · data & business analytics + business administration @ IE university · born and raised in tokyo 🇯🇵**

i'm hiroyuki sen (hiro), a dual-degree student at IE University in madrid (class of 2029).  
i was born and raised in tokyo, i'm half chinese, and i did the ib diploma at st. mary's international school.

i study data analytics, but the part i enjoy most is the engineering underneath it: getting messy data from many sources into one clean place, and building machine learning on top that still holds up when the data gets big. that's where i'm heading: big data engineering, with a focus on ml. not pure computer science, but the data person who can also build the system.  
i like building the whole pipeline myself, from pulling and parsing messy public data to the models and charts that turn it into an answer someone can act on. i care about getting the numbers right before opinions get attached to them. right now i'm pointing all of this at energy and climate, because i love nature.

before uni i spent three years working part-time in tokyo, managing a ramen shop floor and teaching english, so i'm used to real responsibility and real customers.

**know you are loved. know it, own it.**

[![linkedin](https://img.shields.io/badge/linkedin-hiroyukisen-1a1b26?style=flat-square&logo=linkedin&logoColor=7aa2f7&labelColor=24283b&color=1a1b26)](https://linkedin.com/in/hiroyukisen) [![email](https://img.shields.io/badge/email-senhiroyuki99%40gmail.com-1a1b26?style=flat-square&logo=gmail&logoColor=f7768e&labelColor=24283b&color=1a1b26)](mailto:senhiroyuki99@gmail.com) [![portfolio](https://img.shields.io/badge/portfolio-hiroyukisen.com-1a1b26?style=flat-square&logo=googlechrome&logoColor=e0af68&labelColor=24283b&color=1a1b26)](https://hiroyukisen.com) [![unsplash](https://img.shields.io/badge/unsplash-%40hiroyukisenn-1a1b26?style=flat-square&logo=unsplash&logoColor=c0caf5&labelColor=24283b&color=1a1b26)](https://unsplash.com/@hiroyukisenn)

<p align="center">
  <a href="assets/fuji.svg"><img src="assets/fuji.svg" alt="Mount Fuji turning slowly in 3D at dusk, with a red sun and a passing train, drawn in colour ASCII" width="620"></a>
</p>

## dashboard

<p>
  <img src="assets/stats.svg" width="49%" alt="github stats">
  <img src="assets/streak.svg" width="49%" alt="contribution streak">
</p>
<p>
  <img src="assets/langs.svg" width="49%" alt="top languages">
  <img src="assets/activity.svg" width="49%" alt="contributions per day, last 60 days">
</p>
<p>
  <a href="https://github.com/knowyouareloved/kaze"><img src="assets/kaze.svg" width="99%" alt="kaze live: daily build progress, tests, and solar curtailment across Japan this fiscal year"></a>
</p>

<sub>rebuilt every day by a github actions job in this repo (<code>scripts/cards.py</code>): numbers come straight from the github api and kaze's own data, no third-party stat services.</sub>

## lately

<img src="assets/departures.svg" width="99%" alt="departures board: kaze, tokyo comps, spendscape, chatty analyzer">

**[kaze 風](https://github.com/knowyouareloved/kaze)** · building now  
on sunny days japan switches solar farms off because the grid can't take the power (出力制御). a 60-day build in public toward a live nightly forecast of tomorrow's solar power and the chance it gets switched off: the grid operators' half-hourly data, archived weather forecasts and a pvlib physics model, lightgbm with probability ranges and calibrated probabilities, honest rolling backtests, and a github actions pipeline that scores itself every day. one shippable step a day, tests and ci from day one.

**[tokyo comps](https://github.com/knowyouareloved/tokyo-comps)** · [live](https://hiroyukisen.com/tokyo-comps/)  
a data pipeline over 24 japanese listed companies' annual reports, built straight from edinet, the fsa's filing system. python pulls each company's annual report (有価証券報告書) every month on github actions, maps japanese gaap, ifrs and us gaap line items to one set of definitions, and records the exact xbrl element behind every number. every month it rebuilds one clean, traceable dataset; a small bilingual site (english / japanese) reads it so you can compare companies side by side.

**[spendscape](https://github.com/knowyouareloved/spendscape)** · [live demo](https://hiroyukisen.com/spendscape/?demo)  
a small columnar data engine in a browser tab, with a personal-finance dashboard on top. drop in every bank export you have: overlapping files are de-duplicated, broken rows are set aside with a reason, and the import always balances (rows read = loaded + duplicates + quarantined). every total can show the rows behind it, down to the file and line. typed-array columns with a dictionary, one web worker, and the original row-by-row code kept as the reference the engine has to match to the cent. vanilla js, zero dependencies, no backend: your data never leaves the tab.

**[chatty analyzer](https://github.com/knowyouareloved/chatty-analyzer)**  
turns a whatsapp chat export into an honest, data-backed relationship report. local-first parsing and stats in python, an excerpt selector that picks what a human analyst would read, an llm narrator that can only make claims backed by a computed stat or a real quote, and a self-contained html report with hand-made svg charts. bilingual in english and spanish, packaged as a claude skill.

## best

**photographer @ unsplash** · 2020–now  
independent photographer for unsplash+ clients. **346 published photos, 11M+ all-time views**, featured in multiple editorial collections.

## previously

**finance lab @ IEU labs x caixabank asset management** · madrid, jan–jul 2025  
analysed investment portfolios through an esg framework on a project sponsored by caixabank am, and researched venture capital firms investing in high-growth tech.

**marketing intern @ TBWA\HAKUHODO** · tokyo, summer 2023  
social media marketing research and market data for clients including mcdonald's and p&g. also worked with the cfo to learn how budgets are managed at a large global creative agency.

**associate manager @ kairikiya ramen (魁力屋)** · tokyo, 2021–2024  
part-time tier-3 management role. certified to train new staff on the job, and ran kitchen operations, inventory and the till.

**assistant english teacher @ guarantee language** · tokyo, 2021–2024  
taught business and everyday english to students aged 2 to 80, and covered classes as a substitute.

## at IE

**football analytics nosql platform** · advanced data structures & storage  
a multi-model nosql platform: mongodb for player profiles, neo4j for relationship mapping, redis for real-time caching. presented with a live demo.

**zara smart returns** · business data & it  
a digital transformation of zara's reverse logistics: as-is and to-be bpmn processes, an erd, ui mock-ups and an excel kpi dashboard.

**data preparation for machine learning** · ai-machine learning foundations  
compared missing-value imputation, scaling and encoding techniques on a building permits dataset of 198,900 records.

**financial officer @ IE university asia club** · 2024–now  
running the club's treasury.

## awards

- **kpass speech contest**: gold 2021, silver 2022, gold 2023
- **asij model un**: honourable mention 2022
- **st. mary's communication technology award** 2022

## stack

[![skills](https://skillicons.dev/icons?i=py,r,js,html,css,mongodb,redis,docker,linux,git,githubactions,ps,ai&theme=dark)](https://github.com/knowyouareloved)

also: `SQL` `DuckDB` `Neo4j` `Excel` `Lightroom`

![Top languages](https://github-readme-stats.vercel.app/api/top-langs/?username=knowyouareloved&layout=compact)

**languages**  
english and japanese (fluent), mandarin and shanghainese (basic), spanish (learning)

**hobbies**  
snowboarding, photography ([unsplash](https://unsplash.com/@hiroyukisenn)), cycling, and wrestling back at school.

<img src="assets/wave-bottom.svg" width="100%" alt="">
