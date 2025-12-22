from flask import Flask, render_template, g, jsonify, request, session, redirect, url_for, flash
import os
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import re

app = Flask(__name__)
app.secret_key = "cok_gizli_ve_guvenli_bir_anahtar_kelime" 

# --- AYARLAR ---
DATABASE = 'database.db'
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# --- VERİTABANI BAĞLANTISI ---
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

# --- YARDIMCI FONKSİYONLAR ---
def parse_price(price_str):
    if not price_str: return 0
    clean_str = re.sub(r'[^\d]', '', str(price_str)) 
    return int(clean_str) if clean_str else 0

def get_current_user():
    return session.get('user_name')

def get_user_favorites(user_name):
    if not user_name: return []
    db = get_db()
    rows = db.execute('SELECT product_id FROM favorites WHERE user_name = ?', (user_name,)).fetchall()
    return [row['product_id'] for row in rows]

# --- AUTH (GİRİŞ/KAYIT) ---

@app.route('/giris', methods=['GET'])
def login_page():
    if 'user_name' in session:
        return redirect(url_for('profile'))
    return render_template('login.html')

@app.route('/api/login', methods=['POST'])
def login_api():
    email = request.form.get('email')
    password = request.form.get('password')
    
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
    
    if user and check_password_hash(user['password'], password):
        session['user_id'] = user['id']
        session['user_name'] = user['name']
        session['user_img'] = user['img']
        return redirect(url_for('profile'))
    else:
        flash("Hatalı email veya şifre!")
        return redirect(url_for('login_page'))

@app.route('/api/register', methods=['POST'])
def register_api():
    name = request.form.get('name')
    email = request.form.get('email')
    password = request.form.get('password')
    city = request.form.get('city')
    
    db = get_db()
    existing = db.execute('SELECT 1 FROM users WHERE email = ?', (email,)).fetchone()
    if existing:
        flash("Bu email adresi zaten kayıtlı.")
        return redirect(url_for('login_page'))
    
    hashed_pw = generate_password_hash(password)
    default_img = "https://lh3.googleusercontent.com/aida-public/AB6AXuBvReYWT8WnULmAHch4NIVESEQUbUk42PJ6Qg-9V1YMMC760I-3mOZJdJlFzP2GoTlMDLYmQ4V_gfh6JhS2v0XjEhKnrokoKJnTlHGpUG2q2n3xURlfH253O-gWPeR9MgffD7RobZ4jrGqt88S0t8iCOpy_B1iIs3IoXjUVi7vphgljok0NsREzsot-riL_MPd1aFuMc_ZshCfSCPQRQTE_TdXkehWACP-LtsQi4UvQGDoB9MYtbVDtVAO7c_Wz9Pdm-L8zXfiq8rs2"
    
    db.execute('''
        INSERT INTO users (name, email, password, city, bio, img, rating, swap_count)
        VALUES (?, ?, ?, ?, ?, ?, 0, 0)
    ''', (name, email, hashed_pw, city, "Merhaba, ben Tiktakas'a yeni katıldım!", default_img))
    
    db.commit()
    session['user_name'] = name
    return redirect(url_for('profile'))

@app.route('/cikis')
def logout():
    session.clear()
    return redirect(url_for('index'))

# --- SAYFALAR ---

# --- app.py içine eklenecek yeni route'lar ---

@app.route('/mesajlar')
def messages_page():
    if 'user_name' not in session:
        return redirect(url_for('login_page'))
    
    current_user = session['user_name']
    db = get_db()
    
    # 1. Konuştuğum Kişileri Bul (Hem gönderen hem alıcı olduğum mesajlar)
    # Bu sorgu biraz karmaşık çünkü her kişiyle olan SON mesajı bulmamız lazım.
    conversations = db.execute('''
        SELECT 
            CASE WHEN sender_name = ? THEN receiver_name ELSE sender_name END as other_user,
            MAX(timestamp) as last_msg_time,
            (SELECT message FROM messages m2 WHERE (m2.sender_name = sender_name AND m2.receiver_name = receiver_name) OR (m2.sender_name = receiver_name AND m2.receiver_name = sender_name) ORDER BY timestamp DESC LIMIT 1) as last_message,
            (SELECT img FROM users WHERE name = (CASE WHEN sender_name = ? THEN receiver_name ELSE sender_name END)) as user_img
        FROM messages 
        WHERE sender_name = ? OR receiver_name = ?
        GROUP BY other_user
        ORDER BY last_msg_time DESC
    ''', (current_user, current_user, current_user, current_user)).fetchall()
    
    return render_template('messages.html', conversations=conversations, active_chat=None)

