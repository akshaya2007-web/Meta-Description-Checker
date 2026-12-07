import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import io

# Page Config
st.set_page_config(page_title="Meta Description Checker", page_icon="🔍")

st.title("🔍 Meta Description Checker")
st.write("Enter URLs (one per line) to check if their meta description length falls between **150-160 characters**.")

urls_input = st.text_area("Paste URLs here:", height=150, placeholder="https://example.com\nhttps://google.com")

def check_meta_descriptions(urls):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36'
    }
    results = []

    for url in urls:
        url = url.strip()
        if not url:
            continue
            
        formatted_url = url if url.startswith(('http://', 'https://')) else f'https://{url}'
        
        try:
            response = requests.get(formatted_url, headers=headers, timeout=10)
            
            if response.status_code != 200:
                results.append({
                    "URL": url,
                    "Length": 0,
                    "Status": "Warning: Double check",
                    "Details": f"HTTP Error {response.status_code}"
                })
                continue

            soup = BeautifulSoup(response.text, 'html.parser')
            meta_desc = soup.find('meta', attrs={'name': lambda x: x and x.lower() == 'description'})
            
            if meta_desc and meta_desc.get('content'):
                desc_text = meta_desc['content'].strip()
                length = len(desc_text)
                
                status = "Good" if 150 <= length <= 160 else "Warning: Double check"
                    
                results.append({
                    "URL": url,
                    "Length": length,
                    "Status": status,
                    "Details": desc_text
                })
            else:
                results.append({
                    "URL": url,
                    "Length": 0,
                    "Status": "Warning: Double check",
                    "Details": "Meta description tag missing or empty"
                })

        except Exception as e:
            results.append({
                "URL": url,
                "Length": 0,
                "Status": "Warning: Double check",
                "Details": f"Failed to reach site: {str(e)}"
            })

    return results

def create_report_image(df):
    """Generates a styled PNG summary image card of the results."""
    # Image Canvas Dimensions
    width = 800
    row_height = 40
    padding = 60
    height = padding * 2 + 100 + (len(df) * row_height)

    # Create white canvas
    img = Image.new('RGB', (width, height), color='#FFFFFF')
    draw = ImageDraw.Draw(img)

    # Header section
    draw.rectangle([(0, 0), (width, 80)], fill='#1E293B')
    draw.text((30, 25), "Meta Description Audit Report", fill='#FFFFFF')

    # Table Headers
    y = 110
    draw.text((30, y), "URL", fill='#64748B')
    draw.text((450, y), "Length", fill='#64748B')
    draw.text((580, y), "Status", fill='#64748B')
    
    y += 30
    draw.line([(30, y), (width - 30, y)], fill='#E2E8F0', width=2)

    # Populate Data Rows
    y += 15
    for _, row in df.iterrows():
        url_text = row['URL'][:50] + '...' if len(row['URL']) > 50 else row['URL']
        draw.text((30, y), url_text, fill='#0F172A')
        draw.text((460, y), str(row['Length']), fill='#0F172A')

        # Status badge color
        status_bg = '#DCFCE7' if row['Status'] == 'Good' else '#FEF3C7'
        status_fg = '#166534' if row['Status'] == 'Good' else '#92400E'
        
        draw.rectangle([(570, y - 4), (750, y + 20)], fill=status_bg)
        draw.text((580, y), row['Status'], fill=status_fg)

        y += row_height

    # Convert to downloadable byte stream
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


# Main Action
if st.button("Check Meta Descriptions", type="primary"):
    url_list = [line for line in urls_input.split("\n") if line.strip()]
    
    if not url_list:
        st.warning("Please enter at least one URL.")
    else:
        with st.spinner("Analyzing websites..."):
            data = check_meta_descriptions(url_list)
            df = pd.DataFrame(data)
            
            # Save to session state so it stays on screen
            st.session_state['results_df'] = df

if 'results_df' in st.session_state:
    df = st.session_state['results_df']
    
    st.subheader("Results")
    
    def highlight_status(val):
        color = '#d4edda' if val == 'Good' else '#fff3cd'
        return f'background-color: {color}'

    st.dataframe(
        df.style.map(highlight_status, subset=['Status']),
        use_container_width=True
    )

    col1, col2 = st.columns(2)
    
    # 1. Image Report Download
    with col1:
        img_bytes = create_report_image(df)
        st.download_button(
            label="📸 Download Image Report (PNG)",
            data=img_bytes,
            file_name="meta_description_report.png",
            mime="image/png"
        )
        
    # 2. CSV Export Option
    with col2:
        csv_data = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📄 Export to CSV",
            data=csv_data,
            file_name="meta_descriptions.csv",
            mime="text/csv"
        )