import streamlit as st
import google.generativeai as genai
import json
import re
import os
import hashlib
from datetime import datetime

try:
    from prompt import LG_SYSTEM_PROMPT
    PROMPT_AVAILABLE = True
except ImportError:
    LG_SYSTEM_PROMPT = "LG Art Director System STEP 3 v5.9.0 System Prompt Placeholder"
    PROMPT_AVAILABLE = False

APP_TITLE = "LG Art Director System STEP 3 v5.9.0"
APP_CAPTION = "📦 Product Composite Prompt Generator"
SYSTEM_GREETING = (
    "Step 1/2 JSON과 제품 정보를 입력해주세요.\n\n"
    "**5-SET 제품 합성 프롬프트**를 생성합니다.\n\n"
    "예시: `LG 스타일러, 파리 아파트, 밀라노 스타일 침실`"
)

MODEL_OPTIONS = [
    "gemini-2.0-flash",
    "gemini-2.0-flash-001",
    "gemini-2.0-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-flash-latest",
    "gemini-pro-latest",
]

MODEL_EXCLUDE_TOKENS = (
    "image", "audio", "tts", "native", "preview", "exp",
    "embedding", "gemma", "nano", "aqa", "imagen", "veo", "robotics",
)

# 제품 카테고리
PRODUCT_CATEGORY_OPTIONS = [
    "TV", "Refrigerator", "Washer", "Dryer", "Styler",
    "Air Purifier", "AC", "Oven", "Dishwasher", "Vacuum",
]
PRODUCT_CATEGORY_LABELS = {
    "TV": "TV / 디스플레이",
    "Refrigerator": "냉장고",
    "Washer": "세탁기",
    "Dryer": "건조기",
    "Styler": "스타일러",
    "Air Purifier": "공기청정기",
    "AC": "에어컨",
    "Oven": "오븐/레인지",
    "Dishwasher": "식기세척기",
    "Vacuum": "청소기",
}

# 제품 라인
PRODUCT_LINE_OPTIONS = ["Objet", "Signature", "Standard"]
PRODUCT_LINE_LABELS = {
    "Objet": "Objet Collection",
    "Signature": "LG SIGNATURE",
    "Standard": "Standard",
}

# Hand Policy
HAND_POLICY_OPTIONS = ["OFF", "SAFE", "ON"]
HAND_POLICY_LABELS = {
    "OFF": "OFF - 손 프레임아웃",
    "SAFE": "SAFE - 안전 상호작용 ⭐기본",
    "ON": "ON - 완전 상호작용",
}

# TV State (TV일 때만)
TV_STATE_OPTIONS = ["OFF", "AMBIENT", "CONTENT"]
TV_STATE_LABELS = {
    "OFF": "OFF - 화면 꺼짐",
    "AMBIENT": "AMBIENT - 앰비언트 모드",
    "CONTENT": "CONTENT - 콘텐츠 표시",
}

# Logo Mode
LOGO_MODE_OPTIONS = ["AUTO", "OFF", "ON"]
LOGO_MODE_LABELS = {
    "AUTO": "AUTO - 참조 기반 자동",
    "OFF": "OFF - 로고 없음",
    "ON": "ON - 로고 표시",
}

# Output Mode
OUTPUT_MODE_OPTIONS = ["STANDARD", "THREE_PASS", "AB_TEST"]
OUTPUT_MODE_LABELS = {
    "STANDARD": "Standard 5-SET",
    "THREE_PASS": "3-Pass 합성용",
    "AB_TEST": "A/B 테스트",
}

# Room Target
ROOM_TYPE_OPTIONS = ["Kitchen", "Living", "Bedroom", "Laundry", "Bathroom", "Study", "Dining"]
GRID_ZONE_OPTIONS = ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3"]

