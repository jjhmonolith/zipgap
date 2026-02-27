"""YouTube Data API v3 클라이언트 - 채널 영상 목록 조회 및 검색"""

import re
from googleapiclient.discovery import build


def get_channel_id(youtube, channel_input: str) -> str:
    """채널 URL, 핸들(@), 또는 채널 ID에서 채널 ID를 추출합니다."""
    # 이미 채널 ID 형식인 경우 (UC로 시작하는 24자)
    if re.match(r"^UC[\w-]{22}$", channel_input):
        return channel_input

    # @핸들 형식
    handle = None
    if channel_input.startswith("@"):
        handle = channel_input
    else:
        # URL에서 핸들 추출
        match = re.search(r"youtube\.com/(@[\w.-]+)", channel_input)
        if match:
            handle = match.group(1)

    if handle:
        resp = youtube.search().list(
            part="snippet", q=handle, type="channel", maxResults=1
        ).execute()
        items = resp.get("items", [])
        if items:
            return items[0]["snippet"]["channelId"]
        raise ValueError(f"채널을 찾을 수 없습니다: {handle}")

    # /channel/UCXXXX 형식 URL
    match = re.search(r"youtube\.com/channel/(UC[\w-]{22})", channel_input)
    if match:
        return match.group(1)

    raise ValueError(
        f"유효하지 않은 채널 입력입니다: {channel_input}\n"
        "채널 ID(UC...), @핸들, 또는 채널 URL을 입력해주세요."
    )


def build_youtube_client(api_key: str):
    """YouTube API 클라이언트를 생성합니다."""
    return build("youtube", "v3", developerKey=api_key)


def get_channel_info(youtube, channel_id: str) -> dict:
    """채널 기본 정보를 조회합니다."""
    resp = youtube.channels().list(
        part="snippet,statistics,contentDetails", id=channel_id
    ).execute()
    items = resp.get("items", [])
    if not items:
        raise ValueError(f"채널을 찾을 수 없습니다: {channel_id}")
    ch = items[0]
    return {
        "id": channel_id,
        "title": ch["snippet"]["title"],
        "description": ch["snippet"].get("description", ""),
        "video_count": int(ch["statistics"].get("videoCount", 0)),
        "subscriber_count": int(ch["statistics"].get("subscriberCount", 0)),
        "uploads_playlist": ch["contentDetails"]["relatedPlaylists"]["uploads"],
    }


def fetch_all_videos(youtube, uploads_playlist_id: str, max_results: int = 500) -> list[dict]:
    """업로드 재생목록에서 영상 목록을 가져옵니다."""
    videos = []
    next_page = None

    while len(videos) < max_results:
        page_size = min(50, max_results - len(videos))
        resp = youtube.playlistItems().list(
            part="snippet",
            playlistId=uploads_playlist_id,
            maxResults=page_size,
            pageToken=next_page,
        ).execute()

        for item in resp.get("items", []):
            snippet = item["snippet"]
            videos.append({
                "video_id": snippet["resourceId"]["videoId"],
                "title": snippet["title"],
                "description": snippet.get("description", ""),
                "published_at": snippet["publishedAt"],
                "thumbnail": snippet.get("thumbnails", {}).get("medium", {}).get("url", ""),
            })

        next_page = resp.get("nextPageToken")
        if not next_page:
            break

    return videos


def search_videos(videos: list[dict], keyword: str) -> list[dict]:
    """키워드로 영상 목록을 필터링합니다 (제목 + 설명 기반)."""
    keyword_lower = keyword.lower()
    results = []
    for v in videos:
        text = f"{v['title']} {v['description']}".lower()
        if keyword_lower in text:
            results.append(v)
    return results
