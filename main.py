"""
카카오톡 날씨 브리핑 메인 실행 파이프라인
로컬 실행 및 GitHub Actions 자동 실행을 모두 지원합니다.
"""

import os
import sys
from pathlib import Path
from weather import generate_briefing
from kakao import refresh_kakao_token, send_message_to_me

# Windows 콘솔 인코딩 대응
if sys.platform == "win32" and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def load_env_file():
    """로컬 실행 시 .env 파일이 존재하면 환경 변수로 로드합니다."""
    env_path = Path(__file__).resolve().parent / ".env"
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'").strip('"')
                if k not in os.environ:
                    os.environ[k] = v


def main():
    load_env_file()

    client_id = os.environ.get("KAKAO_CLIENT_ID")
    refresh_token = os.environ.get("KAKAO_REFRESH_TOKEN")
    client_secret = os.environ.get("KAKAO_CLIENT_SECRET") or None

    location_name = os.environ.get("LOCATION_NAME", "서울 성북구 안암동 5가")
    latitude = float(os.environ.get("LATITUDE", "37.58685"))
    longitude = float(os.environ.get("LONGITUDE", "127.02755"))

    print("=" * 60)
    print("🌤️ 오늘의 카카오톡 아침 날씨 브리핑 발송 시작")
    print(f"📍 위치: {location_name} (위도: {latitude}, 경도: {longitude})")
    print("=" * 60)

    if not client_id or not refresh_token:
        print("\n❌ [오류] KAKAO_CLIENT_ID 또는 KAKAO_REFRESH_TOKEN이 설정되지 않았습니다.")
        print("💡 로컬에서 실행 중이라면 먼저 `python setup_kakao.py`를 실행하여 인증을 완료하세요.")
        print("💡 GitHub Actions에서 실행 중이라면 저장소 Settings > Secrets and variables > Actions에 등록하세요.")
        sys.exit(1)

    # 1. 날씨 브리핑 텍스트 생성
    print("\n[1/3] 📡 실시간 날씨 및 미세먼지 데이터 수집 중...")
    briefing_text = generate_briefing(
        lat=latitude,
        lon=longitude,
        location_name=location_name
    )
    print("\n--- 생성된 브리핑 내용 ---")
    print(briefing_text)
    print("---------------------------\n")

    # 2. 카카오톡 토큰 갱신
    print("[2/3] 🔑 카카오 OAuth 액세스 토큰 갱신 중...")
    try:
        access_token, new_refresh_token = refresh_kakao_token(
            client_id=client_id,
            refresh_token=refresh_token,
            client_secret=client_secret
        )
        print("✅ 액세스 토큰 발급 성공!")
    except Exception as e:
        print(f"❌ 토큰 갱신 실패: {e}")
        sys.exit(1)

    # 3. 카카오톡 나에게 보내기 전송
    print("[3/3] 📲 카카오톡 '나에게 보내기' 메시지 발송 중...")
    try:
        success = send_message_to_me(
            access_token=access_token,
            text=briefing_text,
            link_url="https://m.weather.naver.com",
            button_title="날씨 상세보기"
        )
        if success:
            print("🎉 [성공] 카카오톡으로 날씨 브리핑 메시지가 정상 발송되었습니다!")
        else:
            print("⚠️ 카카오톡 메시지 전송이 완료되지 않았습니다.")
            sys.exit(1)
    except Exception as e:
        print(f"❌ 메시지 전송 중 오류 발생: {e}")
        sys.exit(1)

    # 만약 리프레시 토큰이 갱신되었다면 안내 메시지 추가 발송
    if new_refresh_token:
        print(f"\n📢 [안내] 카카오 리프레시 토큰이 새롭게 갱신되었습니다!")
        notice = (
            "[카카오톡 알림봇 자동 갱신 안내]\n\n"
            "기존 리프레시 토큰의 만료 기간(30일 미만)이 임박하여 새로운 토큰이 발급되었습니다.\n"
            "GitHub Secrets의 KAKAO_REFRESH_TOKEN 값을 새 토큰으로 업데이트해 주시면 안정적으로 계속 수신됩니다."
        )
        try:
            send_message_to_me(access_token=access_token, text=notice)
        except Exception:
            pass


if __name__ == "__main__":
    main()
