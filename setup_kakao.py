"""
카카오톡 OAuth 초기 인증 헬퍼 스크립트 (1회 실행용)
카카오 개발자 앱의 REST API 키를 입력받아 브라우저 인증을 거쳐
Refresh Token을 자동 발급하고, 테스트 메시지까지 전송합니다.
"""

import os
import sys
import json
import webbrowser
import urllib.request
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

# Windows 콘솔 인코딩 대응
if sys.platform == "win32" and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

PORT = 5000
REDIRECT_URI = f"http://localhost:{PORT}/callback"
received_auth_code = None


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # 콘솔 로그 숨기기
        return

    def do_GET(self):
        global received_auth_code
        parsed_url = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed_url.query)

        if "code" in params:
            received_auth_code = params["code"][0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html = """
            <html>
            <head><title>인증 성공</title></head>
            <body style="font-family: sans-serif; text-align: center; padding-top: 50px;">
                <h1 style="color: #2e7d32;">✅ 카카오 인증이 성공적으로 완료되었습니다!</h1>
                <p>이 브라우저 창을 닫고 실행 중인 터미널(콘솔) 창으로 돌아가세요.</p>
            </body>
            </html>
            """
            self.wfile.write(html.encode("utf-8"))
        else:
            self.send_response(400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            error_desc = params.get("error_description", ["알 수 없는 오류"])[0]
            html = f"""
            <html>
            <body style="font-family: sans-serif; text-align: center; padding-top: 50px;">
                <h1 style="color: #c62828;">❌ 인증에 실패했습니다</h1>
                <p>{error_desc}</p>
            </body>
            </html>
            """
            self.wfile.write(html.encode("utf-8"))


def exchange_code_for_tokens(client_id: str, code: str, client_secret: str = None) -> dict:
    url = "https://kauth.kakao.com/oauth/token"
    data = {
        "grant_type": "authorization_code",
        "client_id": client_id,
        "redirect_uri": REDIRECT_URI,
        "code": code,
    }
    if client_secret:
        data["client_secret"] = client_secret

    encoded = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded,
        headers={"Content-Type": "application/x-www-form-urlencoded;charset=utf-8"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_test_message(access_token: str) -> bool:
    url = "https://kapi.kakao.com/v2/api/talk/memo/default/send"
    template_object = {
        "object_type": "text",
        "text": (
            "🎉 [카카오 날씨 알람 연동 성공]\n\n"
            "카카오톡 '나에게 보내기' 연동이 정상적으로 완료되었습니다!\n"
            "매일 아침 07:30에 성북구 안암동 5가 날씨 브리핑이 이곳으로 자동 발송됩니다. ☀️"
        ),
        "link": {
            "web_url": "https://m.weather.naver.com",
            "mobile_web_url": "https://m.weather.naver.com"
        },
        "button_title": "날씨 바로가기"
    }
    data = urllib.parse.urlencode({"template_object": json.dumps(template_object, ensure_ascii=False)}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/x-www-form-urlencoded;charset=utf-8",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        return res.get("result_code") == 0


def main():
    global received_auth_code
    print("=" * 65)
    print("🤖 카카오톡 날씨 알림봇 연동 설정 가이드")
    print("=" * 65)
    print("\n[사전 준비: 카카오 개발자 사이트 설정 (1~2분 소요)]")
    print("1. https://developers.kakao.com 로그인 후 [내 애플리케이션] -> [애플리케이션 추가하기]")
    print("2. [앱 설정] -> [앱 키]에서 'REST API 키'를 복사해둡니다.")
    print("3. [제품 설정] -> [카카오 로그인]에서:")
    print("   - '활성화 설정' 상태를 ON으로 켭니다.")
    print(f"   - 'Redirect URI'에 아래 주소를 등록합니다:")
    print(f"     👉 {REDIRECT_URI}")
    print("4. [제품 설정] -> [카카오 로그인] -> [동의항목]에서:")
    print("   - '카카오톡 메시지 전송 (talk_message)'을 [이용 중 동의] 또는 [필수 동의]로 설정합니다.\n")
    print("-" * 65)

    client_id = input("👉 카카오 앱의 'REST API 키'를 입력하세요: ").strip()
    if not client_id:
        print("❌ REST API 키가 입력되지 않았습니다. 종료합니다.")
        return

    # 로컬 웹서버 실행 및 카카오 로그인 브라우저 열기
    authorize_url = (
        f"https://kauth.kakao.com/oauth/authorize"
        f"?client_id={client_id}"
        f"&redirect_uri={urllib.parse.quote(REDIRECT_URI)}"
        f"&response_type=code"
        f"&scope=talk_message"
    )

    print(f"\n🌐 브라우저를 열어 카카오 로그인을 진행합니다...")
    print(f"만약 브라우저가 자동으로 열리지 않으면 아래 링크를 직접 브라우저에 붙여넣으세요:\n{authorize_url}\n")
    
    server = None
    try:
        server = HTTPServer(("localhost", PORT), OAuthCallbackHandler)
        webbrowser.open(authorize_url)
        print("⏳ 브라우저에서 카카오 로그인 및 동의를 완료할 때까지 대기 중입니다...")
        while received_auth_code is None:
            server.handle_request()
    except Exception as e:
        print(f"⚠️ 로컬 서버 시작 중 오류 발생 ({e}). 수동 입력으로 전환합니다.")
        code_input = input("👉 로그인 후 브라우저 주소창의 '?code=' 뒷부분 코드를 복사해서 붙여넣으세요: ").strip()
        received_auth_code = code_input
    finally:
        if server:
            server.server_close()

    if not received_auth_code:
        print("❌ 인증 코드를 받지 못했습니다.")
        return

    print("\n[토큰 교환 중...]")
    try:
        tokens = exchange_code_for_tokens(client_id, received_auth_code)
        access_token = tokens["access_token"]
        refresh_token = tokens["refresh_token"]
        print("✅ 인증 토큰 발급에 성공했습니다!")
    except Exception as e:
        print(f"❌ 토큰 발급 실패: {e}")
        return

    # 테스트 메시지 전송
    print("\n📲 내 카카오톡으로 테스트 메시지를 발송합니다...")
    try:
        if send_test_message(access_token):
            print("🎉 [성공] 방금 본인 카카오톡으로 테스트 알림이 도착했습니다! 확인해 보세요.")
        else:
            print("⚠️ 메시지 전송 응답 코드가 0이 아닙니다.")
    except Exception as e:
        print(f"❌ 테스트 메시지 전송 실패: {e}")
        print("💡 카카오 개발자 센터에서 '카카오톡 메시지 전송' 동의항목이 켜져 있는지 확인해주세요.")
        return

    # 로컬 .env 저장
    env_content = (
        f"# Kakao Weather Bot Configuration\n"
        f"KAKAO_CLIENT_ID={client_id}\n"
        f"KAKAO_REFRESH_TOKEN={refresh_token}\n"
        f"LOCATION_NAME=서울 성북구 안암동 5가\n"
        f"LATITUDE=37.58685\n"
        f"LONGITUDE=127.02755\n"
    )
    env_path = Path(__file__).resolve().parent / ".env"
    with open(env_path, "w", encoding="utf-8") as f:
        f.write(env_content)
    print(f"\n💾 로컬 설정 파일이 저장되었습니다: {env_path}")

    # GitHub Actions 설정 안내
    print("\n" + "=" * 65)
    print("🚀 이제 GitHub Actions(매일 아침 07:30 자동 실행)에 등록할 차례입니다!")
    print("=" * 65)
    print("GitHub 저장소의 [Settings] -> [Secrets and variables] -> [Actions] -> [New repository secret]에 아래 2개를 등록하세요:\n")
    print(f"1) Name: KAKAO_CLIENT_ID")
    print(f"   Value: {client_id}\n")
    print(f"2) Name: KAKAO_REFRESH_TOKEN")
    print(f"   Value: {refresh_token}\n")
    print("=" * 65)


if __name__ == "__main__":
    main()
