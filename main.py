from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware # <-- YENİ EKLENEN
import psycopg2
from psycopg2.extras import RealDictCursor

app = FastAPI()

# --- GÜVENLİK İZNİ (CORS) ---
# Bunu eklemezsek HTML dosyası veriyi çekemez!
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Her yerden gelen isteğe izin ver (Geliştirme modu için)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- VERİTABANI AYARLARI ---
DB_CONFIG = {
    "dbname": "tiktakas_db",
    "user": "postgres",
    "password": "1881", 
    "host": "localhost",
    "port": "5432"
}

def baglan():
    try:
        return psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        print(f"Veritabanı Bağlantı Hatası: {e}")
        return None

@app.get("/")
def read_root():
    return {"Durum": "Tik-Takas Backend Çalışıyor!", "Versiyon": "1.0.0"}

@app.get("/matches")
def get_matches():
    conn = baglan()
    if not conn: return {"error": "Veritabanına bağlanılamadı"}
    
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    # EŞLEŞME SORGUSU
    sql_query = """
    SELECT 
        u1.full_name AS kisi_1, i1.title AS urun_1, i1.estimated_value AS deger_1,
        u2.full_name AS kisi_2, i2.title AS urun_2, i2.estimated_value AS deger_2,
        ABS(i1.estimated_value - i2.estimated_value) AS fiyat_farki,
        CASE WHEN i1.estimated_value > i2.estimated_value THEN u2.full_name ELSE u1.full_name END AS odeyecek_kisi
    FROM items i1
    JOIN swap_preferences sp1 ON i1.id = sp1.item_id
    JOIN items i2 ON i2.id != i1.id
    JOIN swap_preferences sp2 ON i2.id = sp2.item_id
    JOIN users u1 ON i1.owner_id = u1.id
    JOIN users u2 ON i2.owner_id = u2.id
    WHERE 
        i2.title ILIKE '%' || split_part(sp1.keywords, ',', 1) || '%'
        AND i1.title ILIKE '%' || split_part(sp2.keywords, ',', 1) || '%'
        AND i1.id < i2.id;
    """
    
    cur.execute(sql_query)
    matches = cur.fetchall()
    cur.close()
    conn.close()
    return {"total_matches": len(matches), "data": matches}
# --- main.py DOSYASININ EN ALTINA EKLE ---

@app.get("/categories")
def get_categories():
    conn = baglan()
    if not conn: return {"error": "DB Hatası"}
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    # Sadece ana kategorileri çek (Vasıta, Elektronik)
    cur.execute("SELECT id, name, slug, icon_code FROM categories")
    cats = cur.fetchall()
    
    cur.close()
    conn.close()
    return cats

@app.get("/attributes/{category_slug}/{attribute_name}")
def get_root_attributes(category_slug: str, attribute_name: str):
    """
    Örn: /attributes/vasita/Marka -> BMW, Mercedes, Audi getirir.
    """
    conn = baglan()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    # 1. Kategorinin ID'sini bul
    cur.execute("SELECT id FROM categories WHERE slug = %s", (category_slug,))
    cat_row = cur.fetchone()
    if not cat_row: return []
    
    # 2. Özelliğin (Marka) ID'sini bul
    cur.execute("""
        SELECT id FROM category_attributes 
        WHERE category_id = %s AND attribute_name = %s
    """, (cat_row['id'], attribute_name))
    attr_row = cur.fetchone()
    if not attr_row: return []
    
    # 3. O özelliğin SEÇENEKLERİNİ getir (Sadece en üst seviye, parent_id NULL olanlar)
    cur.execute("""
        SELECT id, label FROM attribute_values 
        WHERE attribute_id = %s AND parent_id IS NULL
        ORDER BY label ASC
    """, (attr_row['id'],))
    
    values = cur.fetchall()
    conn.close()
    return values

@app.get("/attributes/children/{parent_id}")
def get_child_attributes(parent_id: int):
    """
    Örn: BMW seçildi (ID: 10). /attributes/children/10 -> 3 Serisi, 5 Serisi getirir.
    """
    conn = baglan()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    cur.execute("""
        SELECT id, label FROM attribute_values 
        WHERE parent_id = %s
        ORDER BY label ASC
    """, (parent_id,))
    
    values = cur.fetchall()
    conn.close()
    return values