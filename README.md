<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg?v=4">
  <img src="assets/banner.svg?v=4" width="100%" alt="deep space: the milky way, ie as a blue star, saturn, an ocean world with its moon, a red planet, and a starship">
</picture>

# motivated & aspiring big data engineer (with ML focus)

<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/typing-light.svg">
  <img src="assets/typing.svg" alt="know you are loved. know it, own it.">
</picture>

**data & business analytics + business administration @ IE university · born and raised in tokyo 🇯🇵**

i'm hiroyuki sen (hiro), a dual-degree student at IE University in madrid (class of 2029).  
i was born and raised in tokyo, i'm half chinese, and i did the ib diploma at st. mary's international school.

i study data analytics, but the part i enjoy most is the engineering underneath it: getting messy data from many sources into one clean place, and building machine learning on top that still holds up when the data gets big. that's where i'm heading: big data engineering, with a focus on ml. not pure computer science, but the data person who can also build the system.  
i like building the whole pipeline myself, from pulling and parsing messy public data to the models and charts that turn it into an answer someone can act on. i care about getting the numbers right before opinions get attached to them. right now i'm pointing all of this at energy and climate, because i love nature.

before uni i spent three years working part-time in tokyo, managing a ramen shop floor and teaching english, so i'm used to real responsibility and real customers.

[![linkedin](https://img.shields.io/badge/linkedin-hiroyukisen-1a1b26?style=flat-square&labelColor=24283b&color=1a1b26)](https://linkedin.com/in/hiroyukisen) [![email](https://img.shields.io/badge/email-senhiroyuki99%40gmail.com-1a1b26?style=flat-square&labelColor=24283b&color=1a1b26)](mailto:senhiroyuki99@gmail.com) [![portfolio](https://img.shields.io/badge/portfolio-hiroyukisen.com-1a1b26?style=flat-square&labelColor=24283b&color=1a1b26)](https://hiroyukisen.com) [![unsplash](https://img.shields.io/badge/unsplash-%40hiroyukisenn-1a1b26?style=flat-square&labelColor=24283b&color=1a1b26)](https://unsplash.com/@hiroyukisenn)

<p align="center">
  <a href="assets/fuji.svg"><img src="assets/fuji.svg" alt="Mount Fuji turning slowly in 3D at dusk, with a red sun and a passing train, drawn in colour ASCII" width="620"></a>
</p>

## dashboard

<p>
  <img src="assets/streak.svg" width="50%" alt="contribution streak"><img src="assets/langs.svg" width="50%" alt="top languages">
  <a href="https://github.com/knowyouareloved/kaze"><img src="assets/kaze.svg" width="100%" alt="kaze live: daily build progress, tests, and solar curtailment across Japan this fiscal year"></a>
</p>

## lately

**[kaze 風](https://github.com/knowyouareloved/kaze)** · building now  
on sunny days japan switches solar farms off because the grid can't take the power (出力制御). a 60-day build in public toward a live nightly forecast of tomorrow's solar power and the chance it gets switched off. built so far: the half-hourly files of nine grid operators, parsed into one tidy table and kept in a partitioned parquet store that duckdb queries and data contracts check, plus weather data, the holiday calendar and certified solar and wind capacity by area. next: a pvlib physics model, lightgbm with calibrated probabilities, honest rolling backtests, and a github actions pipeline that scores itself in public every day.

**[scott summers](https://github.com/knowyouareloved/scott-summers)** · new  
your spending, the companies behind it, and honest forecasts of both. one repo that joins [spendscape](https://hiroyukisen.com/Scott-Summers/spendscape/?demo) and [tokyo comps](https://hiroyukisen.com/Scott-Summers/tokyo-comps/) with a forecasting lab in between. the pipeline reads 1,612 annual and 3,459 quarterly and half-year reports of 136 japanese listed companies straight from edinet, with every stored figure traced back to its filing. two pre-registered studies asked whether anything could forecast those companies better than simple rules ("same as last year", or arithmetic on the reports filed so far). neither could show it, so the pages use the simple rules and print beside every range how often such ranges held before. a negative result, reported as one. spendscape is the household end: a columnar data engine in a browser tab that reads your bank exports, de-duplicates them, balances every import to the row, and matches the shops you pay to the listed companies behind them. your data never leaves the tab.

**[rumu](https://github.com/knowyouareloved/rumu)** · [open the app](https://hiroyukisen.com/rumu/)  
"rizz up, money up": a private texting coach that knows your actual chat. it reads whatsapp, LINE, instagram and telegram exports on your device and shows who writes, who starts, the silences and the words, every chart with a sentence and a table. paste a message and it drafts three replies in your voice, each with the reason behind it; if they said no or asked for space, it writes nothing and says why. a language model only sees what you've read and agreed to send, and the device checks every number and quote it writes against the chat. installable, works offline, english / spanish / japanese. it started as my python cli and is now a typescript and react web app.

**[fuji clear sky](https://github.com/knowyouareloved/fuji-clear-sky)** · weekend experiment  
can i predict tomorrow's clear-sky days at lake kawaguchiko from today's weather? ten years of open-meteo reanalysis, a time-based split (train 2016–23, test 2024–25) and every run tracked in mlflow. about 43% of january days are clear, only about 4% in june and september. plain logistic regression lost to "tomorrow = today" (f1 0.262 vs 0.358), class weights fixed it (0.459), and a random forest added nothing, so the simple model stays. a github action posts tomorrow's score every evening.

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

[![skills](https://skillicons.dev/icons?i=py,r,js,ts,react,html,css,mongodb,redis,docker,linux,git,githubactions,ps,ai&theme=dark)](https://github.com/knowyouareloved)

also: `SQL` `DuckDB` `Parquet` `MLflow` `Neo4j` `Excel` `Lightroom`

**working towards**  
mongodb associate data modeler (in progress), github foundations, datacamp data engineer associate

**languages**  
english and japanese (fluent), mandarin and shanghainese (basic), spanish (learning)

**hobbies**  
snowboarding, photography ([unsplash](https://unsplash.com/@hiroyukisenn)), cycling, and wrestling back at school.

