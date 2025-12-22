import psycopg2
import random

# --- VERİTABANI AYARLARI ---
DB_CONFIG = {
    "dbname": "tiktakas_db",
    "user": "postgres",
    "password": "1881",  # <-- Şifreni buraya yaz
    "host": "localhost",
    "port": "5432"
}

def baglan():
    try:
        return psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        print(f"❌ Veritabanı Hatası: {e}")
        return None

def dummy_data_bas():
    conn = baglan()
    if not conn: return
    cur = conn.cursor()

    print("🚀 Dummy Data (Sahte Veri) Üretimi Başlıyor...")

    # 1. KULLANICILARI OLUŞTUR (5 Kişi)
    users = [
        ("Ahmet Yılmaz", "ahmet@tiktakas.com"),
        ("Mehmet Demir", "mehmet@tiktakas.com"),
        ("Ayşe Kaya", "ayse@tiktakas.com"),
        ("Fatma Çelik", "fatma@tiktakas.com"),
        ("Can Yıldız", "can@tiktakas.com")
    ]
    
    user_ids = []
    print("\n👤 Kullanıcılar Ekleniyor...")
    for name, email in users:
        cur.execute("""
            INSERT INTO users (full_name, email, password_hash, location, is_verified, rating)
            VALUES (%s, %s, 'hash123', 'İstanbul, Kadıköy', TRUE, 4.8)
            ON CONFLICT (email) DO UPDATE SET full_name = EXCLUDED.full_name -- Zaten varsa güncelle
            RETURNING id;
        """, (name, email))
        user_ids.append(cur.fetchone()[0])
    
    print(f"✅ {len(user_ids)} kullanıcı oluşturuldu.")

    # 2. İLANLARI OLUŞTUR (Have)
    # Önce Kategori ve Marka ID'lerini bulalım ki rastgele atamayalım
    cur.execute("SELECT id FROM categories WHERE slug = 'vasita'")
    cat_vasita = cur.fetchone()[0]
    
    cur.execute("SELECT id FROM categories WHERE slug = 'elektronik'")
    cat_elektronik = cur.fetchone()[0]

    # Senaryolar: Kim ne satıyor?
    # (Ahmet: BMW satıyor, Mehmet: iPhone satıyor, Ayşe: Fiat satıyor)
    ilanlar = [
        # User 0 (Ahmet) - BMW 320i Satıyor - Değeri: 1.5M TL
        (user_ids[0], cat_vasita, "Temiz BMW 320i Sahibinden", 1500000, "BMW", "3 Series"),
        
        # User 1 (Mehmet) - iPhone 14 Pro Satıyor - Değeri: 60.000 TL
        (user_ids[1], cat_elektronik, "iPhone 14 Pro Çiziksiz", 60000, "Apple", "iPhone 14 Pro"),
        
        # User 2 (Ayşe) - Fiat Egea Satıyor - Değeri: 800.000 TL
        (user_ids[2], cat_vasita, "Aile Aracı Fiat Egea", 800000, "Fiat", "Egea Sedan"),
        
        # User 3 (Fatma) - Samsung S23 Satıyor - Değeri: 45.000 TL
        (user_ids[3], cat_elektronik, "Samsung S23 Ultra Kutulu", 45000, "Samsung", "Galaxy S23"),
        
        # User 4 (Can) - Mercedes C180 Satıyor - Değeri: 1.8M TL
        (user_ids[4], cat_vasita, "Mercedes C180 AMG Paket", 1800000, "Mercedes-Benz", "C-Class")
    ]

    item_ids = []
    print("\n📦 İlanlar Ekleniyor...")
    
    for uid, cat_id, title, price, marka_txt, model_txt in ilanlar:
        # İlanı Ekle
        cur.execute("""
            INSERT INTO items (owner_id, category_id, title, description, estimated_value, status, location_city)
            VALUES (%s, %s, %s, 'Çok temiz, doktordan.', %s, 'active', 'İstanbul')
            RETURNING id;
        """, (uid, cat_id, title, price))
        new_item_id = cur.fetchone()[0]
        item_ids.append(new_item_id)

        # Özelliklerini (Marka/Model) Eşle
        # Veritabanından o markanın ID'sini buluyoruz (Seed Data'dan)
        cur.execute("SELECT id FROM attribute_values WHERE label = %s", (marka_txt,))
        marka_row = cur.fetchone()
        if marka_row:
            # item_attribute_values tablosuna ekle (Basitleştirilmiş)
            pass 
            # (Burada detaylı attribute insert yapmıyorum, kod uzamasın diye. 
            # Eşleşme mantığı için şimdilik Title ve Price yeterli)

    print(f"✅ {len(item_ids)} ilan eklendi.")

    # 3. TAKAS TERCİHLERİ (Want) - EŞLEŞMENİN KALBİ
    # Buradaki senaryo şu:
    # Ahmet (BMW satıyor) -> Mercedes İstiyor (Can'da var!) -> EŞLEŞMELİ
    # Mehmet (iPhone satıyor) -> Samsung İstiyor (Fatma'da var!) -> EŞLEŞMELİ
    
    print("\n❤️  Takas Tercihleri (WANT) Giriliyor...")

    # Ahmet (Item 0: BMW) -> İstediği: Mercedes C-Class
    cur.execute("""
        INSERT INTO swap_preferences (item_id, keywords, min_value, max_value)
        VALUES (%s, 'Mercedes, C180, AMG', 1600000, 2000000);
    """, (item_ids[0],)) # Ahmet'in ilanı

    # Can (Item 4: Mercedes) -> İstediği: BMW
    cur.execute("""
        INSERT INTO swap_preferences (item_id, keywords, min_value, max_value)
        VALUES (%s, 'BMW, 320i, M Sport', 1400000, 1600000);
    """, (item_ids[4],)) # Can'ın ilanı

    # Mehmet (Item 1: iPhone) -> İstediği: Samsung S23
    cur.execute("""
        INSERT INTO swap_preferences (item_id, keywords, min_value, max_value)
        VALUES (%s, 'Samsung, Android, S23', 40000, 50000);
    """, (item_ids[1],))

    # Fatma (Item 3: Samsung) -> İstediği: iPhone 14
    cur.execute("""
        INSERT INTO swap_preferences (item_id, keywords, min_value, max_value)
        VALUES (%s, 'iPhone, Apple, 14 Pro', 55000, 65000);
    """, (item_ids[3],))

    conn.commit()
    cur.close()
    conn.close()
    print("\n✨ İŞLEM TAMAM! 2 Tane 'Perfect Match' senaryosu kuruldu:")
    print("1. Ahmet (BMW) <---> Can (Mercedes)")
    print("2. Mehmet (iPhone) <---> Fatma (Samsung)")

if __name__ == "__main__":
    dummy_data_bas()