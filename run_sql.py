import duckdb

con = duckdb.connect()
con.execute(open("sql/01_clean.sql").read())   # builds the clean tables

queries = [q for q in open("sql/02_questions.sql").read().split(";") if q.strip()]
for number, query in enumerate(queries, 1):
    print(f"\n--- Q{number} ---")
    print(con.execute(query).df().to_string(index=False))
