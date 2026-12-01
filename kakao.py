"""
카카오톡 OAuth 토큰 갱신 및 '나에게 보내기' 메시지 발송 모듈
외부 라이브러리 없이 Python 표준 라이브러리(urllib)만으로 동작합니다.
"""

import json
import urllib.request
import urllib.parse
from typing import Dict, Any, Optional, Tuple


def refresh_kakao_token(
    client_id: str,
    refresh_token: str,
    client_secret: Optional[str] = None
) -> Tuple[str, Optional[str]]:
    """
    리프레시 토큰을 사용하여 새로운 액세스 토큰(Access Token)을 발급받습니다.
    리프레시 토큰의 유효기간이 1개월 미만으로 남았을 경우 새로운 리프레시 토큰도 함께 반환됩니다.

    Returns:
        (new_access_token, new_refresh_token_or_None)
    """
    url = "https://kauth.kakao.com/oauth/token"
    data = {
        "grant_type": "refresh_token",
        "client_id": client_id,
        "refresh_token": refresh_token,
    }
    if client_secret:
        data["client_secret"] = client_secret

    encoded_data = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded_data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded;charset=utf-8",
            "User-Agent": "WeatherBriefingBot/1.0",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
            access_token = resp_data.get("access_token")
            new_refresh_token = resp_data.get("refresh_token")  # 갱신되었을 때만 포함됨
            if not access_token:
                raise ValueError(f"액세스 토큰 발급 실패: 응답에 access_token이 없습니다. ({resp_data})")
            return access_token, new_refresh_token
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        raise RuntimeError(
            f"카카오 토큰 갱신 HTTP 에러 ({e.code}): {error_body}\n"
            f"리프레시 토큰이 만료되었거나 Client ID가 올바른지 확인해주세요."
        ) from e


def send_message_to_me(
    access_token: str,
    text: str,
    link_url: str = "https://m.weather.naver.com",
    button_title: str = "날씨 상세 보기"
) -> bool:
    """
    카카오톡 '나에게 보내기(메모)' API를 호출하여 메시지를 전송합니다.

    Args:
        access_token: 카카오 액세스 토큰
        text: 전송할 텍스트 내용
        link_url: 하단 버튼 클릭 시 이동할 URL (기본값: 네이버 모바일 날씨)
        button_title: 버튼 제목

    Returns:
        성공 시 True
    """
    url = "https://kapi.kakao.com/v2/api/talk/memo/default/send"
    
    template_object = {
        "object_type": "text",
        "text": text,
        "link": {
            "web_url": link_url,
            "mobile_web_url": link_url
        },
        "button_title": button_title
    }

    data = {
        "template_object": json.dumps(template_object, ensure_ascii=False)
    }

    encoded_data = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded_data,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/x-www-form-urlencoded;charset=utf-8",
            "User-Agent": "WeatherBriefingBot/1.0",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            if result.get("result_code") == 0:
                return True
            else:
                print(f"[전송 실패] 응답: {result}")
                return False
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        raise RuntimeError(
            f"카카오톡 메시지 전송 실패 ({e.code}): {error_body}\n"
            f"카카오 개발자 콘솔에서 '카카오 로그인 > 동의항목 > 카카오톡 메시지 전송(talk_message)' 권한이 활성화되어 있는지 확인해주세요."
        ) from e
