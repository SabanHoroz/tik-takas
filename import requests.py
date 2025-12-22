import requests
import json
import time

# --- AYARLAR ---
# NHTSA (ABD Ulaştırma Bakanlığı) Resmi API Adresi
CAR_API_URL = "https://vpic.nhtsa.dot.gov/api/vehicles/GetModelsForMake/{make}?format=json"

# Türkiye pazarında en çok giden markaları seçtim (Gereksiz 500 markayı çekmemek için)
TARGET_CAR_BRANDS = [
    "BMW", "Mercedes-Benz", "Audi", "Volkswagen", "Ford", "Toyota", 
    "Honda", "Hyundai", "Fiat", "Renault", "Peugeot", "Citroen", 
    "Opel", "Nissan", "Volvo", "Kia", "Skoda", "Seat", "Dacia"
]

# Telefon verisi için API'ler genelde ücretli veya kısıtlıdır. 
# MVP için en popüler modelleri manuel liste olarak buraya ekliyorum.
PHONE_DATA = {
    "Apple": ["iPhone 15 Pro Max", "iPhone 15 Pro", "iPhone 15", "iPhone 14 Pro Max", "iPhone 14", "iPhone 13", "iPhone 12", "iPhone 11"],
    "Samsung": ["Galaxy S24 Ultra", "Galaxy S24", "Galaxy S23", "Galaxy Z Fold 5", "Galaxy Z Flip 5", "Galaxy A54", "Galaxy A34"],
    "Xiaomi": ["13T Pro", "13T", "Redmi Note 12 Pro", "Redmi Note 12", "Redmi 12", "Poco F5"],
    "Huawei": ["P60 Pro", "Mate 50 Pro", "Nova 11", "Nova Y90"],
    "Oppo": ["Reno 10", "A78", "A55"]
}

def fetch_cars():
    """NHTSA API'sinden araç modellerini çeker"""
    car_database = {}
    print(f"--- Araç Verileri İndiriliyor ({len(TARGET_CAR_BRANDS)} Marka) ---")
    
    for brand in TARGET_CAR_BRANDS:
        try:
            print(f"-> {brand} indiriliyor...", end=" ")
            # API isteği atıyoruz
            response = requests.get(CAR_API_URL.format(make=brand), timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                models = []
                # Gelen veriyi temizle (Sadece Model Adını Al)
                for item in data['Results']:
                    model_name = item['Model_Name'].strip()
                    if model_name not in models: # Tekrar edenleri engelle
                        models.append(model_name)
                
                # Modelleri alfabetik sırala
                models.sort()
                car_database[brand] = models
                print(f"✅ Tamam ({len(models)} model)")
            else:
                print(f"❌ Hata (Kod: {response.status_code})")
                
        except Exception as e:
            print(f"❌ Bağlantı Hatası: {e}")
            
        # Sunucuyu yormamak için kısa bekleme
        time.sleep(0.5)
        
    return car_database

def main():
    final_data = {
        "Araba": {},
        "Telefon": PHONE_DATA
    }
    
    # 1. Arabaları Çek
    final_data["Araba"] = fetch_cars()
    
    # 2. Dosyaya Kaydet
    filename = "tik_takas_verileri.json"
    print(f"\n--- Veriler Kaydediliyor: {filename} ---")
    
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=4)
        
    print(f"🎉 İŞLEM BAŞARILI! Tüm veriler '{filename}' dosyasına indi.")
    print("Bu dosyayı mühendislerinize verip veritabanına yükletebilirsiniz.")

if __name__ == "__main__":
    main()