JSON_BLOCK_RE = re.compile(r"```json\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


def default_settings():
    return {
        "project_id": "LG_AD_2026_STEP3_01",
        # 제품 정보
        "product_model": "",
        "product_category": "Styler",
        "product_width": 445,
        "product_height": 1850,
        "product_depth": 585,
        "product_door_config": "Single Door",
        "product_handle": "Integrated",
        "product_color": "Mist Beige",
        "product_line": "Objet",
        "product_url": "",
        # Room Target
        "room_type": "Bedroom",
        "grid_zone": "B2",
        # Step 3 설정
        "hand_policy": "SAFE",
        "tv_state": "OFF",
        "auto_harmonize": True,
        "logo_mode": "AUTO",
        "output_mode": "STANDARD",
    }


def parse_json_input(json_text):
    """JSON 파싱"""
    if not json_text or not json_text.strip():
        return None, "JSON이 비어있습니다."
    
    try:
        match = JSON_BLOCK_RE.search(json_text)
        if match:
            json_text = match.group(1)
        data = json.loads(json_text.strip())
        return data, None
    except json.JSONDecodeError as e:
        return None, f"JSON 파싱 오류: {e}"


def extract_step1_values(step1_json):
    """Step 1 JSON에서 값 추출"""
    if not step1_json:
        return {}
    
    extracted = {}
    extracted["region"] = step1_json.get("region", "EU")
    extracted["city"] = step1_json.get("city", "Paris")
    extracted["season"] = step1_json.get("season", "WINTER")
    extracted["fashion_color"] = step1_json.get("fashion_color", "#C19A6B")
    extracted["biometric_ids"] = step1_json.get("biometric_ids", [])
    
    fixed = step1_json.get("fixed", {})
    extracted["model_age"] = fixed.get("age", 35)
    extracted["occupation"] = fixed.get("occupation", "")
    extracted["ethnicity"] = fixed.get("ethnicity", "")
    extracted["gender"] = fixed.get("gender", "")
    
    return extracted


def extract_step2_values(step2_json):
    """Step 2 JSON에서 값 추출"""
    if not step2_json:
        return {}
    
    extracted = {}
    extracted["housing_type"] = step2_json.get("housing_type", "APARTMENT")
    extracted["interior_style"] = step2_json.get("interior_style", "PARIS_STYLE")
    extracted["room_types"] = step2_json.get("room_types", [])
    extracted["light_kelvin"] = step2_json.get("light_kelvin", 2700)
    extracted["light_direction"] = step2_json.get("light_direction", "Northwest")
    extracted["dominant_palette"] = step2_json.get("dominant_palette", [])
    extracted["secondary_color"] = step2_json.get("secondary_color", "")
    extracted["negative_space_zones"] = step2_json.get("negative_space_zones", {})
    extracted["anchor_objects"] = step2_json.get("anchor_objects", [])
    extracted["camera_meta"] = step2_json.get("camera_meta", {})
    
    return extracted


def fingerprint_key(api_key):
    if not api_key:
        return ""
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:12]


def load_model_options(api_key):
    if not api_key:
        return MODEL_OPTIONS
    
    fingerprint = fingerprint_key(api_key)
    cached = st.session_state.get("model_options_cache", {})
    if cached.get("fingerprint") == fingerprint and cached.get("options"):
        return cached["options"]
    
    try:
        genai.configure(api_key=api_key)
        models = genai.list_models()
        options = []
        for model in models:
            name = getattr(model, "name", "")
            methods = getattr(model, "supported_generation_methods", []) or []
            if "generateContent" not in methods:
                continue
            if name.startswith("models/"):
                name = name.split("/", 1)[1]
            options.append(name)
        options = [
            option for option in options
            if option.startswith("gemini-")
            and not any(token in option for token in MODEL_EXCLUDE_TOKENS)
        ]
        options = sorted(set(options))
        if not options:
            options = MODEL_OPTIONS
    except Exception:
        options = MODEL_OPTIONS
    
    st.session_state["model_options_cache"] = {
        "fingerprint": fingerprint,
        "options": options,
    }
    return options


def build_chat_history(messages):
    history = []
    for msg in messages:
        role = msg.get("role")
        content = (msg.get("content") or "").strip()
        if not content:
            continue
        if role == "user":
            history.append({"role": "user", "parts": [content]})
        elif role == "assistant":
            history.append({"role": "model", "parts": [content]})
    return history


