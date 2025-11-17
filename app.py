import streamlit as st
import pandas as pd
import re
from io import BytesIO
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

# Sayfa yapılandırması
st.set_page_config(
    page_title="Ideasoft → ikas Dönüştürücü",
    page_icon="🔄",
    layout="wide"
)

def generate_slug(text: str) -> str:
    """Türkçe karakterleri dönüştürerek slug oluşturur"""
    if pd.isna(text) or not text:
        return ""
    
    # Türkçe karakter dönüşümleri
    turkish_chars = {
        'ç': 'c', 'Ç': 'C',
        'ğ': 'g', 'Ğ': 'G',
        'ı': 'i', 'İ': 'I',
        'ö': 'o', 'Ö': 'O',
        'ş': 's', 'Ş': 'S',
        'ü': 'u', 'Ü': 'U'
    }
    
    text = str(text)
    for tr_char, en_char in turkish_chars.items():
        text = text.replace(tr_char, en_char)
    
    # Küçük harfe çevir
    text = text.lower()
    
    # Özel karakterleri kaldır ve boşlukları tire ile değiştir
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'\s+', '-', text.strip())
    text = re.sub(r'-+', '-', text)
    
    return text

def collect_images_for_group(df_group: pd.DataFrame) -> str:
    """Bir ürün grubuna ait tüm görselleri toplar ve noktalı virgülle birleştirir"""
    all_images = []
    
    # 'picture' ile başlayan tüm sütunları bul
    picture_columns = [col for col in df_group.columns if str(col).lower().startswith('picture')]
    
    for _, row in df_group.iterrows():
        for col in picture_columns:
            if col in row and pd.notna(row[col]) and str(row[col]).strip():
                images = str(row[col]).split(';')
                for img in images:
                    img = img.strip()
                    if img and img not in all_images:
                        all_images.append(img)
    
    limited_images = all_images[:10]
    return ';'.join(limited_images)

def get_variant_info(row: pd.Series) -> Dict[str, str]:
    """Ideasoft satırından varyant bilgilerini çıkarır"""
    variants = {}
    
    # Önce variantN ve variantV formatını kontrol et (Ideasoft standart formatı)
    variant_n_cols = []
    variant_v_cols = []
    
    for col in row.index:
        col_lower = str(col).lower()
        if col_lower == 'variantn' or col_lower.startswith('variantn'):
            variant_n_cols.append(col)
        if col_lower == 'variantv' or col_lower.startswith('variantv'):
            variant_v_cols.append(col)
    
    # variantN ve variantV sütunlarını eşleştir
    if variant_n_cols and variant_v_cols:
        # Sütunları sırala (variantN1, variantN2 gibi)
        variant_n_cols.sort()
        variant_v_cols.sort()
        
        for i, (n_col, v_col) in enumerate(zip(variant_n_cols, variant_v_cols)):
            if n_col in row and v_col in row:
                variant_name = str(row[n_col]).strip() if pd.notna(row[n_col]) else ""
                variant_value = str(row[v_col]).strip() if pd.notna(row[v_col]) else ""
                
                # "1 Renk" gibi formatlardan sadece "Renk" kısmını al
                if variant_name and ' ' in variant_name:
                    variant_name = variant_name.split(' ', 1)[-1]
                
                if variant_name and variant_value:
                    variants[f'Tip {len(variants) + 1}'] = {
                        'name': variant_name,
                        'value': variant_value
                    }
    
    # Eğer variantN/V bulunamazsa, variantname1/value1 formatını dene
    if not variants:
        for i in range(1, 5):  # En fazla 4 varyant tipi
            name_col = f'variantname{i}'
            value_col = f'variantvalue{i}'
            
            # Sütun isimlerini case-insensitive kontrol et
            name_col_found = None
            value_col_found = None
            
            for col in row.index:
                col_lower = str(col).lower()
                if col_lower == name_col.lower():
                    name_col_found = col
                if col_lower == value_col.lower():
                    value_col_found = col
            
            if name_col_found and value_col_found:
                variant_name = str(row[name_col_found]).strip() if pd.notna(row[name_col_found]) else ""
                variant_value = str(row[value_col_found]).strip() if pd.notna(row[value_col_found]) else ""
                
                if variant_name and variant_value:
                    variants[f'Tip {len(variants) + 1}'] = {
                        'name': variant_name,
                        'value': variant_value
                    }
    
    return variants

