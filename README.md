<div align="center">

# 🌙 Zippto Night Owl

**Are late-night grocery orders making or losing money?**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-SQL-FFF000?logo=duckdb&logoColor=black)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Author](https://img.shields.io/badge/Author-Mallareddygari%20Gayathri-8B7CF6)](https://github.com/Gayathri-Reddy874)

![Topic](https://img.shields.io/badge/topic-data--analytics-blue)
![Topic](https://img.shields.io/badge/topic-unit--economics-blue)
![Topic](https://img.shields.io/badge/topic-a%2Fb--testing-blue)
![Topic](https://img.shields.io/badge/topic-quick--commerce-blue)

[Live dashboard](https://zippto-night-owl-bczdwz898fwmzwouatuvmk.streamlit.app/) · [Report and CFO memo](outputs/Zippto_Report.pdf) · [SQL](sql/)

</div>

---

## 📌 Problem statement
Zippto, a 10-minute grocery app, launched midnight-to-4 AM delivery in 4 cities and waived the delivery fee for a random half of users. The CFO thinks nights burn cash. Growth says they build a habit. This project settles it with 16 weeks of data (about 300,000 orders).

## ✅ Verdict
**Night orders lose money, and free delivery does not fix it.**

| Metric (since 28 Sep 2026) | Night | Day |
|---|---:|---:|
| Contribution margin per order | **-₹21.52** | ₹97.17 |
| Average order value | ₹475.08 | ₹575.30 |
| On-time delivery | 80.31% | 66.58% |
| Refund rate | 2.72% | 1.81% |

- Free delivery raised night orders per user by **14.9%**, but total contribution per user fell by 2.0%.
- The lift faded from 36.6% in week 1 to about zero in week 8.

**Recommendation:** end free night delivery, pause nights in Gurugram and Hyderabad, and keep Bengaluru and Mumbai on an 8-week trial.

## 🧭 Approach
1. **Clean:** remove 3,702 duplicate rows and test orders, map city spellings, convert UTC timestamps to IST and link refunds to their orders.
2. **Unit economics:** 22% of (GMV - discount) + delivery fee, minus rider, packaging and night store cost (including empty store-nights).
3. **Experiment:** check randomisation, then measure conversion, frequency, order value and margin with 95% confidence intervals, plus a novelty check.
4. **Validate:** re-compute key figures in pandas and compare them with the SQL output.
5. **Communicate:** dashboard, report and one-page CFO memo.

## 📊 Dashboard
Filters for city, hour band, week and experiment group, with city → store → order drill-down, experiment results and a 4-week night demand forecast.

## 🗂️ Project structure
```
zippto-night-owl/
├── app/
│   ├── app.py              # Streamlit dashboard
│   └── requirements.txt    # deployment libraries
├── sql/
│   ├── 01_clean.sql        # cleaning and final orders table
│   └── 02_questions.sql    # the 12 business questions
├── data/                   # cleaned data and result files
├── outputs/
│   ├── results.md          # result tables
│   └── Zippto_Report.pdf   # report and CFO memo
├── .streamlit/config.toml  # dashboard theme
├── analysis.py             # full analysis pipeline
├── check.py                # independent cross-check
├── report.py               # builds the PDF
├── requirements.txt
├── LICENSE
└── README.md
```

## 🚀 Run locally
Unzip the challenge dataset into `data/raw/` (not included in this repo), then:

```bash
pip install -r requirements.txt
python analysis.py
python check.py
python report.py
streamlit run app/app.py
```

## ⚠️ Limitations
- The experiment covers only 8 weeks.
- City recommendations for a paid-only scenario are estimates from the control group, not tested results.
- Refunds are not in the headline margin; deducting them gives -₹34.44 per night order.

## 🤖 AI use
AI (Claude) helped write the code and report. Checks and the mistakes it made are described in the report's AI judgment section.

## 👩‍💻 Author
**Mallareddygari Gayathri**

[GitHub](https://github.com/Gayathri-Reddy874) · [LinkedIn](https://linkedin.com/in/mallareddygari-gayathri) · [Email](mailto:gayathrireddy18125@gmail.com)

---

## 📄 License

Code is released under the [MIT License](LICENSE). The dataset belongs to the challenge organisers.