@app.route('/mesajlar/<other_user>')
def chat_detail(other_user):
    if 'user_name' not in session:
        return redirect(url_for('login_page'))
        
    current_user = session['user_name']
    db = get_db()
    
    # 1. Sol Menü İçin Kişi Listesi (Yine lazım)
    conversations = db.execute('''
        SELECT 
            CASE WHEN sender_name = ? THEN receiver_name ELSE sender_name END as other_user,
            MAX(timestamp) as last_msg_time,
            (SELECT message FROM messages m2 WHERE (m2.sender_name = sender_name AND m2.receiver_name = receiver_name) OR (m2.sender_name = receiver_name AND m2.receiver_name = sender_name) ORDER BY timestamp DESC LIMIT 1) as last_message,
            (SELECT img FROM users WHERE name = (CASE WHEN sender_name = ? THEN receiver_name ELSE sender_name END)) as user_img
        FROM messages 
        WHERE sender_name = ? OR receiver_name = ?
        GROUP BY other_user
        ORDER BY last_msg_time DESC
    ''', (current_user, current_user, current_user, current_user)).fetchall()
    
    # 2. Seçilen Kişiyle Olan Mesajları Çek
    messages = db.execute('''
        SELECT * FROM messages 
        WHERE (sender_name = ? AND receiver_name = ?) 
           OR (sender_name = ? AND receiver_name = ?)
        ORDER BY timestamp ASC
    ''', (current_user, other_user, other_user, current_user)).fetchall()
    
    # 3. Seçilen Kişiyle Olan TEKLİFLERİ Çek
    offers = db.execute('''
        SELECT * FROM offers
        WHERE (sender_name = ? AND receiver_name = ?) 
           OR (sender_name = ? AND receiver_name = ?)
        ORDER BY timestamp ASC
    ''', (current_user, other_user, other_user, current_user)).fetchall()
    
    # Mesajlar ve Teklifleri tek bir listede birleştirip zamana göre sıralayalım
    chat_history = []
    for m in messages:
        chat_history.append({'type': 'msg', 'data': m, 'time': m['timestamp']})
    for o in offers:
        chat_history.append({'type': 'offer', 'data': o, 'time': o['timestamp']})
        
    # Tarihe göre sırala
    chat_history.sort(key=lambda x: x['time'])
    
    return render_template('messages.html', conversations=conversations, active_chat=other_user, chat_history=chat_history)

@app.route('/')
def index():
    db = get_db()
    
    # DÜZELTME 1: JOIN İŞLEMİ
    # Ürünleri çekerken satıcının GÜNCEL Şehrini (u.city) ve Resmini (u.img) alıyoruz.
    # products tablosundaki eski veriyi eziyoruz.
    products = db.execute('''
        SELECT p.*, u.city as location, u.img as seller_img 
        FROM products p
        LEFT JOIN users u ON p.seller_name = u.name
        ORDER BY p.id DESC LIMIT 8
    ''').fetchall()
    
    current_user = get_current_user()
    fav_ids = get_user_favorites(current_user)
    return render_template('index.html', products=products, fav_ids=fav_ids, current_user=current_user)

@app.route('/kesfet')
def catalog():
    db = get_db()
    # DÜZELTME 2: Katalogda da aynı JOIN işlemi
    products = db.execute('''
        SELECT p.*, u.city as location, u.img as seller_img 
        FROM products p
        LEFT JOIN users u ON p.seller_name = u.name
        ORDER BY p.id DESC
    ''').fetchall()
    
    current_user = get_current_user()
    fav_ids = get_user_favorites(current_user)
    return render_template('catalog_page.html', products=products, fav_ids=fav_ids, current_user=current_user)

@app.route('/urun-detay/<int:product_id>')
def product_detail(product_id):
    db = get_db()
    # DÜZELTME 3: Detay sayfasında da güncel bilgi
    product = db.execute('''
        SELECT p.*, u.city as location, u.img as seller_img, u.rating as seller_rating, u.swap_count as seller_swaps
        FROM products p
        LEFT JOIN users u ON p.seller_name = u.name
        WHERE p.id = ?
    ''', (product_id,)).fetchone()
    
    if not product: return "Ürün bulunamadı", 404
    current_user = get_current_user()
    fav_ids = get_user_favorites(current_user)
    return render_template('product_detail.html', product=product, fav_ids=fav_ids, current_user=current_user)