def identify_main_row_indicator(df: pd.DataFrame) -> str:
    """Ana satırı belirleyen sütunu tespit eder"""
    # Olası ana satır göstergeleri
    possible_indicators = [
        'tip', 'type', 'durum', 'status', 'vitrin', 'ana', 'main',
        'parent', 'üst', 'master'
    ]
    
    for col in df.columns:
        col_lower = str(col).lower()
        if any(indicator in col_lower for indicator in possible_indicators):
            return col
    
    return None

def is_main_row(row: pd.Series, stock_code_col: str) -> bool:
    """Bir satırın ana satır olup olmadığını tespit eder"""
    if stock_code_col not in row or pd.isna(row[stock_code_col]):
        return False
    
    stock_code = str(row[stock_code_col]).strip()
    
    # Ana satır tespiti:
    # 1. stockCode'da alt çizgi (_) veya tire (-) ile devam eden kodlar varyanttır
    # 2. Ana satır genellikle daha kısa ve temiz koddur
    # 3. Varyant satırları genellikle ana koddan sonra _ veya - ile devam eder
    
    # Eğer stockCode'da alt çizgi veya tire ile devam eden bir pattern varsa varyanttır
    # Örn: "TER0102" = ana, "0102_31820" = varyant, "tutku-0102-6" = varyant
    if '_' in stock_code or (stock_code.count('-') > 1):
        # Ama eğer sadece bir tire varsa ve kısa ise ana olabilir
        if stock_code.count('-') == 1 and len(stock_code.split('-')[0]) > 3:
            # "TER0102" gibi kısa kodlar ana olabilir
            return True
        return False
    
    # Status sütununu kontrol et (1 = ana olabilir)
    if 'status' in row and pd.notna(row['status']):
        status_val = str(row['status']).strip()
        if status_val == '1':
            return True
    
    # Tip sütununu kontrol et
    if 'tip' in row and pd.notna(row['tip']):
        tip_val = str(row['tip']).lower().strip()
        if tip_val in ['ana', 'main', 'parent', 'vitrin', 'master']:
            return True
    
    # Eğer hiçbir varyant pattern yoksa ve kısa bir kod ise ana olabilir
    return True

def extract_variant_root(stock: str) -> Tuple[str, Optional[str]]:
    if not stock or not isinstance(stock, str):
        return stock, None
    for idx in range(len(stock) - 1, -1, -1):
        if stock[idx].isalpha():
            root = stock[:idx]
            variant = stock[idx:]
            root = root.rstrip("-_")
            return (root if root else stock), variant
    return stock, None


def group_products(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """RootProductStockCode mantığıyla varyant gruplarını ayırır."""
    groups = {}
    stock_col = None
    root_col = None
    for col in df.columns:
        col_lower = str(col).lower()
        if col_lower == "stockcode":
            stock_col = col
        if col_lower == "rootproductstockcode":
            root_col = col
        if stock_col and root_col:
            break
    if not stock_col:
        for col in df.columns:
            col_lower = str(col).lower()
            if "stock" in col_lower and "code" in col_lower:
                stock_col = col
                break
    if not stock_col:
        for idx, row in df.iterrows():
            groups[f"product_{idx}"] = df.iloc[[idx]]
        return groups

    i = 0
    while i < len(df):
        row = df.iloc[i]
        stock_val = str(row[stock_col]).strip() if pd.notna(row[stock_col]) else ""
        root_val = ""
        if root_col and pd.notna(row[root_col]):
            root_val = str(row[root_col]).strip()
        if not root_val:
            root_val = stock_val
        group_rows = [row]
        i += 1

        while i < len(df):
            next_row = df.iloc[i]
            next_stock = str(next_row[stock_col]).strip() if pd.notna(next_row[stock_col]) else ""
            next_root = ""
            if root_col and pd.notna(next_row[root_col]):
                next_root = str(next_row[root_col]).strip()
            if next_root == root_val:
                group_rows.append(next_row)
                i += 1
                continue
            if not next_root:
                candidate_root, variant = extract_variant_root(next_stock)
                if candidate_root == root_val and variant:
                    group_rows.append(next_row)
                    i += 1
                    continue
            break

        groups[root_val] = pd.DataFrame(group_rows)
    return groups

def extract_root_metadata(row: pd.Series, df: pd.DataFrame) -> Dict[str, str]:
    """Bir kök satırdan ortak alanları çıkarır."""
    metadata = {
        'product_name': "",
        'barcode_list': "",
        'description': "",
        'categories': "",
        'brand': "",
        'tags': "",
        'slug': ""
    }

    product_name_cols = [
        'label', 'isim', 'ürün adı', 'product name', 'productname', 'name', 'başlık', 'title'
    ]
    for col in df.columns:
        col_lower = str(col).lower()
        if any(candidate == col_lower for candidate in product_name_cols) or any(candidate in col_lower for candidate in ['product', 'ürün', 'isim', 'label', 'name', 'başlık', 'title']):
            if pd.notna(row[col]):
                metadata['product_name'] = str(row[col]).strip()
                break

    barcode_cols = ['barkod', 'barcode']
    for col in df.columns:
        if any(bc_keyword in str(col).lower() for bc_keyword in barcode_cols):
            if pd.notna(row[col]):
                barcode_value = str(row[col]).strip()
                if barcode_value.endswith('-01'):
                    barcode_value = barcode_value[:-3]
                metadata['barcode_list'] = barcode_value
                break

    for col in df.columns:
        col_lower = str(col).lower()
        if col_lower == 'details':
            if pd.notna(row[col]):
                metadata['description'] = str(row[col]).strip()
                break
        elif 'description' in col_lower or 'açıklama' in col_lower:
            if pd.notna(row[col]):
                metadata['description'] = str(row[col]).strip()
                break

    main_category = ""
    category = ""
    for col in df.columns:
        col_lower = str(col).lower()
        if col_lower == 'maincategory':
            if pd.notna(row[col]):
                main_category = str(row[col]).strip()
        elif col_lower == 'category':
            if pd.notna(row[col]):
                category = str(row[col]).strip()

    if main_category and category:
        metadata['categories'] = f"{main_category} > {category}"
    elif main_category:
        metadata['categories'] = main_category
    elif category:
        metadata['categories'] = category

    brand_cols = ['marka', 'brand', 'manufacturer']
    for col in df.columns:
        if any(brand_keyword in str(col).lower() for brand_keyword in brand_cols):
            if pd.notna(row[col]):
                metadata['brand'] = str(row[col]).strip()
                break

    tag_cols = ['etiket', 'tag', 'etiketler', 'tags']
    for col in df.columns:
        if any(tag_keyword in str(col).lower() for tag_keyword in tag_cols):
            if pd.notna(row[col]):
                metadata['tags'] = str(row[col]).strip()
                break

    if metadata['description'] and len(metadata['description']) > 32000:
        metadata['description'] = metadata['description'][:32000]
    metadata['slug'] = generate_slug(metadata['product_name'])
    return metadata


def build_variant_row(
    variant_row: pd.Series,
    df: pd.DataFrame,
    root_info: Dict[str, str],
    product_group_id: str,
    store_name: str
) -> Dict[str, object]:
    """Varyant satırını ikas formatında sözlüğe çevirir."""
    # Varyant bilgisini al
    variants = get_variant_info(variant_row)

    # SKU
    sku = ""
    for col in df.columns:
        if str(col).lower() == 'stockcode':
            if pd.notna(variant_row[col]):
                sku = str(variant_row[col]).strip()
            break

    sale_price = None
    purchase_price = ""
    discount_price = None
    for col in df.columns:
        col_lower = str(col).lower()
        if col_lower in ['price1', 'price']:
            if pd.notna(variant_row[col]):
                try:
                    price_str = str(variant_row[col]).replace(',', '.')
                    sale_price = float(price_str)
                except:
                    pass
            break

    for col in df.columns:
        col_lower = str(col).lower()
        if col_lower in ['price2', 'discountedprice']:
            if pd.notna(variant_row[col]):
                try:
                    price_str = str(variant_row[col]).replace(',', '.')
                    discount_price = float(price_str)
                except:
                    pass
            break

    stock = ""
    stock_amount_col = None
    for col in df.columns:
        if str(col).lower() == 'stockamount':
            stock_amount_col = col
            break
    if stock_amount_col and pd.notna(variant_row[stock_amount_col]):
        try:
            stock = int(float(variant_row[stock_amount_col]))
        except:
            stock = ""

    sales_channel = "VISIBLE"

    variant_tip_1 = ""
    variant_deger_1 = ""
    variant_tip_2 = ""
    variant_deger_2 = ""
    def sanitize_prices(sale, discount):
        if discount is not None:
            if discount == 0:
                return sale, None
            if sale is not None:
                if discount >= sale:
                    if sale == 0 and discount == 0:
                        return sale, None
                    return sale, None
        return sale, discount

    sale_price, discount_price = sanitize_prices(sale_price, discount_price)

    variant_list = list(variants.values())
    if variant_list:
        variant_tip_1 = variant_list[0]['name']
        variant_deger_1 = variant_list[0]['value']
        if len(variant_list) > 1:
            variant_tip_2 = variant_list[1]['name']
            variant_deger_2 = variant_list[1]['value']

    row_data = {
        'Ürün Grup ID': product_group_id,
        'Varyant ID': "",
        'İsim': root_info.get('product_name', ""),
        'Açıklama': root_info.get('description', ""),
        'Satış Fiyatı': sale_price if sale_price is not None else "",
        'İndirimli Fiyatı': discount_price if discount_price is not None else "",
        'Alış Fiyatı': purchase_price,
        'Barkod Listesi': root_info.get('barcode_list', ""),
        'SKU': sku,
        'Silindi mi?': "",
        'Marka': root_info.get('brand', ""),
        'Kategoriler': root_info.get('categories', ""),
        'Etiketler': root_info.get('tags', ""),
        'Resim URL': root_info.get('all_images', ""),
        'Metadata Başlık': "",
        'Metadata Açıklama': "",
        'Slug': root_info.get('slug', ""),
        'Stok:Ana Depo': stock,
        'Tip': "",
        'Varyant Tip 1': variant_tip_1,
        'Varyant Değer 1': variant_deger_1,
        'Varyant Tip 2': variant_tip_2,
        'Varyant Değer 2': variant_deger_2,
        'Desi': "",
        'HS Kod': "",
        'Birim Ürün Miktarı': "",
        'Ürün Birimi': "",
        'Satılan Ürün Miktarı': "",
        'Satılan Ürün Birimi': "",
        'Google Ürün Kategorisi': "",
        'Tedarikçi': "",
        'Stoğu Tükenince Satmaya Devam Et': "",
        f'Satış Kanalı:{store_name}': sales_channel,
        f'Sepet Başına Minimum Alma Adeti:{store_name}': "",
        f'Sepet Başına Maksimum Alma Adeti:{store_name}': "",
        'Varyant Aktiflik': ""
    }

    return row_data

def resolve_stock_code(row: pd.Series, stock_code_col: Optional[str]) -> str:
    if stock_code_col and stock_code_col in row and pd.notna(row[stock_code_col]):
        return str(row[stock_code_col]).strip()
    return ""


def ideasoft_to_ikas(df: pd.DataFrame, store_name: str = "dijistil") -> pd.DataFrame:
    """
    Ideasoft formatını ikas formatına dönüştürür
    
    Args:
        df: Ideasoft DataFrame
        store_name: Mağaza adı (varsayılan: "dijistil")
    """
    df.columns = df.columns.str.strip()

    stock_code_col = None
    root_col = None
    for col in df.columns:
        col_lower = str(col).lower()
        if col_lower == "stockcode":
            stock_code_col = col
        if col_lower == "rootproductstockcode":
            root_col = col
        if stock_code_col and root_col:
            break
    if not stock_code_col:
        for col in df.columns:
            if "stock" in str(col).lower() and "code" in str(col).lower():
                stock_code_col = col
                break

    ikas_columns = [
        'Ürün Grup ID', 'Varyant ID', 'İsim', 'Açıklama', 'Satış Fiyatı',
        'İndirimli Fiyatı', 'Alış Fiyatı', 'Barkod Listesi', 'SKU',
        'Silindi mi?', 'Marka', 'Kategoriler', 'Etiketler', 'Resim URL',
        'Metadata Başlık', 'Metadata Açıklama', 'Slug', 'Stok:Ana Depo',
        'Tip', 'Varyant Tip 1', 'Varyant Değer 1', 'Varyant Tip 2',
        'Varyant Değer 2', 'Desi', 'HS Kod', 'Birim Ürün Miktarı',
        'Ürün Birimi', 'Satılan Ürün Miktarı', 'Satılan Ürün Birimi',
        'Google Ürün Kategorisi', 'Tedarikçi', 'Stoğu Tükenince Satmaya Devam Et',
        f'Satış Kanalı:{store_name}', f'Sepet Başına Minimum Alma Adeti:{store_name}',
        f'Sepet Başına Maksimum Alma Adeti:{store_name}', 'Varyant Aktiflik'
    ]

    result_rows = []
    used_indices = set()

    variants_by_root = defaultdict(list)
    if root_col:
        for idx, row in df.iterrows():
            if pd.notna(row[root_col]):
                root_value = str(row[root_col]).strip()
                if root_value:
                    variants_by_root[root_value].append((row.name, row))

    root_rows = {}
    if stock_code_col:
        for idx, row in df.iterrows():
            if pd.notna(row[stock_code_col]):
                stock_value = str(row[stock_code_col]).strip()
                if stock_value in variants_by_root and stock_value not in root_rows:
                    root_rows[stock_value] = (row.name, row)

    for root_stock, variant_entries in variants_by_root.items():
        root_entry = root_rows.get(root_stock)
        if not root_entry:
            continue
        root_idx, root_row = root_entry
        used_indices.add(root_idx)
        root_info = extract_root_metadata(root_row, df)
        group_rows = [root_row] + [variant_row for _, variant_row in variant_entries]
        root_info['all_images'] = collect_images_for_group(pd.DataFrame(group_rows))
        product_group_id = resolve_stock_code(root_row, stock_code_col)

        for variant_idx, variant_row in variant_entries:
            used_indices.add(variant_idx)
            row_data = build_variant_row(variant_row, df, root_info, product_group_id, store_name)
            result_rows.append(row_data)

    for idx, row in df.iterrows():
        if idx in used_indices:
            continue
        root_info = extract_root_metadata(row, df)
        root_info['all_images'] = collect_images_for_group(pd.DataFrame([row]))
        row_data = build_variant_row(row, df, root_info, resolve_stock_code(row, stock_code_col), store_name)
        result_rows.append(row_data)

    result_df = pd.DataFrame(result_rows)

    for col in ikas_columns:
        if col not in result_df.columns:
            result_df[col] = ""

    result_df = result_df[ikas_columns]

    return result_df

# Streamlit UI
st.title("🔄 Ideasoft → ikas Dönüştürücü")
st.markdown("---")

st.sidebar.header("📋 Bilgilendirme")
st.sidebar.info("""
Bu uygulama, Ideasoft ürün dışa aktarım dosyasını 
ikas e-ticaret platformunun ürün içe aktarım formatına 
dönüştürür.

**Özellikler:**
- ✅ Ana satır ve varyant satırlarını otomatik tespit eder
- ✅ Görselleri toplar ve birleştirir
- ✅ Varyant bilgilerini doğru formatta oluşturur
- ✅ Slug otomatik oluşturur
""")

uploaded_file = st.file_uploader(
    "📁 Ideasoft dışa aktarım dosyasını yükleyin",
    type=['xlsx', 'xls', 'csv'],
    help="Ideasoft'tan dışa aktardığınız Excel veya CSV dosyasını seçin"
)

if uploaded_file is not None:
    try:
        # Dosyayı yükle
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file, encoding='utf-8')
        else:
            df = pd.read_excel(uploaded_file, engine='openpyxl')
        
        st.success(f"✅ Dosya yüklendi: {uploaded_file.name}")
        st.info(f"📊 Toplam satır sayısı: {len(df)}")
        
        # Önizleme
        preview_df = df.copy()
        for col in preview_df.select_dtypes(include=["object"]).columns:
            preview_df[col] = preview_df[col].astype(str)
        with st.expander("👀 Ideasoft Dosyası Önizleme", expanded=False):
            st.dataframe(preview_df.head(10), use_container_width=True)
            st.caption(f"Toplam {len(df)} satır, {len(df.columns)} sütun")
        
        # Mağaza adı girişi
        st.markdown("---")
        store_name = st.text_input(
            "🏪 Mağaza Adı",
            value="dijistil",
            help="Satış kanalı ve sepet ayarları için kullanılacak mağaza adını girin (örn: dijistil, mağaza1, vb.)",
            placeholder="dijistil"
        )
        
        if not store_name or not store_name.strip():
            st.warning("⚠️ Lütfen mağaza adını girin!")
            store_name = "dijistil"  # Varsayılan değer
        
        # Dönüştürme butonu
        if st.button("🔄 Dönüştür", type="primary", use_container_width=True):
            with st.spinner("Dönüştürme işlemi yapılıyor..."):
                try:
                    # Dönüştürme işlemi
                    ikas_df = ideasoft_to_ikas(df, store_name.strip())
                    
                    st.success(f"✅ Dönüştürme tamamlandı! {len(ikas_df)} satır oluşturuldu.")
                    
                    # Sonuç önizleme
                    with st.expander("👀 ikas Formatı Önizleme", expanded=True):
                        st.dataframe(ikas_df.head(20), use_container_width=True)
                        st.caption(f"Toplam {len(ikas_df)} satır, {len(ikas_df.columns)} sütun")
                    
                    # İndirme butonları
                    st.markdown("---")
                    st.subheader("📥 İndirme")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        # CSV olarak indir
                        # Dinamik sütun isimlerini oluştur
                        dynamic_ikas_columns = [
                            'Ürün Grup ID', 'Varyant ID', 'İsim', 'Açıklama', 'Satış Fiyatı', 
                            'İndirimli Fiyatı', 'Alış Fiyatı', 'Barkod Listesi', 'SKU', 
                            'Silindi mi?', 'Marka', 'Kategoriler', 'Etiketler', 'Resim URL', 
                            'Metadata Başlık', 'Metadata Açıklama', 'Slug', 'Stok:Ana Depo', 
                            'Tip', 'Varyant Tip 1', 'Varyant Değer 1', 'Varyant Tip 2', 
                            'Varyant Değer 2', 'Desi', 'HS Kod', 'Birim Ürün Miktarı', 
                            'Ürün Birimi', 'Satılan Ürün Miktarı', 'Satılan Ürün Birimi', 
                            'Google Ürün Kategorisi', 'Tedarikçi', 'Stoğu Tükenince Satmaya Devam Et', 
                            f'Satış Kanalı:{store_name.strip()}', f'Sepet Başına Minimum Alma Adeti:{store_name.strip()}', 
                            f'Sepet Başına Maksimum Alma Adeti:{store_name.strip()}', 'Varyant Aktiflik'
                        ]
                        # Sütun sırasını garantilemek için sütunları yeniden sırala
                        ikas_df_export = ikas_df[dynamic_ikas_columns].copy()
                        
                        # CSV'yi string olarak oluştur (encoding parametresi string döndürürken çalışmaz)
                        csv_bytes = ikas_df_export.to_csv(index=False, sep=',', lineterminator='\n', quoting=1).encode('utf-8')  # quoting=1 means QUOTE_ALL
                        st.download_button(
                            label="📄 CSV olarak indir",
                            data=csv_bytes,
                            file_name="ikas_urun_import.csv",
                            mime="text/csv; charset=utf-8",
                            use_container_width=True
                        )
                    
                    with col2:
                        # Excel olarak indir
                        excel_buffer = BytesIO()
                        with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                            # Aynı dinamik sütun sırasını kullan
                            ikas_df[dynamic_ikas_columns].to_excel(writer, index=False, sheet_name='Ürünler')
                        st.download_button(
                            label="📊 Excel olarak indir",
                            data=excel_buffer.getvalue(),
                            file_name="ikas_urun_import.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True
                        )
                    
                    # İstatistikler
                    st.markdown("---")
                    st.subheader("📈 Dönüştürme İstatistikleri")
                    
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Giriş Satırı", len(df))
                    with col2:
                        st.metric("Çıkış Satırı", len(ikas_df))
                    with col3:
                        unique_groups = ikas_df['Ürün Grup ID'].nunique()
                        st.metric("Ürün Grubu", unique_groups)
                    with col4:
                        variant_products = len(ikas_df[ikas_df['Ürün Grup ID'] != ''])
                        st.metric("Varyantlı Ürün", variant_products)
                    
                except Exception as e:
                    st.error(f"❌ Dönüştürme hatası: {str(e)}")
                    st.exception(e)
    
    except Exception as e:
        st.error(f"❌ Dosya yükleme hatası: {str(e)}")
        st.exception(e)