def get_chat_session(api_key, model_name, history):
    genai.configure(api_key=api_key)
    
    generation_config = {
        "temperature": 0.7,
        "top_p": 0.95,
        "top_k": 40,
        "max_output_tokens": 8192,
    }
    
    model = genai.GenerativeModel(
        model_name=model_name,
        generation_config=generation_config,
        system_instruction=LG_SYSTEM_PROMPT,
    )
    
    return model.start_chat(history=history)


def parse_response(text):
    json_data = None
    clean_text = text
    
    for match in JSON_BLOCK_RE.finditer(text):
        candidate = match.group(1).strip()
        try:
            json_data = json.loads(candidate)
            clean_text = (text[:match.start()] + text[match.end():]).strip()
            break
        except json.JSONDecodeError:
            continue
    
    return json_data, clean_text


def build_combined_prompt(settings, step1_data, step2_data, user_input):
    """Step 3용 프롬프트 조합"""
    lines = [
        "[STEP3_SYSTEM_OVERRIDE_DATA]",
        f"Project_ID: {settings['project_id']}",
        "",
        "[PRODUCT_DATA]",
        f"Model_Name: {settings['product_model']}",
        f"Category: {settings['product_category']}",
        f"Dimensions: W{settings['product_width']} x H{settings['product_height']} x D{settings['product_depth']} mm",
        f"Door_Config: {settings['product_door_config']}",
        f"Handle: {settings['product_handle']}",
        f"Color: {settings['product_color']}",
        f"Line: {settings['product_line']}",
    ]
    
    if settings.get("product_url"):
        lines.append(f"URL: {settings['product_url']}")
    
    lines.extend([
        "",
        "[ROOM_TARGET]",
        f"Room_Type: {settings['room_type']}",
        f"Grid_Zone: {settings['grid_zone']}",
        "",
        "[STEP3_SETTINGS]",
        f"Hand_Policy: {settings['hand_policy']}",
        f"Auto_Harmonize: {'ON' if settings['auto_harmonize'] else 'OFF'}",
        f"Logo_Mode: {settings['logo_mode']}",
        f"Output_Mode: {settings['output_mode']}",
    ])
    
    # TV State (TV일 때만)
    if settings['product_category'] == "TV":
        lines.append(f"TV_State: {settings['tv_state']}")
    
    if step1_data:
        lines.append("")
        lines.append("[STEP1_JSON_BLOCK]")
        lines.append("```json")
        lines.append(json.dumps(step1_data, indent=2, ensure_ascii=False))
        lines.append("```")
    
    if step2_data:
        lines.append("")
        lines.append("[STEP2_JSON_BLOCK]")
        lines.append("```json")
        lines.append(json.dumps(step2_data, indent=2, ensure_ascii=False))
        lines.append("```")
    
    lines.extend([
        "",
        "[USER_CREATIVE_DIRECTION]",
        user_input,
    ])
    
    return "\n".join(lines).strip()


