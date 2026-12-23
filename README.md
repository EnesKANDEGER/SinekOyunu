# Sinek Avlama Oyunu (Fly Swatter)

Pygame ile geliştirilmiş, akıcı 60 FPS animasyonlara, dinamik zorluk sistemine, kombo mekaniğine, parçacık efektlerine ve harici ses dosyası gerektirmeyen programatik ses sentezine sahip arcade sinek avlama oyunu.

## Özellikler

- **3 Farklı Hedef Türü:**
  - **Normal Sinek (`+10` puan):** Klasik hız ve boyut.
  - **Altın Sinek (`+30` puan):** Hızlı, parıltılı ve kısa ömürlü bonus hedef.
  - **Yaban Arısı (`-15` puan):** Vurulmaması gereken tehlikeli hedef; komboyu sıfırlar.
- **Kombo & İsabet Sistemi:** Ardışık isabetlerde puan çarpanı (`x1` – `x5`) ve oyun sonu isabet yüzdesi istatistiği.
- **Görsel Efektler:** Özel sineklik imleci, vuruş şok dalgası, parçacık patlaması, yüzen puan yazıları, kanat çırpma animasyonu ve ekran sarsıntısı.
- **Programatik Ses Efektleri:** Çalışma zamanında üretilen vuruş, bonus, ıska, arı uyarısı ve bitiş sesleri (`M` ile sessize alınabilir).
- **Yerel Rekor Kaydı:** En yüksek skor yerel `high_score.json` dosyasında saklanır.

## Kurulum ve Çalıştırma

### `uv` ile (Önerilen)

```powershell
uv venv
uv pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### Standart `pip` ile

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Kontroller

| Giriş | İşlev |
| :--- | :--- |
| **Sol Tık** | Sineklik ile vur / Buton seç |
| **SPACE / ENTER** | Oyunu başlat veya tekrar oyna |
| **P** | Duraklat / Devam et |
| **M** | Sesi aç / kapat |
| **ESC** | Duraklat veya çıkış |
