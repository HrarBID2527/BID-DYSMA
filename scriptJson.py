import json
import mysql.connector
import sys

# ── Configurazione ──────────────────────────────────────────────
JSON_FILE = r"C:\Users\matteo.lissiotto\Desktop\json\games.json"
DB_CONFIG = {
    "host":     "localhost",
    "port":     3306,
    "user":     "root",
    "password": "root",
    "database": "stockgiochi",
}
TABLE_NAME = "stockgiochi"
# ────────────────────────────────────────────────────────────────


def to_csv(value):
    """Converte array o dict in stringa separata da virgole."""
    if isinstance(value, list):
        flat = []
        for item in value:
            if isinstance(item, dict):
                flat.append(str(list(item.values())[0]) if item else "")
            else:
                flat.append(str(item))
        return ", ".join(flat)
    elif isinstance(value, dict):
        return ", ".join(str(k) for k in value.keys())
    return str(value) if value is not None else ""


def flatten_record(app_id, data):
    """Appiattisce un record del JSON in un dict MySQL-friendly."""
    record = {"app_id": int(app_id)}

    scalar_fields = [
        "name", "release_date", "required_age", "price", "dlc_count",
        "detailed_description", "about_the_game", "short_description",
        "reviews", "header_image", "website", "support_url", "support_email",
        "windows", "mac", "linux", "metacritic_score", "metacritic_url",
        "achievements", "recommendations", "notes", "user_score", "score_rank",
        "positive", "negative", "estimated_owners", "average_playtime_forever",
        "average_playtime_2weeks", "median_playtime_forever",
        "median_playtime_2weeks", "discount", "peak_ccu",
    ]

    array_fields = [
        "supported_languages", "full_audio_languages", "developers",
        "publishers", "categories", "genres", "tags",
    ]

    for f in scalar_fields:
        record[f] = data.get(f)

    for f in array_fields:
        record[f] = to_csv(data.get(f, []))

    # screenshots e movies: conta + prima URL
    record["screenshots_count"] = len(data.get("screenshots", []))
    record["first_screenshot"]  = (data.get("screenshots") or [""])[0]
    record["movies_count"]      = len(data.get("movies", []))

    return record


CREATE_TABLE_SQL = f"""
CREATE TABLE IF NOT EXISTS `{TABLE_NAME}` (
    app_id                   INT PRIMARY KEY,
    name                     TEXT,
    release_date             TEXT,
    required_age             INT,
    price                    DECIMAL(10,2),
    dlc_count                INT,
    detailed_description     LONGTEXT,
    about_the_game           LONGTEXT,
    short_description        TEXT,
    reviews                  TEXT,
    header_image             TEXT,
    website                  TEXT,
    support_url              TEXT,
    support_email            TEXT,
    windows                  TINYINT(1),
    mac                      TINYINT(1),
    linux                    TINYINT(1),
    metacritic_score         INT,
    metacritic_url           TEXT,
    achievements             INT,
    recommendations          INT,
    notes                    TEXT,
    supported_languages      TEXT,
    full_audio_languages     TEXT,
    developers               TEXT,
    publishers               TEXT,
    categories               TEXT,
    genres                   TEXT,
    tags                     TEXT,
    screenshots_count        INT,
    first_screenshot         TEXT,
    movies_count             INT,
    user_score               INT,
    score_rank               TEXT,
    positive                 INT,
    negative                 INT,
    estimated_owners         TEXT,
    average_playtime_forever INT,
    average_playtime_2weeks  INT,
    median_playtime_forever  INT,
    median_playtime_2weeks   INT,
    discount                 TEXT,
    peak_ccu                 INT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

INSERT_SQL = f"""
INSERT INTO `{TABLE_NAME}` (
    app_id, name, release_date, required_age, price, dlc_count,
    detailed_description, about_the_game, short_description, reviews,
    header_image, website, support_url, support_email,
    windows, mac, linux, metacritic_score, metacritic_url,
    achievements, recommendations, notes,
    supported_languages, full_audio_languages, developers, publishers,
    categories, genres, tags,
    screenshots_count, first_screenshot, movies_count,
    user_score, score_rank, positive, negative, estimated_owners,
    average_playtime_forever, average_playtime_2weeks,
    median_playtime_forever, median_playtime_2weeks,
    discount, peak_ccu
) VALUES (
    %(app_id)s, %(name)s, %(release_date)s, %(required_age)s, %(price)s, %(dlc_count)s,
    %(detailed_description)s, %(about_the_game)s, %(short_description)s, %(reviews)s,
    %(header_image)s, %(website)s, %(support_url)s, %(support_email)s,
    %(windows)s, %(mac)s, %(linux)s, %(metacritic_score)s, %(metacritic_url)s,
    %(achievements)s, %(recommendations)s, %(notes)s,
    %(supported_languages)s, %(full_audio_languages)s, %(developers)s, %(publishers)s,
    %(categories)s, %(genres)s, %(tags)s,
    %(screenshots_count)s, %(first_screenshot)s, %(movies_count)s,
    %(user_score)s, %(score_rank)s, %(positive)s, %(negative)s, %(estimated_owners)s,
    %(average_playtime_forever)s, %(average_playtime_2weeks)s,
    %(median_playtime_forever)s, %(median_playtime_2weeks)s,
    %(discount)s, %(peak_ccu)s
) ON DUPLICATE KEY UPDATE name=VALUES(name);
"""


def main():
    print(f"📂 Carico {JSON_FILE}...")
    with open(JSON_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    print(f"✅ {len(data)} giochi trovati nel JSON")

    print("🔌 Connessione a MySQL...")
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    print(f"🛠  Creo tabella '{TABLE_NAME}' se non esiste...")
    cursor.execute(CREATE_TABLE_SQL)
    conn.commit()

    print("⬆️  Importazione in corso...")
    ok = 0
    errors = 0
    for app_id, game_data in data.items():
        try:
            record = flatten_record(app_id, game_data)
            cursor.execute(INSERT_SQL, record)
            ok += 1
            if ok % 1000 == 0:
                conn.commit()
                print(f"   ... {ok} righe inserite")
        except Exception as e:
            errors += 1
            print(f"   ⚠️  Errore su app_id {app_id}: {e}", file=sys.stderr)

    conn.commit()
    cursor.close()
    conn.close()

    print(f"\n🎉 Importazione completata: {ok} righe OK, {errors} errori")


if __name__ == "__main__":
    main()