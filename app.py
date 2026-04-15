import streamlit as st
import requests
from bs4 import BeautifulSoup
from langchain_groq import ChatGroq
import re

#Groq API Key
llm = ChatGroq(
    groq_api_key=st.secrets["GROQ_API_KEY"],
    model_name="llama3-70b-8192"
)

#PAGE CONFIG  
st.set_page_config(page_title="AI Landing Page Personalizer", layout="wide")

st.title("🚀 AI Landing Page Personalizer")
st.caption("✨ AI-powered personalization using ad intent + CRO principles")

#INPUT
col1, col2 = st.columns(2)

with col1:
    ad_input = st.text_area("📢 Enter Ad Copy")

with col2:
    url_input = st.text_input("🌐 Enter Landing Page URL")

#SCRAPER
def get_page_content(url):
    try:
        response = requests.get(url, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        headline = soup.find("h1")
        headline_text = headline.get_text().strip() if headline else "No headline found"

        paragraphs = soup.find_all("p")
        body_text = " ".join([p.get_text().strip() for p in paragraphs[:5]])

        return headline_text, body_text

    except:
        return "Error fetching page", ""

# AI PERSONALIZATION 
def personalize(ad, headline, body):
    try:
        prompt = f"""
You are an expert in CRO (Conversion Rate Optimization).

Ad Copy:
{ad}

Landing Page:
Headline: {headline}
Body: {body}

TASK:
Rewrite the landing page content to match the ad intent and maximize conversions.

STRICT RULES:
- The new Headline MUST be completely different from: "{headline}"
- Headline must reflect the ad's core offer, benefit, or urgency
- Do NOT copy or paraphrase the original headline in any way
- Body must be persuasive, benefit-driven, and aligned with the ad
- Add urgency and user value
- Keep it realistic and professional

YOU MUST USE EXACTLY THIS OUTPUT FORMAT (no extra text before or after):
Headline: <your new headline here>
Body: <2-3 persuasive lines here>
CTA: <strong action phrase here>
"""
        response = llm.invoke(prompt)
        return response.content.strip()

    except Exception as e:
        return f"""Headline: 🔥 {ad[:60]} – Exclusive Offer Inside
Body: Upgrade your experience with this exclusive offer. Designed to give you maximum value and performance. Don't miss out!
CTA: 👉 Grab the Deal Now!!!"""

#PARSE OUTPUT
def parse_output(result):
    try:
        # Use regex to robustly extract each section regardless of extra whitespace or ordering
        headline_match = re.search(r"Headline:\s*(.+?)(?=\nBody:|\Z)", result, re.IGNORECASE | re.DOTALL)
        body_match     = re.search(r"Body:\s*(.+?)(?=\nCTA:|\Z)",      result, re.IGNORECASE | re.DOTALL)
        cta_match      = re.search(r"CTA:\s*(.+?)(?=\n[A-Z]|\Z)",      result, re.IGNORECASE | re.DOTALL)

        headline_part = headline_match.group(1).strip() if headline_match else "Check out this exclusive offer!"
        body_part     = body_match.group(1).strip()     if body_match     else result
        cta_part      = cta_match.group(1).strip()      if cta_match      else "Get Started Now →"

        return headline_part, body_part, cta_part

    except:
        return "Check out this exclusive offer!", result, "Get Started Now →"

# IMAGE QUERY — direct extraction, no LLM
# Words that are too generic to be useful for image search
STOPWORDS = {
    "a","an","the","and","or","but","in","on","at","to","for","of","with",
    "is","are","was","were","be","been","get","off","up","buy","now","our",
    "your","this","that","it","its","we","you","i","my","all","new","from",
    "sale","deal","offer","save","free","best","top","great","good","more",
    "shop","store","online","exclusive","limited","time","today","only","just",
    "percent","%","–","-","!",".",",","*","(",")","/"
}

def generate_image_query(ad, headline=""):
    """
    Extracts the most meaningful 3 words from the ad copy + headline
    to form a precise, relevant Pexels search query.
    No LLM call — avoids hallucinated or off-topic keywords.
    """
    combined = f"{ad} {headline}".lower()
    # Tokenise and filter
    tokens = re.findall(r"[a-z]+", combined)
    keywords = [t for t in tokens if t not in STOPWORDS and len(t) > 2]

    # Deduplicate while preserving order
    seen = set()
    unique = []
    for k in keywords:
        if k not in seen:
            seen.add(k)
            unique.append(k)

    query = " ".join(unique[:3]) if unique else "product lifestyle"
    return query

#IMAGE FETCH (Pexels API)
PEXELS_API_KEY = st.secrets["PEXELS_API_KEY"] 

def get_image_url(query):
    """
    Searches Pexels with the extracted keyword query.
    Tries up to 3 results and picks the most landscape-friendly one.
    Falls back to Picsum only if Pexels fails entirely.
    """
    try:
        headers = {"Authorization": PEXELS_API_KEY}
        params = {"query": query, "per_page": 3, "orientation": "landscape"}
        r = requests.get("https://api.pexels.com/v1/search", headers=headers, params=params, timeout=5)
        if r.status_code == 200:
            photos = r.json().get("photos", [])
            if photos:
                return photos[0]["src"]["large"]
    except:
        pass

    # Fallback: Picsum with keyword seed
    seed = abs(hash(query)) % 1000
    return f"https://picsum.photos/seed/{seed}/800/400"


# MAIN
if st.button("✨ Generate Personalized Page"):

    if not ad_input or not url_input:
        st.warning("⚠️ Please enter both Ad Copy and URL")
    else:
        with st.spinner("Processing..."):

            headline, body = get_page_content(url_input)
            result = personalize(ad_input, headline, body)

            # Debug: show raw LLM output so you can inspect it
            with st.expander("🔎 Raw LLM Output (for debugging)"):
                st.code(result)

            headline_p, body_p, cta_p = parse_output(result)

            # Image query from ad + headline (no LLM, direct extraction)
            image_query = generate_image_query(ad_input, headline)
            image_url = get_image_url(image_query)

        st.success("✅ Page successfully personalized based on ad intent!")
        st.divider()

        #OUTPUT
        st.subheader("🔍 Original vs Personalized")

        col3, col4 = st.columns(2)

        with col3:
            st.markdown("### Original Headline")
            st.write(headline)

            st.markdown("### Original Body")
            st.write(body)

        with col4:
            st.markdown("### ✨ Personalized Output")

            # Image
            if image_url:
                st.image(image_url, use_container_width=True)
            else:
                st.info("Image could not be loaded.")

            #Premium Cards
            st.markdown(f"""
            <div style="
            background: linear-gradient(135deg, #1e1e1e, #2a2a2a);
            padding:20px;
            border-radius:15px;
            margin-bottom:15px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
            ">
            <h3>🔥 Headline</h3>
            <p style="font-size:20px;font-weight:500;">{headline_p}</p>
            </div>

            <div style="
            background: linear-gradient(135deg, #1e1e1e, #2a2a2a);
            padding:20px;
            border-radius:15px;
            margin-bottom:15px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
            ">
            <h3>📝 Body</h3>
            <p style="font-size:16px;line-height:1.6;">{body_p}</p>
            </div>

            <div style="
            background: linear-gradient(135deg, #ff4b2b, #ff416c);
            padding:20px;
            border-radius:15px;
            box-shadow: 0 4px 20px rgba(255,65,108,0.4);
            ">
            <h3>👉 Call To Action</h3>
            <p style="font-size:18px;font-weight:bold;color:white;">{cta_p}</p>
            </div>
            """, unsafe_allow_html=True)