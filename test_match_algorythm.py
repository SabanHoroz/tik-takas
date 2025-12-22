import psycopg2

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
        print(f"❌ Veritabanı Hatası: {e}")
        return None

def eslesmeleri_bul():
    conn = baglan()
    if not conn: return
    cur = conn.cursor()

    print("\n🔍 EŞLEŞME MOTORU ÇALIŞTIRILIYOR...\n")

    # --- THE ALGORITHM (SQL QUERY) ---
    # Bu sorgu: "Benim istediğim onda var mı?" VE "Onun istediği bende var mı?"
    # sorusunu aynı anda sorar (Çift Taraflı Eşleşme)
    sql_query = """
    SELECT 
        u1.full_name AS kisi_1,
        i1.title AS urun_1,
        i1.estimated_value AS deger_1,
        
        u2.full_name AS kisi_2,
        i2.title AS urun_2,
        i2.estimated_value AS deger_2,
        
        ABS(i1.estimated_value - i2.estimated_value) AS fiyat_farki
        
    FROM items i1
    JOIN swap_preferences sp1 ON i1.id = sp1.item_id
    
    -- Karşı tarafın ürünlerini bulalım
    JOIN items i2 ON i2.id != i1.id
    JOIN swap_preferences sp2 ON i2.id = sp2.item_id
    
    -- Kullanıcı bilgilerini çekelim
    JOIN users u1 ON i1.owner_id = u1.id
    JOIN users u2 ON i2.owner_id = u2.id
    
    WHERE 
        -- 1. KURAL: Kişi 1'in istediği kelimeler, Kişi 2'nin ürün başlığında geçiyor mu?
        -- (Basitlik için ilk kelimeyi alıp aratıyoruz. Gerçekte daha detaylı olacak)
        i2.title ILIKE '%' || split_part(sp1.keywords, ',', 1) || '%'
        
        AND
        
        -- 2. KURAL: Kişi 2'nin istediği kelimeler, Kişi 1'in ürün başlığında geçiyor mu?
        i1.title ILIKE '%' || split_part(sp2.keywords, ',', 1) || '%'
        
        AND
        
        -- Aynı eşleşmeyi ters çevirip iki kere gösterme (A-B varsa B-A'yı gösterme)
        i1.id < i2.id;
    """
    
    cur.execute(sql_query)
    matches = cur.fetchall()

    if not matches:
        print("😔 Hiç eşleşme bulunamadı. Kriterler çok sıkı olabilir.")
    else:
        print(f"🔥 TOPLAM {len(matches)} ADET 'PERFECT MATCH' BULUNDU! 🔥\n")
        
        for m in matches:
            kisi1, urun1, deger1, kisi2, urun2, deger2, fark = m
            
            print("-" * 50)
            print(f"MATCH: {kisi1} ⚡️ {kisi2}")
            print("-" * 50)
            print(f"👤 {kisi1} Veriyor:  🚗 {urun1} ({deger1:,.0f} TL)")
            print(f"👤 {kisi2} Veriyor:  🚙 {urun2} ({deger2:,.0f} TL)")
            print(f"💰 Aradaki Fark:   {fark:,.0f} TL")
            
            if fark > 0:
                kim_oder = kisi2 if deger1 > deger2 else kisi1
                print(f"💡 Öneri: {kim_oder}, üste {fark:,.0f} TL ödemeli.")
            else:
                print("✨ Kafa kafaya takas!")
            print("\n")

    cur.close()
    conn.close()

if __name__ == "__main__":
    eslesmeleri_bul()