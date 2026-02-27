"""YouTube 영상 자막(transcript) 추출 모듈"""

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    NoTranscriptFound,
    TranscriptsDisabled,
    NoTranscriptAvailable,
)


def get_transcript(video_id: str, languages: list[str] | None = None) -> dict:
    """영상의 자막을 추출합니다.

    Returns:
        {"text": 전체 자막 텍스트, "language": 언어코드, "segments": 원본 세그먼트}
        자막이 없으면 {"text": "", "language": "", "segments": [], "error": 에러메시지}
    """
    if languages is None:
        languages = ["ko", "en", "ja"]

    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        # 우선순위에 따라 수동 자막 시도
        transcript = None
        for lang in languages:
            try:
                transcript = transcript_list.find_manually_created_transcript([lang])
                break
            except NoTranscriptFound:
                continue

        # 수동 자막이 없으면 자동 생성 자막 시도
        if transcript is None:
            for lang in languages:
                try:
                    transcript = transcript_list.find_generated_transcript([lang])
                    break
                except NoTranscriptFound:
                    continue

        if transcript is None:
            return {
                "text": "",
                "language": "",
                "segments": [],
                "error": "지원하는 언어의 자막을 찾을 수 없습니다",
            }

        segments = transcript.fetch()
        # segments는 FetchedTranscript 객체 — 순회하며 딕셔너리로 변환
        segment_list = [
            {"text": s.text, "start": s.start, "duration": s.duration}
            for s in segments
        ]
        full_text = " ".join(s["text"] for s in segment_list)

        return {
            "text": full_text,
            "language": transcript.language_code,
            "segments": segment_list,
        }

    except TranscriptsDisabled:
        return {
            "text": "",
            "language": "",
            "segments": [],
            "error": "이 영상은 자막이 비활성화되어 있습니다",
        }
    except NoTranscriptAvailable:
        return {
            "text": "",
            "language": "",
            "segments": [],
            "error": "사용 가능한 자막이 없습니다",
        }
    except Exception as e:
        return {
            "text": "",
            "language": "",
            "segments": [],
            "error": f"자막 추출 실패: {e}",
        }
