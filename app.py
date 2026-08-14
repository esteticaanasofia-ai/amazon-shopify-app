import streamlit as st
import requests
from bs4 import BeautifulSoup
import shopify
import re

st.set_page_config(page_title="Updater Amazon -> Shopify", page_icon="🛍️", layout="centered")

st.title("🛍️ Actualizador de Productos: Amazon a Shopify")
st.markdown("Extrae fotos y descripciones de **Amazon** y actualiza un producto de **Shopify** manteniendo intactos tus SKUs y variantes de China.")

# Sidebar - Configuración
st.sidebar.header("⚙️ Configuración de Shopify")
shopify_shop_url = st.sidebar.text_input("URL de la Tienda (ej: tu-tienda.myshopify.com)", placeholder="mi-tienda.myshopify.com")
shopify_api_token = st.sidebar.text_input("Admin API Access Token", type="password", placeholder="shpat_xxxxxxxxxxxxxxxx")

def extraer_datos_amazon(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        return None, f"Error al acceder a Amazon (Código {response.status_code})"
    
    soup = BeautifulSoup(response.content, "html.parser")
    title_element = soup.find("span", {"id": "productTitle"})
    title = title_element.get_text().strip() if title_element else "Producto Sin Título"
    
    bullet_list = []
    feature_div = soup.find("div", {"id": "feature-bullets"})
    if feature_div:
        for li in feature_div.find_all("li"):
            text = li.get_text().strip()
            if text:
                bullet_list.append(text)
                
    description_html = "<ul>" + "".join([f"<li>{b}</li>" for b in bullet_list]) + "</ul>"
    
    images = []
    img_matches = re.findall(r'"hiRes":"(https://m.media-amazon.com/images/I/[^"]+)"', response.text)
    if img_matches:
        images = list(dict.fromkeys(img_matches))[:8]
    else:
        large_matches = re.findall(r'"large":"(https://m.media-amazon.com/images/I/[^"]+)"', response.text)
        images = list(dict.fromkeys(large_matches))[:8]

    return {
        "title": title,
        "description_html": description_html,
        "images": images
    }, None

st.subheader("1. Conectar y Seleccionar Producto de Shopify")

if shopify_shop_url and shopify_api_token:
    try:
        shopify.ShopifyResource.set_site(f"https://{shopify_api_token}@{shopify_shop_url}/admin/api/2024-01")
        products = shopify.Product.find(limit=50)
        product_dict = {f"{p.title} (ID: {p.id})": p.id for p in products}
        selected_product_name = st.selectbox("Seleccioná el producto de tu Shopify a actualizar:", list(product_dict.keys()))
        selected_product_id = product_dict[selected_product_name]
    except Exception as e:
        st.error(f"Error de conexión con Shopify: {str(e)}")
        selected_product_id = None
else:
    st.info("👈 Primero ingresá la URL y el Token de tu tienda en la barra lateral.")
    selected_product_id = None

st.subheader("2. Pegar Enlace de Amazon")
amazon_url = st.text_input("URL del Producto en Amazon EE. UU. (amazon.com):", placeholder="https://www.amazon.com/dp/B08N5WRWNW")

if st.button("🚀 Extraer de Amazon y Actualizar Shopify", type="primary"):
    if not selected_product_id:
        st.error("Debes seleccionar un producto de Shopify.")
    elif not amazon_url:
        st.error("Debes ingresar una URL válida de Amazon.")
    else:
        with st.spinner("Extrayendo datos de Amazon..."):
            amazon_data, error = extraer_datos_amazon(amazon_url)
            
        if error:
            st.error(error)
        else:
            st.success("¡Datos extraídos de Amazon con éxito!")
            with st.spinner("Actualizando producto en Shopify..."):
                try:
                    product = shopify.Product.find(selected_product_id)
                    product.title = amazon_data['title']
                    product.body_html = amazon_data['description_html']
                    product.images = [{'src': img_url} for img_url in amazon_data['images']]
                    product.save()
                    st.balloons()
                    st.success(f"✅ ¡Producto ID {selected_product_id} actualizado correctamente en Shopify!")
                except Exception as e:
                    st.error(f"Error al actualizar en Shopify: {str(e)}")