@app.route('/profil')
def profile():
    if 'user_name' not in session:
        return redirect(url_for('login_page'))
        
    current_user_name = session['user_name']
    db = get_db()
    
    user_row = db.execute('SELECT * FROM users WHERE name = ?', (current_user_name,)).fetchone()
    if not user_row: return redirect(url_for('logout'))
    
    user_info = dict(user_row)
    
    # Benim ilanlarımda da JOIN yapabiliriz ama gerek yok, zaten benim profilim.
    # Yine de tutarlılık için yapalım:
    my_products = db.execute('SELECT * FROM products WHERE seller_name = ?', (current_user_name,)).fetchall()
    
    # Favorilerde JOIN
    fav_products = db.execute('''
        SELECT p.*, u.city as location, u.img as seller_img
        FROM products p
        JOIN favorites f ON p.id = f.product_id
        LEFT JOIN users u ON p.seller_name = u.name
        WHERE f.user_name = ?
    ''', (current_user_name,)).fetchall()
    
    return render_template('user_profile.html', user=user_info, products=my_products, favorites=fav_products, current_user=current_user_name)

@app.route('/ilan-ver')
def ilan_ver_sayfasi():
    if 'user_name' not in session:
        return redirect(url_for('login_page'))
    return render_template('ilan_ver.html', current_user=session['user_name'])

@app.route('/hizli-takas')
def quick_swap():
    if 'user_name' not in session:
        return redirect(url_for('login_page'))
    return render_template('quick_swap.html', current_user=session['user_name'])

# --- API İŞLEMLERİ ---

