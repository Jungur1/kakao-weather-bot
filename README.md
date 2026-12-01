# 🌤️ 카카오톡 매일 아침 날씨 브리핑 알람봇

매일 아침 **07:30(KST)**에 실시간 날씨, 최저/최고 기온, 강수확률 및 우산 필요 여부, 미세먼지 수치, 맞춤형 옷차림 팁을 **카카오톡 '나에게 보내기'**로 자동 전송하는 스마트 알람 시스템입니다.

**GitHub Actions 클라우드 스케줄러**를 활용하므로 컴퓨터나 스마트폰이 꺼져 있어도 평생 무료로 매일 아침 자동으로 실행됩니다.

---

## 📋 브리핑 메시지 미리보기

```
[☀️ 오늘의 아침 날씨 브리핑]
📅 2026년 11월 02일 월요일
📍 기준: 서울 성북구 안암동 5가

🌡️ 기온 & 체감
• 현재 기온: 8.3°C (체감 7.3°C)
• 오늘 기온: 최저 5.5°C / 최고 9.4°C
• 습도: 95%

🌧️ 하늘 & 강수
• 오늘 날씨: 보통 이슬비
• ☔ 강수확률 100%! 비 소식이 있으니 우산을 꼭 챙기세요.

🌫️ 미세먼지 현황
• 미세먼지(PM10): 29.4㎍/㎥ (좋음 🔵)
• 초미세먼지(PM2.5): 25.7㎍/㎥ (보통 🟢)

💡 오늘의 옷차림 팁
• 울 코트, 히트텍, 가죽 자켓, 두꺼운 니트 차림을 추천합니다.

오늘도 활기차고 기분 좋은 하루 보내세요! 💪
```

---

## 🚀 빠른 시작 가이드 (3분 완성)

### 1단계: 카카오 개발자 센터 설정 (1~2분)
1. **[카카오 개발자 사이트](https://developers.kakao.com/)** 에 로그인합니다.
2. 상단 메뉴의 **[내 애플리케이션]** -> **[애플리케이션 추가하기]** 클릭
   - 앱 이름(예: `날씨브리핑`), 사업자명(예: `개인`) 입력 후 저장
3. 생성된 앱의 **[앱 키]** 메뉴에서 **`REST API 키`**를 복사해둡니다.
4. 왼쪽 메뉴 **[카카오 로그인]** 클릭:
   - **활성화 설정**: `ON`으로 변경
   - 아래 **Redirect URI 등록** 버튼 클릭 -> `http://localhost:5000/callback` 입력 후 저장
5. 왼쪽 메뉴 **[카카오 로그인]** -> **[동의항목]** 클릭:
   - **카카오톡 메시지 전송 (talk_message)** 항목의 `설정` 클릭 -> **[이용 중 동의]** 또는 **[필수 동의]** 체크 후 저장

---

### 2단계: 로컬 1회성 인증 도우미 실행
터미널(PowerShell 또는 명령 프롬프트)에서 해당 폴더로 이동한 뒤 인증 스크립트를 실행합니다:

```bash
git clone https://github.com/Jungur1/kakao-weather-bot.git
cd kakao-weather-bot
python -m pip install -r requirements.txt
python setup_kakao.py
```

1. 콘솔에 안내가 나오면 방금 복사한 **`REST API 키`**를 붙여넣고 Enter를 누릅니다.
2. 자동으로 인터넷 브라우저가 열리며 카카오 로그인 및 메시지 전송 동의 창이 뜹니다.
3. **[동의하고 계속하기]**를 누르면 끝!
4. 스크립트가 자동으로 토큰을 발급받아 내 카카오톡으로 **🎉 [카카오 날씨 알람 연동 성공]** 테스트 메시지를 즉시 보냅니다.

---

### 3단계: 로컬에서 전체 브리핑 테스트
`.env` 파일이 자동으로 생성되었으므로, 바로 메인 스크립트를 실행해 봅니다:

```bash
python main.py
```
👉 내 카카오톡으로 오늘의 정식 날씨 브리핑이 전송되는 것을 확인합니다.

---

### 4단계: GitHub 저장소에 올리고 매일 아침 자동 실행 설정 (클라우드)

1. [GitHub](https://github.com)에 로그인 후 새로운 저장소(New repository)를 만듭니다 (Private 저장소 권장).
2. 로컬 프로젝트를 GitHub 저장소로 푸시합니다:
   ```bash
   cd kakao-weather-bot
   git init
   git add .
   git commit -m "feat: KakaoTalk daily morning weather bot"
   git branch -M main
   git remote add origin https://github.com/<본인아이디>/<저장소이름>.git
   git push -u origin main
   ```
   *(주의: `.gitignore`가 설정되어 있으므로 본인의 개인 토큰이 들어있는 `.env` 파일은 GitHub에 올라가지 않습니다)*

3. GitHub 저장소 페이지의 **[Settings]** -> 왼쪽 **[Secrets and variables]** -> **[Actions]** 로 이동합니다.
4. **[New repository secret]** 버튼을 클릭하여 아래 2가지 Secret을 등록합니다:

| Name | Secret Value | 설명 |
| :--- | :--- | :--- |
| `KAKAO_CLIENT_ID` | `REST API 키` | 카카오 앱의 REST API 키 |
| `KAKAO_REFRESH_TOKEN` | `리프레시 토큰` | `setup_kakao.py` 실행 시 콘솔에 출력된 값 |

*(선택사항) 지역 변경을 원할 경우 `LOCATION_NAME`, `LATITUDE`, `LONGITUDE` Secret을 추가 등록할 수 있습니다. 등록하지 않으면 기본값인 `서울 성북구 안암동 5가`로 작동합니다.*

---

### 5단계: GitHub Actions 동작 확인
1. 저장소 상단의 **[Actions]** 탭으로 이동합니다.
2. 왼쪽 목록에서 **`Daily Morning Weather Briefing`** 워크플로우를 클릭합니다.
3. 우측 상단의 **[Run workflow]** 버튼을 누르면 즉시 수동으로 실행 테스트를 할 수 있습니다.
4. 이제 매일 아침 **07:30(KST)**마다 GitHub Actions가 자동으로 실행되어 카카오톡으로 기상 브리핑을 보내줍니다!
