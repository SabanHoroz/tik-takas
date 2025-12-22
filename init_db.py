import sqlite3
from werkzeug.security import generate_password_hash

def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # Eski tabloları temizle (Sıfırdan temiz kurulum için)
    cursor.execute('DROP TABLE IF EXISTS products')
    cursor.execute('DROP TABLE IF EXISTS favorites')
    cursor.execute('DROP TABLE IF EXISTS users')
    cursor.execute('DROP TABLE IF EXISTS messages') # YENİ
    cursor.execute('DROP TABLE IF EXISTS offers')   # YENİ
    
    # 1. KULLANICILAR
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE, 
            email TEXT, password TEXT, phone TEXT, city TEXT, bio TEXT, img TEXT, rating REAL, swap_count INTEGER
        )
    ''')

    # 2. ÜRÜNLER
    cursor.execute('''
        CREATE TABLE products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, description TEXT, value TEXT, image_path TEXT,
            location TEXT, condition TEXT, brand TEXT, date TEXT,
            seller_name TEXT, seller_img TEXT, seller_rating REAL,
            seller_swaps TEXT, swap_prefs TEXT
        )
    ''')

    # 3. FAVORİLER
    cursor.execute('''
        CREATE TABLE favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT, product_id INTEGER
        )
    ''')

    # 4. MESAJLAR (YENİ TABLO)
    cursor.execute('''
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_name TEXT,
            receiver_name TEXT,
            product_id INTEGER,
            message TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 5. TEKLİFLER (YENİ TABLO)
    cursor.execute('''
        CREATE TABLE offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_name TEXT,
            receiver_name TEXT,
            product_id INTEGER,
            offer_amount TEXT,
            status TEXT DEFAULT 'pending', -- pending, accepted, rejected
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # --- ÖRNEK VERİLERİ YÜKLE ---
    hashed_pw = generate_password_hash("123456")
    
    # Bizim Kullanıcı (Elif)
    cursor.execute('''INSERT INTO users (name, email, password, city, bio, img, rating, swap_count) VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', 
                   ("Elif Yılmaz", "elif@tiktakas.com", hashed_pw, "İstanbul", "Vintage sever.", "https://lh3.googleusercontent.com/aida-public/AB6AXuCJfuipZ4XulP4vwC7HJ0t6iCsW_e0QozmYcr96IEZwVOT1gP_7cpweRnUZtFgD7MIgojnXmcZGH9xZz70PUYl0ZaWeuAE6GiqJnj1ZA3nbJwgzOQt3qAYFtv1k8DHlGIjaD5ELjYe13ZhYo1DWp5-O1B9WU1yUnC4_g5RhBimZzb9FuAcpr3RtomknPOkJDYoH_k9J2Bg6WbHZ5OzGjy_-SzZWL2-Tqw5Sp6mc5UL5eAy8zZSLG-NHDlKY7BNs_4mfOM9B7mhCcVE", 4.8, 142))
    
    # Diğer Kullanıcı (Caner - Mesajlaşmak için)
    cursor.execute('''INSERT INTO users (name, email, password, city, bio, img, rating, swap_count) VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', 
                   ("Caner K.", "caner@tiktakas.com", hashed_pw, "Ankara", "Teknoloji tutkunu.", "https://lh3.googleusercontent.com/aida-public/AB6AXuAntlBsw2KCWa-X7OlFgA6i_oIXUmdLVURCsDXGlS1Fgo4DcaXgRRBKSoDjiqtUwMUFZDO4h1NNvB2pC5F_lKgAfpX-7YNfYBUEc2GyRbhB1vBlismHXSRlZR2JvKukTr6uRQthgIJ97s2loABo7_GguQll2Rh3xC1HoV5qoam7j9ilB-bTH62x-gwdQ32OEaPjliwoePSxiXuUyUwN6PXQgsj2qxZZCOKpVhXZaqDgQl-tugjyUfevzmJPxdkOBgWNEKgd0OG5ie4", 4.9, 42))

    # Ürünler
    products = [
        ('Vintage Polaroid Kamera', 'Analog makine.', '4.500 ₺', 'https://lh3.googleusercontent.com/aida-public/AB6AXuDvKDoB_1gV2AHweDQ5gD0FstOBo301hCyfzUZAmDbXbR-HBLwX-IFv3XJbdnmIKmMPoKUQ7r9utWm5Y_NUcYQtzra0g6Kspx6cbCH2YNIQRwE6Us9KxYNR3NlqEokltkh9qd7yg8T3rVknqHTGVPcGy0bbyKrZp9_6yTLwZOvZ9g4CP1QERFoCWqc7t263K1ezrZhfkbL9Fw9l-wFBkyloLtwR-b21SWmhwfFZkdiRMSB3bSu5OkaN_bxb46s7qKAkrHRBLCm2wt8', 'İstanbul', 'Yeni Gibi', 'Polaroid', 'Bugün', 'Elif Yılmaz', 'https://lh3.googleusercontent.com/aida-public/AB6AXuCJfuipZ4XulP4vwC7HJ0t6iCsW_e0QozmYcr96IEZwVOT1gP_7cpweRnUZtFgD7MIgojnXmcZGH9xZz70PUYl0ZaWeuAE6GiqJnj1ZA3nbJwgzOQt3qAYFtv1k8DHlGIjaD5ELjYe13ZhYo1DWp5-O1B9WU1yUnC4_g5RhBimZzb9FuAcpr3RtomknPOkJDYoH_k9J2Bg6WbHZ5OzGjy_-SzZWL2-Tqw5Sp6mc5UL5eAy8zZSLG-NHDlKY7BNs_4mfOM9B7mhCcVE', 4.8, '142 Takas', 'Gaming Monitor'),
        ('iPad Pro 11 Tablet', 'M1 işlemcili.', '18.000 ₺', 'https://lh3.googleusercontent.com/aida-public/AB6AXuCrVDX5bwj6wbTdGwGBQyXn3gdq_dGYJuIspY1z2hlC32Chq_ybTGib-K8mrxxC_3c-u6-_N773PhGb2zoGTmAWojWJZ6h1Ldq6QJCtwZOXvteccUvp9XLbiZhvqPTCTkxl0AFCYbfM80o0nL_QJZH-rsRRKrJCSO4mVWhJ3TGkO7WpGm_zxYARbrmlD1ImlbeoeFF-KJn_b9FApPqS4iqtVx0E5VWSON686MQXzR0rWwvcCgSqOXtr244Mjq-hSYgTQNVS7rICIUE', 'Ankara', 'Kusursuz', 'Apple', 'Dün', 'Caner K.', 'https://lh3.googleusercontent.com/aida-public/AB6AXuAntlBsw2KCWa-X7OlFgA6i_oIXUmdLVURCsDXGlS1Fgo4DcaXgRRBKSoDjiqtUwMUFZDO4h1NNvB2pC5F_lKgAfpX-7YNfYBUEc2GyRbhB1vBlismHXSRlZR2JvKukTr6uRQthgIJ97s2loABo7_GguQll2Rh3xC1HoV5qoam7j9ilB-bTH62x-gwdQ32OEaPjliwoePSxiXuUyUwN6PXQgsj2qxZZCOKpVhXZaqDgQl-tugjyUfevzmJPxdkOBgWNEKgd0OG5ie4', 4.9, '42 Takas', 'Macbook')
    ]
    cursor.executemany('''INSERT INTO products (title, description, value, image_path, location, condition, brand, date, seller_name, seller_img, seller_rating, seller_swaps, swap_prefs) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', products)

    conn.commit()
    conn.close()
    print("Veritabanı (Mesajlar ve Teklifler dahil) oluşturuldu.")

if __name__ == '__main__':
    init_db()