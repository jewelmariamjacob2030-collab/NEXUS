import os
import pandas as pd
import pymysql

def get_connection():
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "nexus_db"),
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )

def load_firs_from_db(fallback_csv: str = "data/sample_firs.csv") -> pd.DataFrame:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT record_id, record_date AS date, location, officer, narrative "
                "FROM fir_records ORDER BY record_date, record_id"
            )
            rows = cur.fetchall()
        if rows:
            return pd.DataFrame(rows)
        # First run: seed MySQL from sample CSV if table is empty
        seed_df = pd.read_csv(fallback_csv)
        upsert_firs(seed_df)
        return seed_df
    finally:
        conn.close()

def upsert_firs(df: pd.DataFrame) -> None:
    if df.empty:
        return
    conn = get_connection()
    try:
        sql = """
            INSERT INTO fir_records (record_id, record_date, location, officer, narrative)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                record_date = VALUES(record_date),
                location = VALUES(location),
                officer = VALUES(officer),
                narrative = VALUES(narrative)
        """
        params = [
            (
                str(r["record_id"]).strip(),
                str(r["date"]).strip(),
                str(r["location"]).strip(),
                str(r.get("officer", "Unknown")).strip(),
                str(r["narrative"]).strip(),
            )
            for _, r in df.iterrows()
        ]
        with conn.cursor() as cur:
            cur.executemany(sql, params)
    finally:
        conn.close()

def load_aliases_from_db() -> dict:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT alias_name, canonical_name FROM entity_aliases")
            return {row["alias_name"]: row["canonical_name"] for row in cur.fetchall()}
    finally:
        conn.close()

def save_alias_to_db(alias_name: str, canonical_name: str) -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO entity_aliases (alias_name, canonical_name) VALUES (%s, %s) "
                "ON DUPLICATE KEY UPDATE canonical_name = VALUES(canonical_name)",
                (alias_name, canonical_name),
            )
    finally:
        conn.close()

def clear_aliases_in_db() -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM entity_aliases")
    finally:
        conn.close()