import json
import os

# --- TÜRKİYE PAZARI İÇİN EKSİK OLAN KRİTİK MODELLER ---
# Amerika API'sinde olmayan araçları elle ekliyoruz.
TR_YAMASI = {
    "Togg": ["T10X V1", "T10X V2"],
    "Dacia": ["Duster", "Sandero", "Sandero Stepway", "Jogger", "Lodgy", "Logan"],
    "Skoda": ["Octavia", "Superb", "Kodiaq", "Kamiq", "Scala", "Karoq", "Fabia"],
    "Renault": ["Clio", "Megane", "Megane E-Tech", "Austral", "Captur", "Taliant", "Symbol", "Kadjar", "Zoe"],
    "Fiat": ["Egea Sedan", "Egea Cross", "Egea Hatchback", "Doblo", "Fiorino", "Linea", "Panda", "500", "500X", "Freemont"],
    "Peugeot": ["208", "2008", "308", "3008", "408", "5008", "508", "Rifter", "Partner"],
    "Citroen": ["C3", "C3 Aircross", "C4", "C4 X", "C5 Aircross", "C-Elysee", "Ami", "Berlingo"],
    "Opel": ["Corsa", "Astra", "Mokka", "Crossland", "Grandland", "Insignia", "Combo"],
    "Seat": ["Leon", "Ibiza", "Ateca", "Arona", "Tarraco"],
    "Volkswagen": ["Passat", "Golf", "Polo", "Tiguan", "T-Roc", "Taigo", "Touareg", "Caddy", "Transporter", "Amarok"],
    "Ford": ["Focus", "Fiesta", "Puma", "Kuga", "Ranger", "Tourneo Courier", "Transit Courier"],
    "Honda": ["Civic", "City", "Jazz", "HR-V", "CR-V", "ZR-V"],
    "Toyota": ["Corolla", "Corolla Cross", "C-HR", "Yaris", "Yaris Cross", "RAV4", "Hilux", "Proace City"],
    "Hyundai": ["i10", "i20", "i20 N", "Bayon", "Tucson", "Elantra", "Kona", "Staria", "H-100"]
}

def yama_yap():
    dosya_adi = "tik_takas_verileri.json"
    yeni_dosya_adi = "tik_takas_verileri_SON_HALI.json"
    
    # 1. Mevcut dosyayı oku
    if not os.path.exists(dosya_adi):
        print(f"HATA: '{dosya_adi}' bulunamadı! Önce diğer kodu çalıştırıp veriyi indirmelisin.")
        return

    print("📂 Mevcut veri dosyası okunuyor...")
    with open(dosya_adi, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 2. Arabalar kısmını güncelle
    print("🛠️  Türkiye araçları ekleniyor...")
    mevcut_arabalar = data.get("Araba", {})

    for marka, modeller in TR_YAMASI.items():
        # Eğer marka listede varsa, üzerine eksikleri ekle (Merge)
        if marka in mevcut_arabalar:
            mevcut_liste = set(mevcut_arabalar[marka]) # Tekrarı önlemek için küme yap
            yeni_liste = set(modeller)
            birlesmis_liste = list(mevcut_liste.union(yeni_liste)) # Birleştir
            birlesmis_liste.sort() # Alfabetik sırala
            mevcut_arabalar[marka] = birlesmis_liste
            print(f"-> {marka}: Listesi güncellendi (Toplam {len(birlesmis_liste)} model)")
        else:
            # Marka hiç yoksa (Örn: Togg, Dacia), direkt ekle
            mevcut_arabalar[marka] = sorted(modeller)
            print(f"-> {marka}: Listeye SIFIRDAN eklendi.")

    # Güncellenmiş veriyi ana yapıya koy
    data["Araba"] = mevcut_arabalar

    # 3. Yeni dosyayı kaydet
    print(f"\n💾 Yeni dosya kaydediliyor: {yeni_dosya_adi}")
    with open(yeni_dosya_adi, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

    print("\n✅ HARİKA! İşlem tamamlandı.")
    print(f"Mühendislere vermen gereken dosya: '{yeni_dosya_adi}'")

if __name__ == "__main__":
    yama_yap()