import sqlite3
from typing import Any, Dict, List, Optional

DB_PATH = "citations.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS businesses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            country TEXT NOT NULL,
            name TEXT,
            address TEXT,
            phone TEXT,
            email TEXT,
            category TEXT,
            description TEXT,
            hours TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS citations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_id INTEGER NOT NULL,
            site_name TEXT NOT NULL,
            site_url TEXT NOT NULL,
            country TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            listing_url TEXT DEFAULT '',
            note TEXT DEFAULT '',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (business_id) REFERENCES businesses (id)
        )
        """
    )
    conn.commit()
    conn.close()


def save_business(nap: Dict[str, Any]) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO businesses (url, country, name, address, phone, email, category, description, hours)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            nap.get("url", ""),
            nap.get("country", "Pakistan"),
            nap.get("name", ""),
            nap.get("address", ""),
            nap.get("phone", ""),
            nap.get("email", ""),
            nap.get("category", ""),
            nap.get("description", ""),
            nap.get("hours", "Mon-Sat: 9:00 AM - 6:00 PM"),
        ),
    )
    business_id = cur.lastrowid
    conn.commit()
    conn.close()
    return int(business_id)


def seed_citations(business_id: int, sites: List[Dict[str, str]]) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM citations WHERE business_id = ?", (business_id,))
    for site in sites:
        cur.execute(
            """
            INSERT INTO citations (business_id, site_name, site_url, country, status, listing_url, note)
            VALUES (?, ?, ?, ?, 'Pending', '', '')
            """,
            (business_id, site["name"], site["url"], site["country"]),
        )
    conn.commit()
    conn.close()


def update_citation(
    business_id: int,
    site_name: str,
    status: str,
    listing_url: str = "",
    note: str = "",
) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE citations
        SET status = ?, listing_url = ?, note = ?, updated_at = CURRENT_TIMESTAMP
        WHERE business_id = ? AND site_name = ?
        """,
        (status, listing_url, note, business_id, site_name),
    )
    conn.commit()
    conn.close()


def get_citations(business_id: Optional[int] = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    if business_id is not None:
        cur.execute(
            "SELECT * FROM citations WHERE business_id = ? ORDER BY id ASC",
            (business_id,),
        )
    else:
        cur.execute("SELECT * FROM citations ORDER BY id DESC LIMIT 100")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows
