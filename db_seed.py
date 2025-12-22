import json
import psycopg2

# --- VERİTABANI AYARLARI (BURAYI KENDİNE GÖRE DÜZENLE) ---
DB_CONFIG = {
    "dbname": "tiktakas_db",  # Veritabanının adı
    "user": "postgres",       # Kullanıcı adı (Genelde postgres)
    "password": "1881",      # Şifren (Yoksa boş bırakma, postgres şifresi neyse o)
    "host": "localhost",
    "port": "5432"
}

JSON_DOSYASI = "tik_takas_verileri_SON_HALI.json"

def veritabani_baglan():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print("❌ Veritabanına bağlanılamadı!")
        print(f"Hata: {e}")
        return None

def verileri_yukle():
    conn = veritabani_baglan()
    if not conn:
        return

    cur = conn.cursor()
    
    print("🚀 Veritabanı doldurma işlemi başlıyor...")

    # 1. JSON Dosyasını Oku
    try:
        with open(JSON_DOSYASI, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"❌ {JSON_DOSYASI} bulunamadı! Lütfen dosya yolunu kontrol et.")
        return

    # 2. Kategorileri ve Attribute ID'lerini Bul (Sabitliyoruz)
    # Önceki SQL'i çalıştırdığını varsayıyoruz. Eğer yoksa script hata vermesin diye ID'leri çekiyoruz.
    
    # Kategori ID'lerini çek
    cur.execute("SELECT id, slug FROM categories WHERE slug IN ('vasita', 'elektronik')")
    kategoriler = {row[1]: row[0] for row in cur.fetchall()} # {'vasita': 1, 'elektronik': 2} gibi

    if not kategoriler:
        print("❌ Kategoriler bulunamadı! Önce temel SQL tablolarını oluşturmalısın.")
        return

    # 3. Döngüye Girip Verileri İşle
    for ana_kategori, markalar in data.items():
        
        # Hangi kategorideyiz? (JSON'daki isme göre eşleşme)
        cat_slug = 'vasita' if ana_kategori == 'Araba' else 'elektronik'
        cat_id = kategoriler.get(cat_slug)
        
        if not cat_id:
            continue

        print(f"\n📂 Kategori İşleniyor: {ana_kategori} (ID: {cat_id})")

        # Bu kategorinin "Marka" ve "Model" attribute ID'lerini bulalım
        cur.execute("""
            SELECT id, attribute_name FROM category_attributes 
            WHERE category_id = %s AND attribute_name IN ('Marka', 'Model')
        """, (cat_id,))
        attrs = {row[1]: row[0] for row in cur.fetchall()} # {'Marka': 5, 'Model': 6}
        
        attr_marka_id = attrs.get('Marka')
        attr_model_id = attrs.get('Model')

        if not attr_marka_id or not attr_model_id:
            print(f"⚠️  {ana_kategori} için 'Marka' veya 'Model' özellikleri tanımlanmamış. Atlanıyor.")
            continue

        # Markaları ve Modelleri Ekle
        for marka_adi, modeller in markalar.items():
            # A) Markayı Ekle (Parent)
            cur.execute("""
                INSERT INTO attribute_values (attribute_id, label, parent_id)
                VALUES (%s, %s, NULL)
                ON CONFLICT DO NOTHING 
                RETURNING id
            """, (attr_marka_id, marka_adi))
            
            # ID'yi al (Eğer zaten varsa veritabanından bul)
            marka_id = cur.fetchone()
            if marka_id:
                marka_id = marka_id[0]
            else:
                # Zaten ekliyse ID'sini select ile bul
                cur.execute("SELECT id FROM attribute_values WHERE attribute_id = %s AND label = %s", (attr_marka_id, marka_adi))
                marka_id = cur.fetchone()[0]

            print(f"   -> Marka Eklendi: {marka_adi} (ID: {marka_id}) - {len(modeller)} Model yükleniyor...")

            # B) Modelleri Ekle (Child) -> Parent ID olarak Marka ID'sini veriyoruz
            for model_adi in modeller:
                cur.execute("""
                    INSERT INTO attribute_values (attribute_id, label, parent_id)
                    VALUES (%s, %s, %s)
                    ON CONFLICT DO NOTHING
                """, (attr_model_id, model_adi, marka_id))

    # Değişiklikleri kaydet
    conn.commit()
    cur.close()
    conn.close()
    print("\n✅ TEBRİKLER! Tüm veritabanı ağacı başarıyla kuruldu.")

if __name__ == "__main__":
    verileri_yukle()