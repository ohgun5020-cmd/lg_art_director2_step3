# LG Art Director System STEP 3 v5.9.0

제품 합성 프롬프트 생성 시스템

## 구조

```
lg_art_director_step3_v5.9.0/
├── app.py                 # Streamlit 메인 앱
├── prompt.py              # 시스템 프롬프트 로더
├── prompts/               # 시스템 프롬프트 모듈
│   ├── INDEX_STEP3.md     # 로드 순서 정의
│   ├── 00_step3_compose_rules.md       # 보안 + 4중 잠금 (STEP3-CORE)
│   ├── 10_step3_output_templates.md    # 출력 템플릿 (STEP3-OUTPUT)
│   └── 20_step3_userflow_qa_advanced.md # QA + 고급 기능 (STEP3-QA)
├── schemas/
│   └── LG_Step3_Input_Schema_v1_1.json # JSON 스키마
├── .streamlit/
│   └── secrets.toml       # API 키 설정
├── requirements.txt       # 의존성
├── check.py              # API 테스트 스크립트
└── .gitignore
```

## 설치 및 실행

```bash
# 의존성 설치
pip install -r requirements.txt

# 실행
streamlit run app.py
```

## API Key 설정

`.streamlit/secrets.toml` 파일에 API 키를 설정하세요:

```toml
GOOGLE_API_KEY = "your-api-key-here"
```

## 사용법

### 1. Step 1/2 JSON 입력
- Step 1, Step 2에서 생성된 JSON을 각각 파싱
- 파싱된 값이 자동으로 설정에 반영됨

### 2. 제품 정보 입력
- **모델명**: LG Styler S5MBC 등
- **카테고리**: TV, 냉장고, 세탁기, 스타일러 등
- **치수**: W x H x D (mm)
- **도어/핸들**: 구성 정보
- **컬러**: 공식 컬러명
- **제품 라인**: Objet / Signature / Standard
- **URL**: LG 공식 URL (선택)

### 3. Room Target
- **Room Type**: 제품 배치 공간
- **Grid Zone**: 3x3 그리드 위치 (A1-C3)

### 4. Step 3 설정
- **Hand Policy**: OFF / SAFE / ON
- **TV State**: OFF / AMBIENT / CONTENT (TV일 때만)
- **Auto-Harmonize**: ON / OFF
- **Logo Mode**: AUTO / OFF / ON
- **Output Mode**: Standard / 3-Pass / A/B Test

### 5. 출력
- 5-SET 합성 프롬프트
  - SET 01 [LIFESTYLE 1-A] - Interaction
  - SET 02 [HERO 2-A] - Context
  - SET 03 [LIFESTYLE 1-B] - Adjacent
  - SET 04 [HERO 2-B] - Detail
  - SET 05 [HERO 2-C] - Alternative Angle

## 데이터 플로우

```
Step 1 JSON (인물/캐스팅)
    ↓
Step 2 JSON (인테리어/배경)
    ↓
Step 3 (제품 합성)
├── Triple Conflict Check
│   ├── SPACE: 공간 적합성
│   ├── COLOR: 색상 조화 (ΔE)
│   └── SCALE: 크기 적합성
├── QUAD LOCK (4중 일관성)
└── 5-SET 프롬프트 출력
```

## 버전업 방법

`prompts/` 폴더의 md 파일만 교체하면 자동 반영됨