@app.route('/api/ilan-olustur', methods=['POST'])
def ilan_olustur_api():
    if 'user_name' not in session:
        return jsonify({"success": False, "message": "Giriş yapmalısınız"})
        
    try:
        db = get_db()
        current_user_name = session['user_name']
        
        # Güncel şehir bilgisini users tablosundan al
        user_row = db.execute('SELECT city, img FROM users WHERE name = ?', (current_user_name,)).fetchone()
        user_city = user_row['city'] if user_row else "İstanbul"
        user_img = user_row['img'] if user_row else "https://lh3.googleusercontent.com/aida-public/AB6AXuBvReYWT8WnULmAHch4NIVESEQUbUk42PJ6Qg-9V1YMMC760I-3mOZJdJlFzP2GoTlMDLYmQ4V_gfh6JhS2v0XjEhKnrokoKJnTlHGpUG2q2n3xURlfH253O-gWPeR9MgffD7RobZ4jrGqt88S0t8iCOpy_B1iIs3IoXjUVi7vphgljok0NsREzsot-riL_MPd1aFuMc_ZshCfSCPQRQTE_TdXkehWACP-LtsQi4UvQGDoB9MYtbVDtVAO7c_Wz9Pdm-L8zXfiq8rs2"

        title = request.form.get('title')
        description = request.form.get('description')
        price_val = request.form.get('price')
        category = request.form.get('category')
        brand = request.form.get('brand')
        condition = request.form.get('condition')
        swap_prefs_list = request.form.getlist('swap_prefs')
        wanted_brand = request.form.get('wanted_brand')
        wanted_year = request.form.get('wanted_year')
        
        if wanted_brand: swap_prefs_list.append(f"Marka: {wanted_brand}")
        if wanted_year: swap_prefs_list.append(f"Model: {wanted_year}")
        swap_prefs_str = ", ".join(swap_prefs_list)

        image_path = "https://lh3.googleusercontent.com/aida-public/AB6AXuBvReYWT8WnULmAHch4NIVESEQUbUk42PJ6Qg-9V1YMMC760I-3mOZJdJlFzP2GoTlMDLYmQ4V_gfh6JhS2v0XjEhKnrokoKJnTlHGpUG2q2n3xURlfH253O-gWPeR9MgffD7RobZ4jrGqt88S0t8iCOpy_B1iIs3IoXjUVi7vphgljok0NsREzsot-riL_MPd1aFuMc_ZshCfSCPQRQTE_TdXkehWACP-LtsQi4UvQGDoB9MYtbVDtVAO7c_Wz9Pdm-L8zXfiq8rs2"
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_path = f"/static/uploads/{filename}"

        try:
            formatted_value = f"{int(price_val):,}".replace(",", ".") + " ₺"
        except:
            formatted_value = "Belirtilmedi"

        db.execute('''
            INSERT INTO products (
                title, description, value, image_path, location, 
                condition, brand, date, seller_name, seller_img, 
                seller_rating, seller_swaps, swap_prefs
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            title, description, formatted_value, image_path, user_city,
            condition, brand, "Bugün", current_user_name, 
            user_img,
            0.0, "0 Takas", swap_prefs_str
        ))
        db.commit()
        return jsonify({"success": True, "message": "İlan oluşturuldu"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/profil-guncelle', methods=['POST'])
def update_profile():
    if 'user_name' not in session:
        return jsonify({"success": False, "message": "Yetkisiz işlem"})
        
    db = get_db()
    old_name = session['user_name']
    
    new_name = request.form.get('name')
    phone = request.form.get('phone')
    email = request.form.get('email')
    city = request.form.get('city')
    bio = request.form.get('bio')
    
    try:
        # 1. Kullanıcıyı güncelle
        db.execute('''
            UPDATE users SET name = ?, phone = ?, email = ?, city = ?, bio = ?
            WHERE name = ?
        ''', (new_name, phone, email, city, bio, old_name))
        
        # 2. Ürünlerdeki isimi güncelle (Şehir zaten artık JOIN ile çekiliyor, buradaki location güncellemese de olur ama tutarlı olsun)
        db.execute('UPDATE products SET seller_name = ? WHERE seller_name = ?', (new_name, old_name))
        
        # 3. Favorileri güncelle
        db.execute('UPDATE favorites SET user_name = ? WHERE user_name = ?', (new_name, old_name))
        
        db.commit()
        session['user_name'] = new_name
        
        return jsonify({"success": True, "message": "Profil güncellendi"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/toggle-favorite', methods=['POST'])
def toggle_favorite():
    if 'user_name' not in session:
        return jsonify({"success": False, "message": "Giriş yapmalısınız"})
        
    data = request.json
    product_id = data.get('product_id')
    user_name = session['user_name']
    
    db = get_db()
    exists = db.execute('SELECT 1 FROM favorites WHERE user_name = ? AND product_id = ?', (user_name, product_id)).fetchone()
    
    if exists:
        db.execute('DELETE FROM favorites WHERE user_name = ? AND product_id = ?', (user_name, product_id))
        action = "removed"
    else:
        db.execute('INSERT INTO favorites (user_name, product_id) VALUES (?, ?)', (user_name, product_id))
        action = "added"
        
    db.commit()
    return jsonify({"success": True, "action": action})

@app.route('/api/eslesmeler')
def get_matches_api():
    if 'user_name' not in session:
        return jsonify({"total_matches": 0, "data": []})

    current_user_name = session['user_name']
    db = get_db()
    # Eşleşmeler için de kullanıcıların GÜNCEL resimlerini çekmemiz lazım
    # O yüzden basit bir SELECT * yerine JOIN kullanıyoruz.
    products = db.execute('''
        SELECT p.*, u.img as seller_img_live 
        FROM products p
        LEFT JOIN users u ON p.seller_name = u.name
    ''').fetchall()
    
    matches = []
    
    for i in range(len(products)):
        for j in range(i + 1, len(products)):
            p1 = products[i]
            p2 = products[j]
            
            # DÜZELTME 4: SADECE BENİM DAHİL OLDUĞUM EŞLEŞMELER
            # Eğer p1 benim değilse VE p2 benim değilse, bu eşleşme beni ilgilendirmez.
            if p1['seller_name'] != current_user_name and p2['seller_name'] != current_user_name:
                continue

            # Kendi kendime takas yok
            if p1['seller_name'] == p2['seller_name']:
                continue

            # Algoritma
            p1_prefs = p1['swap_prefs'].split(',') if p1['swap_prefs'] else []
            p1_wants_p2 = any(pref.strip().lower() in p2['title'].lower() or pref.strip().lower() in p2['description'].lower() for pref in p1_prefs)
            
            p2_prefs = p2['swap_prefs'].split(',') if p2['swap_prefs'] else []
            p2_wants_p1 = any(pref.strip().lower() in p1['title'].lower() or pref.strip().lower() in p1['description'].lower() for pref in p2_prefs)
            
            match_score = 65 
            if p1_wants_p2: match_score += 15
            if p2_wants_p1: match_score += 15
            
            if match_score >= 65:
                price1 = parse_price(p1['value'])
                price2 = parse_price(p2['value'])
                diff = abs(price1 - price2)
                payer = p1['seller_name'] if price1 < price2 else p2['seller_name']
                
                # Resimlerde güncel profil resmini kullanalım
                img1 = p1['seller_img_live'] if p1['seller_img_live'] else p1['image_path'] # Ürün resmi değil, kullanıcı resmi sorulmuştu sanırım ama ürün resmi kalsın
                
                matches.append({
                    "kisi_1": p1['seller_name'], "urun_1": p1['title'], "resim_1": p1['image_path'], "deger_1": p1['value'],
                    "kisi_2": p2['seller_name'], "urun_2": p2['title'], "resim_2": p2['image_path'], "deger_2": p2['value'],
                    "match_score": match_score, "fiyat_farki": diff, "odeyecek_kisi": payer
                })
    
    return jsonify({"total_matches": len(matches), "data": matches})
# --- app.py dosyanın en altına, mevcut kodların devamına ekle ---

@app.route('/api/ilan-guncelle', methods=['POST'])
def update_listing():
    if 'user_name' not in session:
        return jsonify({"success": False, "message": "Yetkisiz işlem"})
    
    db = get_db()
    product_id = request.form.get('product_id')
    
    # Güvenlik Kontrolü: Bu ürün gerçekten bu kullanıcının mı?
    product = db.execute('SELECT seller_name FROM products WHERE id = ?', (product_id,)).fetchone()
    if not product or product['seller_name'] != session['user_name']:
        return jsonify({"success": False, "message": "Bu ilanı düzenleme yetkiniz yok."})
    
    # Yeni Verileri Al
    title = request.form.get('title')
    description = request.form.get('description')
    price_val = request.form.get('price')
    condition = request.form.get('condition')
    
    # Fiyatı formatla (Örn: 1500 -> 1.500 ₺)
    try:
        formatted_value = f"{int(price_val):,}".replace(",", ".") + " ₺"
    except:
        formatted_value = request.form.get('original_price') # Değişmediyse eskisini kullan

    try:
        db.execute('''
            UPDATE products 
            SET title = ?, description = ?, value = ?, condition = ?
            WHERE id = ?
        ''', (title, description, formatted_value, condition, product_id))
        
        db.commit()
        return jsonify({"success": True, "message": "İlan güncellendi"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})
# --- app.py En Altına Eklenecek Kodlar ---

@app.route('/api/mesaj-gonder', methods=['POST'])
def send_message_api():
    if 'user_name' not in session:
        return jsonify({"success": False, "message": "Giriş yapmalısınız"})
    
    sender = session['user_name']
    receiver = request.form.get('receiver_name')
    product_id = request.form.get('product_id')
    message = request.form.get('message')
    
    if not message:
        return jsonify({"success": False, "message": "Mesaj boş olamaz"})
        
    db = get_db()
    try:
        db.execute('INSERT INTO messages (sender_name, receiver_name, product_id, message) VALUES (?, ?, ?, ?)',
                   (sender, receiver, product_id, message))
        db.commit()
        return jsonify({"success": True, "message": "Mesaj gönderildi!"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/teklif-yap', methods=['POST'])
def make_offer_api():
    if 'user_name' not in session:
        return jsonify({"success": False, "message": "Giriş yapmalısınız"})
    
    sender = session['user_name']
    receiver = request.form.get('receiver_name')
    product_id = request.form.get('product_id')
    amount = request.form.get('amount')
    
    if not amount:
        return jsonify({"success": False, "message": "Tutar girmelisiniz"})
        
    db = get_db()
    try:
        db.execute('INSERT INTO offers (sender_name, receiver_name, product_id, offer_amount) VALUES (?, ?, ?, ?)',
                   (sender, receiver, product_id, amount))
        db.commit()
        return jsonify({"success": True, "message": "Teklif iletildi!"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

if __name__ == '__main__':
    app.run(debug=True)