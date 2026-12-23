# Zippto Night Owl: are late-night orders making or losing money?

**Answer:** losing. Night margin is -₹21.52 per order vs +₹97.17 by day. Free delivery raises night order frequency 14.9% but lowers contribution, and the lift fades to zero by week 8.

- Live dashboard: https://zippto-night-owl-bczdwz898fwmzwouatuvmk.streamlit.app/
- Report and CFO memo: [outputs/Zippto_Report.pdf](outputs/Zippto_Report.pdf)
- SQL: [sql/](sql) · Analysis: [analysis.py](analysis.py) · Cross-check: [check.py](check.py)

## Reproduce
Unzip the challenge dataset into `data/raw/`, then:

    pip install -r requirements.txt
    python analysis.py
    python check.py
    python report.py
    streamlit run app/app.py