# ─────────────────────────────────────────────────────────────
# Streamlit UI
# ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    .stChatMessage { font-family: 'Helvetica', sans-serif; }
    div[data-testid="stExpander"] {
        border: 1px solid #2b3447;
        border-radius: 8px;
        background-color: #1c2333;
    }
    div[data-testid="stExpander"] [data-testid="stMarkdownContainer"] {
        color: #f8fafc;
    }
    div[data-testid="stExpander"] svg,
    div[data-testid="stExpander"] path {
        color: #f8fafc;
        fill: currentColor;
    }
    button[data-testid="stCopyButton"] {
        background-color: rgba(59, 130, 246, 0.5) !important;
        border: 1px solid rgba(59, 130, 246, 0.65) !important;
        border-radius: 6px !important;
    }
    button[data-testid="stCopyButton"] svg,
    button[data-testid="stCopyButton"] path {
        color: #ffffff !important;
        fill: #ffffff !important;
    }
    .json-header { color: #3B82F6; font-weight: bold; }
    section[data-testid="stSidebar"] {
        background-color: #222a3a;
        border-right: 1px solid #1f2937;
        width: 42rem !important;
        min-width: 42rem !important;
        max-width: 42rem !important;
    }
    section[data-testid="stSidebar"] > div {
        width: 42rem !important;
        min-width: 42rem !important;
        max-width: 42rem !important;
    }
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] textarea,
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
    section[data-testid="stSidebar"] div[data-baseweb="input"] > div {
        background-color: #0f1117 !important;
    }
    .sidebar-label {
        font-size: 0.8rem;
        font-weight: 600;
        color: #ffffff;
        text-transform: uppercase;
        margin-bottom: 0.5rem;
    }
    .context-box {
        background-color: #f0f2f6;
        padding: 10px 15px;
        border-radius: 8px;
        font-size: 0.9rem;
        color: #333;
        margin-bottom: 20px;
    }
    .context-box .context-meta {
        font-size: 0.8rem;
        color: #666;
    }
    .step-status {
        padding: 8px 12px;
        border-radius: 6px;
        margin: 8px 0;
        font-size: 13px;
    }
    .step-ok { background-color: #3B82F622; border: 1px solid #3B82F6; color: #3B82F6; }
    .step-warn { background-color: #F5920022; border: 1px solid #F59200; color: #F59200; }
</style>
""",
    unsafe_allow_html=True,
)

if "applied_settings" not in st.session_state:
    st.session_state["applied_settings"] = default_settings()

if "step1_json_data" not in st.session_state:
    st.session_state["step1_json_data"] = None

if "step2_json_data" not in st.session_state:
    st.session_state["step2_json_data"] = None

api_key = ""
api_source = ""
model_option = MODEL_OPTIONS[0]

# ─────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    # 로고 헤더 (블루 테마)
    st.markdown(
        """
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 20px;">
            <div style="display: flex; align-items: center;">
                <svg viewBox="0 0 593 114" xmlns="http://www.w3.org/2000/svg" style="height:30px; width:auto; display:block;">
                    <path d="M487.606 59.5181H473.577V111.884H452.05V59.5181H438.021V41.0145H452.05V19.9712H473.577V41.0145H487.606V59.5181Z" fill="#3B82F6"/>
                    <path d="M417.277 6.78893C421.067 6.78893 424.211 8.03863 426.711 10.538C429.21 13.0374 430.46 16.1818 430.46 19.9712C430.46 23.7606 429.21 26.905 426.711 29.4044C424.211 31.9038 421.067 33.1535 417.277 33.1535C413.488 33.1535 410.344 31.9038 407.844 29.4044C405.345 26.905 404.095 23.7606 404.095 19.9712C404.095 16.1818 405.345 13.0374 407.844 10.538C410.344 8.03863 413.488 6.78893 417.277 6.78893ZM428.041 112.126H406.514V41.0145H428.041V112.126Z" fill="#3B82F6"/>
                    <path d="M323.085 113.578C315.99 113.578 309.621 111.965 303.977 108.74C298.414 105.596 294.06 101.202 290.916 95.5578C287.771 89.914 286.199 83.5446 286.199 76.4495C286.199 69.3544 287.771 62.985 290.916 57.3412C294.06 51.6974 298.414 47.3033 303.977 44.1589C309.621 40.9339 315.99 39.3214 323.085 39.3214C330.18 39.3214 336.509 40.9339 342.073 44.1589C347.716 47.3033 352.11 51.6974 355.255 57.3412C358.399 62.985 359.971 69.3544 359.971 76.4495C359.971 78.7876 359.81 81.0855 359.488 83.343H307.605C308.411 87.4549 310.185 90.6396 312.926 92.8971C315.668 95.1546 319.054 96.2834 323.085 96.2834C326.149 96.2834 328.85 95.7996 331.188 94.8321C333.607 93.784 335.26 92.4134 336.147 90.7202H357.795C356.585 95.2353 354.328 99.1859 351.022 102.572C347.716 106.039 343.645 108.74 338.807 110.675C333.97 112.61 328.729 113.578 323.085 113.578ZM338.928 69.4351C338.041 65.1619 336.227 61.9369 333.486 59.76C330.745 57.5025 327.278 56.3737 323.085 56.3737C318.893 56.3737 315.466 57.5025 312.805 59.76C310.145 61.9369 308.371 65.1619 307.484 69.4351H338.928Z" fill="#3B82F6"/>
                    <path d="M244.354 85.8827L235.768 95.5578V111.884H214.241V10.2961H235.768V69.9188L260.802 41.0145H284.748L257.537 71.2491L286.199 111.884H261.648L244.354 85.8827Z" fill="#3B82F6"/>
                    <path d="M156.148 113.578C149.456 113.578 143.489 111.965 138.249 108.74C133.008 105.596 128.936 101.202 126.034 95.5578C123.131 89.914 121.68 83.5446 121.68 76.4495C121.68 69.3544 123.131 62.985 126.034 57.3412C128.936 51.6974 133.008 47.3033 138.249 44.1589C143.489 40.9339 149.456 39.3214 156.148 39.3214C165.258 39.3214 172.031 42.3045 176.465 48.2708V41.0145H197.992V111.884H176.465V104.628C172.031 110.594 165.258 113.578 156.148 113.578ZM159.534 95.195C164.775 95.195 168.967 93.4615 172.112 89.9946C175.256 86.4471 176.828 81.932 176.828 76.4495C176.828 70.9669 175.256 66.4922 172.112 63.0253C168.967 59.4778 164.775 57.704 159.534 57.704C154.454 57.704 150.383 59.4778 147.319 63.0253C144.255 66.4922 142.723 70.9669 142.723 76.4495C142.723 81.932 144.255 86.4471 147.319 89.9946C150.383 93.4615 154.454 95.195 159.534 95.195Z" fill="#3B82F6"/>
                    <path d="M0 41.0145H21.527V47.7871C23.7039 44.8845 26.163 42.748 28.9043 41.3773C31.7262 40.0067 35.0722 39.3214 38.9422 39.3214C43.3766 39.3214 47.4079 40.2083 51.036 41.982C54.6642 43.6752 57.6473 46.1746 59.9855 49.4802C62.6461 46.0939 65.9115 43.5542 69.7815 41.8611C73.6515 40.1679 78.2472 39.3214 83.5685 39.3214C88.9704 39.3214 93.7273 40.6114 97.8392 43.1914C101.951 45.6908 105.136 49.319 107.393 54.0759C109.651 58.8328 110.78 64.4363 110.78 70.8863V111.884H89.2526V74.5145C89.2526 69.1126 88.2448 65.0006 86.2291 62.1787C84.2135 59.2762 81.2303 57.825 77.2797 57.825C73.8128 57.825 71.1118 59.1553 69.1768 61.8159C67.3224 64.4766 66.3146 68.3466 66.1534 73.426V111.884H44.6263V74.5145C44.6263 69.1126 43.6185 65.0006 41.6028 62.1787C39.5872 59.2762 36.604 57.825 32.6534 57.825C29.1865 57.825 26.4855 59.1553 24.5505 61.8159C22.6961 64.4766 21.6883 68.3466 21.527 73.426V111.884H0V41.0145Z" fill="#3B82F6"/>
                    <path d="M512.897 32C512.897 14.3269 527.224 0 544.897 0H560.897C578.57 0 592.897 14.3269 592.897 32C592.897 49.6731 578.57 64 560.897 64H544.897C527.224 64 512.897 49.6731 512.897 32Z" fill="#3B82F6"/>
                    <path d="M575.051 13.6008V49.134H567.116V13.6008H575.051Z" fill="white"/>
                    <path d="M552.213 42.2454H538.435L535.95 49.134H527.753L541.531 13.6008H549.771L563.548 49.134H554.698L552.213 42.2454ZM549.771 35.3567L545.324 22.9746L540.877 35.3567H549.771Z" fill="white"/>
                </svg>
            </div>
            <div>
                <div style="font-weight: bold; font-size: 1.1rem;">Art Director <span style="color: #3B82F6;">STEP 3</span></div>
                <div style="font-size: 0.7rem; color: #888;">v5.9.0 PROFESSIONAL</div>
            </div>
        </div>
    """,
        unsafe_allow_html=True,
    )

    if not PROMPT_AVAILABLE:
        st.warning("prompt.py를 찾지 못했습니다. 기본 프롬프트로 동작합니다.")

    with st.expander("🔐 시스템 설정", expanded=False):
        if "GOOGLE_API_KEY" in st.secrets:
            api_key = str(st.secrets["GOOGLE_API_KEY"]).strip()
            api_source = "secrets"
            st.success("✅ API Key 연결됨 (secrets)")
        else:
            api_key = os.getenv("GOOGLE_API_KEY", "").strip()
            if api_key:
                api_source = "env"
                st.success("✅ API Key 연결됨 (env)")
            else:
                api_key = ""
                api_source = ""
                st.error("❌ API Key가 없습니다. .streamlit/secrets.toml을 설정해주세요.")

        model_options = load_model_options(api_key)
        if "model_option" not in st.session_state or st.session_state["model_option"] not in model_options:
            st.session_state["model_option"] = model_options[0]
        model_option = st.selectbox("모델 선택", model_options, key="model_option")

    st.markdown("---")
    
    # Step 1/2 JSON 입력
    st.markdown('<p class="sidebar-label">📥 Step 1/2 JSON 입력</p>', unsafe_allow_html=True)
    
    step_json_input = st.text_area(
        "Step 1 또는 Step 2 JSON",
        height=100,
        placeholder='Step 1/2 JSON을 붙여넣으세요...',
        key="step_json_input",
        label_visibility="collapsed",
    )
    
    col_parse1, col_parse2 = st.columns(2)
    with col_parse1:
        if st.button("📋 Step 1 파싱", key="parse_step1_btn"):
            parsed, error = parse_json_input(step_json_input)
            if error:
                st.error(error)
            else:
                st.session_state["step1_json_data"] = parsed
                st.success("✅ Step 1 로드됨")
    with col_parse2:
        if st.button("📋 Step 2 파싱", key="parse_step2_btn"):
            parsed, error = parse_json_input(step_json_input)
            if error:
                st.error(error)
            else:
                st.session_state["step2_json_data"] = parsed
                st.success("✅ Step 2 로드됨")
    
    # 상태 표시
    step1_data = st.session_state.get("step1_json_data")
    step2_data = st.session_state.get("step2_json_data")
    
    status_html = ""
    if step1_data:
        status_html += '<div class="step-status step-ok">✅ Step 1 데이터 로드됨</div>'
    else:
        status_html += '<div class="step-status step-warn">⚠️ Step 1 JSON 없음</div>'
    if step2_data:
        status_html += '<div class="step-status step-ok">✅ Step 2 데이터 로드됨</div>'
    else:
        status_html += '<div class="step-status step-warn">⚠️ Step 2 JSON 없음</div>'
    st.markdown(status_html, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown('<p class="sidebar-label">📦 제품 정보</p>', unsafe_allow_html=True)
    
    settings = st.session_state["applied_settings"]

    product_model = st.text_input("모델명", value=settings["product_model"], placeholder="예: LG Styler S5MBC", key="product_model")
    
    col_cat, col_line = st.columns(2)
    with col_cat:
        product_category = st.selectbox(
            "카테고리",
            PRODUCT_CATEGORY_OPTIONS,
            index=PRODUCT_CATEGORY_OPTIONS.index(settings["product_category"]),
            format_func=lambda x: PRODUCT_CATEGORY_LABELS[x],
            key="product_category",
        )
    with col_line:
        product_line = st.selectbox(
            "제품 라인",
            PRODUCT_LINE_OPTIONS,
            index=PRODUCT_LINE_OPTIONS.index(settings["product_line"]),
            format_func=lambda x: PRODUCT_LINE_LABELS[x],
            key="product_line",
        )
    
    st.markdown("**치수 (mm)**")
    col_w, col_h, col_d = st.columns(3)
    with col_w:
        product_width = st.number_input("W", min_value=100, max_value=2000, value=settings["product_width"], key="product_width")
    with col_h:
        product_height = st.number_input("H", min_value=100, max_value=2500, value=settings["product_height"], key="product_height")
    with col_d:
        product_depth = st.number_input("D", min_value=50, max_value=1000, value=settings["product_depth"], key="product_depth")
    
    col_door, col_handle = st.columns(2)
    with col_door:
        product_door_config = st.text_input("도어 구성", value=settings["product_door_config"], key="product_door_config")
    with col_handle:
        product_handle = st.text_input("핸들", value=settings["product_handle"], key="product_handle")
    
    product_color = st.text_input("컬러명", value=settings["product_color"], key="product_color")
    product_url = st.text_input("URL (선택)", value=settings["product_url"], placeholder="https://www.lg.com/...", key="product_url")

    st.markdown("---")
    st.markdown('<p class="sidebar-label">🎯 Room Target</p>', unsafe_allow_html=True)
    
    col_room, col_grid = st.columns(2)
    with col_room:
        room_type = st.selectbox(
            "Room Type",
            ROOM_TYPE_OPTIONS,
            index=ROOM_TYPE_OPTIONS.index(settings["room_type"]),
            key="room_type",
        )
    with col_grid:
        grid_zone = st.selectbox(
            "Grid Zone",
            GRID_ZONE_OPTIONS,
            index=GRID_ZONE_OPTIONS.index(settings["grid_zone"]),
            key="grid_zone",
        )

    st.markdown("---")
    st.markdown('<p class="sidebar-label">⚙️ Step 3 설정</p>', unsafe_allow_html=True)

    hand_policy = st.selectbox(
        "Hand Policy",
        HAND_POLICY_OPTIONS,
        index=HAND_POLICY_OPTIONS.index(settings["hand_policy"]),
        format_func=lambda x: HAND_POLICY_LABELS[x],
        key="hand_policy",
    )
    
    # TV State (TV일 때만 표시)
    if product_category == "TV":
        tv_state = st.selectbox(
            "TV State",
            TV_STATE_OPTIONS,
            index=TV_STATE_OPTIONS.index(settings["tv_state"]),
            format_func=lambda x: TV_STATE_LABELS[x],
            key="tv_state",
        )
    else:
        tv_state = settings["tv_state"]
    
    auto_harmonize = st.checkbox("Auto-Harmonize", value=settings["auto_harmonize"], key="auto_harmonize")
    
    col_logo, col_output = st.columns(2)
    with col_logo:
        logo_mode = st.selectbox(
            "Logo Mode",
            LOGO_MODE_OPTIONS,
            index=LOGO_MODE_OPTIONS.index(settings["logo_mode"]),
            format_func=lambda x: LOGO_MODE_LABELS[x],
            key="logo_mode",
        )
    with col_output:
        output_mode = st.selectbox(
            "Output Mode",
            OUTPUT_MODE_OPTIONS,
            index=OUTPUT_MODE_OPTIONS.index(settings["output_mode"]),
            format_func=lambda x: OUTPUT_MODE_LABELS[x],
            key="output_mode",
        )

    # 설정 업데이트
    new_settings = {
        "project_id": settings.get("project_id", "LG_AD_2026_STEP3_01"),
        "product_model": product_model,
        "product_category": product_category,
        "product_width": product_width,
        "product_height": product_height,
        "product_depth": product_depth,
        "product_door_config": product_door_config,
        "product_handle": product_handle,
        "product_color": product_color,
        "product_line": product_line,
        "product_url": product_url,
        "room_type": room_type,
        "grid_zone": grid_zone,
        "hand_policy": hand_policy,
        "tv_state": tv_state,
        "auto_harmonize": auto_harmonize,
        "logo_mode": logo_mode,
        "output_mode": output_mode,
    }
    st.session_state["applied_settings"] = new_settings

    st.markdown("---")
    st.caption(f"시스템: LG Step3 Schema v5.9.0\n모델: {model_option}")

    if st.button("🗑️ 대화 초기화", type="secondary"):
        for key in ("messages", "model_messages", "chat_session", "step1_json_data", "step2_json_data"):
            st.session_state.pop(key, None)
        st.rerun()

# ─────────────────────────────────────────────────────────────
# Main Content
# ─────────────────────────────────────────────────────────────
st.title(APP_TITLE)
st.caption(APP_CAPTION)

applied_settings = st.session_state["applied_settings"]

# Context Box
st.markdown(
    f"""
    <div class="context-box">
        <strong>현재 컨텍스트</strong><br>
        제품: {applied_settings["product_model"] or "(미입력)"} ({PRODUCT_CATEGORY_LABELS[applied_settings["product_category"]]}) / 
        {applied_settings["product_color"]} / {PRODUCT_LINE_LABELS[applied_settings["product_line"]]}
        <br>
        치수: W{applied_settings["product_width"]} x H{applied_settings["product_height"]} x D{applied_settings["product_depth"]} mm
        <br>
        <span class="context-meta">
        🎯 {applied_settings["room_type"]} / {applied_settings["grid_zone"]} |
        Hand: {applied_settings["hand_policy"]} |
        Logo: {applied_settings["logo_mode"]} |
        Output: {OUTPUT_MODE_LABELS[applied_settings["output_mode"]]}
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

# Chat Messages
if "messages" not in st.session_state:
    st.session_state["messages"] = [{"role": "assistant", "content": SYSTEM_GREETING}]

if "model_messages" not in st.session_state:
    st.session_state["model_messages"] = []

api_key_fingerprint = fingerprint_key(api_key)
if (
    st.session_state.get("active_model") != model_option
    or st.session_state.get("api_key_fingerprint") != api_key_fingerprint
):
    st.session_state["chat_session"] = None
    st.session_state["active_model"] = model_option
    st.session_state["api_key_fingerprint"] = api_key_fingerprint

if st.session_state.get("chat_session") is None and api_key:
    try:
        history = build_chat_history(st.session_state["model_messages"])
        st.session_state["chat_session"] = get_chat_session(api_key, model_option, history)
    except Exception as e:
        st.error(f"모델 연결 실패: {e}")

for msg in st.session_state["messages"]:
    if msg["role"] == "user":
        st.chat_message("user").write(msg["content"])
    else:
        with st.chat_message("assistant"):
            json_data, text_content = parse_response(msg["content"])

            if json_data:
                with st.expander("📦 합성 데이터(JSON)", expanded=False):
                    st.json(json_data)

            if text_content:
                st.markdown(text_content)

# Chat Input
if user_input := st.chat_input("제품 합성 지시사항을 입력하세요..."):
    if not api_key:
        st.error("API 키가 설정되지 않았습니다. .streamlit/secrets.toml을 확인해주세요.")
        st.stop()

    if st.session_state.get("chat_session") is None:
        st.error("채팅 세션이 초기화되지 않았습니다. 새로고침 해주세요.")
        st.stop()

    step1_data = st.session_state.get("step1_json_data")
    step2_data = st.session_state.get("step2_json_data")
    combined_prompt = build_combined_prompt(
        st.session_state["applied_settings"],
        step1_data,
        step2_data,
        user_input,
    )

    st.chat_message("user").write(user_input)
    st.session_state["messages"].append({"role": "user", "content": user_input})
    st.session_state["model_messages"].append({"role": "user", "content": combined_prompt})

    with st.spinner("Art Director가 제품 합성 프롬프트를 생성 중입니다..."):
        try:
            chat = st.session_state["chat_session"]
            response = chat.send_message(combined_prompt)
            full_response = response.text or ""

            with st.chat_message("assistant"):
                json_data, text_content = parse_response(full_response)

                if json_data:
                    with st.expander("📦 합성 데이터(JSON)", expanded=True):
                        st.json(json_data)
                        st.info("✅ 5-SET 프롬프트가 생성되었습니다.")

                if text_content:
                    st.markdown(text_content)

            st.session_state["messages"].append({"role": "assistant", "content": full_response})
            st.session_state["model_messages"].append({"role": "assistant", "content": full_response})
        except Exception as e:
            st.error(f"생성 중 오류 발생: {e}")
