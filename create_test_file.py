import pandas as pd

# Örnek Ideasoft formatında test verisi oluştur (yeni format)
data = {
    'stockCode': ['TSHIRT-001', 'TSHIRT-001-S', 'TSHIRT-001-M', 'TSHIRT-001-L', 'PANT-001', 'PANT-001-32', 'PANT-001-34'],
    'Tip': ['Ana', 'Varyant', 'Varyant', 'Varyant', 'Ana', 'Varyant', 'Varyant'],
    'Label': ['Beyaz T-Shirt', 'Beyaz T-Shirt', 'Beyaz T-Shirt', 'Beyaz T-Shirt', 'Siyah Pantolon', 'Siyah Pantolon', 'Siyah Pantolon'],
    'variantname1': ['', 'Renk', 'Renk', 'Renk', '', 'Renk', 'Renk'],
    'variantvalue1': ['', 'Beyaz', 'Beyaz', 'Beyaz', '', 'Siyah', 'Siyah'],
    'variantname2': ['', 'Beden', 'Beden', 'Beden', '', 'Beden', 'Beden'],
    'variantvalue2': ['', 'S', 'M', 'L', '', '32', '34'],
    'Barkod': ['TSHIRT001', 'TSHIRT001-S', 'TSHIRT001-M', 'TSHIRT001-L', 'PANT001', 'PANT001-32', 'PANT001-34'],
    'Price': [0, 199.99, 199.99, 219.99, 0, 299.99, 319.99],
    'DiscountedPrice': [0, 149.99, 149.99, 169.99, 0, 249.99, 269.99],
    'Stock': [0, 50, 75, 30, 0, 40, 25],
    'Description': ['Kaliteli beyaz t-shirt', 'Kaliteli beyaz t-shirt', 'Kaliteli beyaz t-shirt', 'Kaliteli beyaz t-shirt', 'Rahat siyah pantolon', 'Rahat siyah pantolon', 'Rahat siyah pantolon'],
    'mainCategory': ['Giyim', 'Giyim', 'Giyim', 'Giyim', 'Giyim', 'Giyim', 'Giyim'],
    'category': ['T-Shirt', 'T-Shirt', 'T-Shirt', 'T-Shirt', 'Pantolon', 'Pantolon', 'Pantolon'],
    'Brand': ['Test Marka', 'Test Marka', 'Test Marka', 'Test Marka', 'Test Marka', 'Test Marka', 'Test Marka'],
    'picture': ['https://example.com/tshirt1.jpg', 'https://example.com/tshirt1.jpg', 'https://example.com/tshirt2.jpg', 'https://example.com/tshirt3.jpg', 'https://example.com/pant1.jpg', 'https://example.com/pant1.jpg', 'https://example.com/pant2.jpg'],
    'picture2': ['https://example.com/tshirt2.jpg', '', '', '', 'https://example.com/pant2.jpg', '', ''],
    'Status': ['Aktif', 'Aktif', 'Aktif', 'Aktif', 'Aktif', 'Aktif', 'Aktif']
}

df = pd.DataFrame(data)
df.to_excel('test_ideasoft.xlsx', index=False, engine='openpyxl')
print("✅ Test dosyası oluşturuldu: test_ideasoft.xlsx")
print(f"📊 Toplam {len(df)} satır, {len(df.columns)} sütun")
