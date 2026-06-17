import streamlit as st
import requests

st.set_page_config(page_title="Color Pallette Picker", page_icon="🎨", layout="centered")

st.markdown("""
    <style>
    .hashtag {
        display: inline-block;
        color: #31333F;
        margin-bottom: 10px;
        font-weight: bold;
        font-size: 18px;
    }
    .color-label {
        text-align: center;
        font-family: monospace;
        font-weight: bold;
        font-size: 14px;
    }
    .color-card {
    display: flex;
    flex-direction: column;
    height: 150px;
    border-radius: 8px;
    padding: 15px;
    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    transition: transform 0.2s;
    }
    .color-card:hover {
        transform: translateY(-5px);
    }
    </style>
""", unsafe_allow_html=True)

st.title("Color Pallette Recommender")
st.markdown("##### 단어를 입력하면 어울리는 컬러 팔레트를 추천해주는 애플리케이션입니다.")

with st.form("input_form"):
    keyword = st.text_input("영단어를 입력해주세요:")
    selected_mood = st.pills("원하는 분위기를 골라보세요:", ["default","pastel", "dark", "bright"])
    submit_button = st.form_submit_button("✨ 컬러팔레트 생성하기")

if submit_button:
    if not keyword:
        st.warning("단어를 입력해주세요!")
    else:
        with st.spinner("로딩 중..."):
            FASTAPI_URL = "http://back:8000/recommend"
            actual_mood = "" if selected_mood == "default" else selected_mood
            payload = {"keyword": keyword, "mood": actual_mood}
            
            try:
                response = requests.post(FASTAPI_URL, json=payload)
                response.raise_for_status()
                data = response.json()
            except Exception:
                try:
                    FASTAPI_URL_LOCAL = "http://localhost:8000/recommend"
                    response = requests.post(FASTAPI_URL_LOCAL, json=payload)
                    response.raise_for_status()
                    data = response.json()
                except Exception:
                    st.error("백엔드 통신 에러! FastAPI 서버가 켜져 있는지 확인해주세요.")
                    data = None

            if data:
                if "error" in data:
                    st.error(data["error"])
                else:
                    recs = data["recommendations"]
                    
                    st.markdown("---")
                    st.markdown("### ✨ 추천 컬러팔레트")
                    
                    tag_cols = st.columns(len(recs))
                    for i, col in enumerate(tag_cols):
                        adj = recs[i]["adjective"].upper()
                        
                        with col:
                            st.markdown(f"""
                                <div style='text-align: left;'>
                                    <span class='hashtag'>{adj}</span>
                                </div>
                            """, unsafe_allow_html=True)
                    
                    cols = st.columns(len(recs))
                    for i, col in enumerate(cols):
                        hex_color = recs[i]["color"]
                        with col:
                            st.markdown(f"<div class='color-card' style='background-color: {hex_color};'></div>", unsafe_allow_html=True)
                            st.markdown(f"<div class='color-label'>{hex_color}</div>", unsafe_allow_html=True)