else:
    st.info("👆 Lütfen Ideasoft dışa aktarım dosyasını yükleyin")
    
    # Kullanım talimatları
    with st.expander("📖 Kullanım Talimatları", expanded=True):
        st.markdown("""
        ### Adımlar:
        
        1. **Ideasoft'tan Dışa Aktarım:**
           - Ideasoft yönetim panelinizde **Entegrasyonlar > Idea Output Çıktı Sistemi** bölümüne gidin
           - "Standart IdeaOutput Katalog Çıktısı v3 (EXCEL)" seçeneğini kullanarak dosyayı indirin
        
        2. **Dosya Yükleme:**
           - Yukarıdaki dosya yükleme alanına tıklayın
           - İndirdiğiniz Excel veya CSV dosyasını seçin
        
        3. **Dönüştürme:**
           - "Dönüştür" butonuna tıklayın
           - Sonuçları önizleyin
        
        4. **İndirme:**
           - CSV veya Excel formatında indirin
           - ikas yönetim panelinizde **Ürünler > Toplu İçe Aktarım** bölümünden yükleyin
        
        ### Önemli Notlar:
        
        - ✅ Ana satır bilgileri (İsim, Barkod Listesi) ilk satırdan alınır
        - ✅ Sadece varyant satırları ikas çıktısına dönüştürülür
        - ✅ Görseller otomatik olarak toplanır ve birleştirilir
        - ✅ Varyant bilgileri otomatik tespit edilir
        - ✅ Slug otomatik oluşturulur
        """)

