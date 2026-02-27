"""YouTube 채널 영상 분석기 - 에이전트용 함수 API

사용법:
    from analyzer import analyze_channel

    results = analyze_channel(
        channel="@채널핸들",
        keyword="파이썬",
        youtube_api_key="...",
        openai_api_key="...",  # 요약 필요 시
    )
"""

from youtube_client import (
    build_youtube_client,
    get_channel_id,
    get_channel_info,
    fetch_all_videos,
    search_videos,
)
from transcript import get_transcript
from summarizer import create_openai_client, summarize_transcript


def analyze_channel(
    channel: str,
    keyword: str,
    youtube_api_key: str,
    openai_api_key: str | None = None,
    top: int = 5,
    max_videos: int = 500,
    summarize: bool = True,
    model: str = "gpt-4o-mini",
    languages: list[str] | None = None,
) -> dict:
    """YouTube 채널에서 키워드 관련 영상을 찾아 자막을 추출하고 요약합니다.

    Args:
        channel: 채널 식별자 (@핸들, 채널ID, 또는 URL)
        keyword: 검색 키워드
        youtube_api_key: YouTube Data API v3 키
        openai_api_key: OpenAI API 키 (summarize=True일 때 필수)
        top: 분석할 최대 영상 수
        max_videos: 채널에서 가져올 최대 영상 수
        summarize: LLM 요약 수행 여부
        model: OpenAI 모델명
        languages: 자막 우선 언어 목록

    Returns:
        {
            "channel": {"title", "id", "subscriber_count", "video_count"},
            "keyword": str,
            "total_matched": int,
            "videos": [
                {
                    "video_id": str,
                    "title": str,
                    "url": str,
                    "published_at": str,
                    "transcript_language": str,
                    "transcript_text": str,
                    "summary": str,       # summarize=True일 때
                    "error": str | None,
                }
            ]
        }
    """
    if languages is None:
        languages = ["ko", "en", "ja"]

    if summarize and not openai_api_key:
        raise ValueError("summarize=True이면 openai_api_key가 필요합니다.")

    # 1. YouTube 클라이언트 & 채널 정보
    youtube = build_youtube_client(youtube_api_key)
    channel_id = get_channel_id(youtube, channel)
    info = get_channel_info(youtube, channel_id)

    # 2. 영상 목록 수집 & 키워드 검색
    all_videos = fetch_all_videos(youtube, info["uploads_playlist"], max_videos)
    matched = search_videos(all_videos, keyword)
    target = matched[:top]

    # 3. 자막 추출 & 요약
    openai_client = create_openai_client(openai_api_key) if summarize else None
    analyzed = []

    for video in target:
        tr = get_transcript(video["video_id"], languages)
        entry = {
            "video_id": video["video_id"],
            "title": video["title"],
            "url": f"https://youtu.be/{video['video_id']}",
            "published_at": video["published_at"],
            "transcript_language": tr.get("language", ""),
            "transcript_text": tr["text"],
            "summary": "",
            "error": tr.get("error"),
        }

        if tr["text"] and summarize:
            entry["summary"] = summarize_transcript(
                openai_client, video["title"], tr["text"], model
            )

        analyzed.append(entry)

    return {
        "channel": {
            "title": info["title"],
            "id": info["id"],
            "subscriber_count": info["subscriber_count"],
            "video_count": info["video_count"],
        },
        "keyword": keyword,
        "total_matched": len(matched),
        "videos": analyzed,
    }
