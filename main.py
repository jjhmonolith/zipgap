#!/usr/bin/env python3
"""YouTube 채널 영상 분석기 - 관련 영상을 찾아 내용을 요약합니다."""

import argparse
import json
import os
import sys

from dotenv import load_dotenv

from youtube_client import (
    build_youtube_client,
    get_channel_id,
    get_channel_info,
    fetch_all_videos,
    search_videos,
)
from transcript import get_transcript
from summarizer import create_openai_client, summarize_transcript


def print_header(text: str):
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}\n")


def print_video_list(videos: list[dict]):
    for i, v in enumerate(videos, 1):
        print(f"  [{i:3d}] {v['title']}")
        print(f"        https://youtu.be/{v['video_id']}")
        print(f"        게시일: {v['published_at'][:10]}")
        print()


def save_results(results: list[dict], output_path: str):
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n결과가 저장되었습니다: {output_path}")


def main():
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="YouTube 채널 영상 분석기 - 관련 영상을 찾아 내용을 요약합니다.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
사용 예시:
  # 채널의 모든 영상에서 키워드 검색 후 요약
  python main.py --channel @채널핸들 --keyword "파이썬"

  # 채널 ID로 검색, 상위 5개만 요약
  python main.py --channel UCxxxx --keyword "딥러닝" --top 5

  # 검색만 하고 요약 없이 목록만 출력
  python main.py --channel @채널핸들 --keyword "AI" --no-summary

  # 결과를 JSON 파일로 저장
  python main.py --channel @채널핸들 --keyword "AI" --output results.json
""",
    )
    parser.add_argument(
        "--channel", required=True,
        help="YouTube 채널 (@핸들, 채널ID, 또는 채널 URL)",
    )
    parser.add_argument(
        "--keyword", required=True,
        help="검색할 키워드",
    )
    parser.add_argument(
        "--top", type=int, default=5,
        help="요약할 최대 영상 수 (기본값: 5)",
    )
    parser.add_argument(
        "--max-videos", type=int, default=500,
        help="채널에서 가져올 최대 영상 수 (기본값: 500)",
    )
    parser.add_argument(
        "--no-summary", action="store_true",
        help="LLM 요약 없이 검색 결과만 출력",
    )
    parser.add_argument(
        "--output", type=str, default=None,
        help="결과를 JSON 파일로 저장 (예: output/results.json)",
    )
    parser.add_argument(
        "--model", type=str, default="gpt-4o-mini",
        help="OpenAI 모델 (기본값: gpt-4o-mini)",
    )
    parser.add_argument(
        "--lang", type=str, default="ko,en,ja",
        help="자막 우선 언어 (콤마 구분, 기본값: ko,en,ja)",
    )

    args = parser.parse_args()

    # API 키 확인
    yt_api_key = os.getenv("YOUTUBE_API_KEY")
    if not yt_api_key:
        print("오류: YOUTUBE_API_KEY 환경변수를 설정해주세요.")
        print("  export YOUTUBE_API_KEY=your_key  또는  .env 파일에 추가")
        sys.exit(1)

    need_summary = not args.no_summary
    if need_summary:
        openai_api_key = os.getenv("OPENAI_API_KEY")
        if not openai_api_key:
            print("오류: OPENAI_API_KEY 환경변수를 설정해주세요.")
            print("  --no-summary 옵션으로 요약 없이 사용할 수도 있습니다.")
            sys.exit(1)

    # 1. YouTube 클라이언트 초기화
    youtube = build_youtube_client(yt_api_key)

    # 2. 채널 정보 조회
    print_header("채널 정보 조회")
    try:
        channel_id = get_channel_id(youtube, args.channel)
        channel_info = get_channel_info(youtube, channel_id)
    except Exception as e:
        print(f"오류: {e}")
        sys.exit(1)

    print(f"  채널명: {channel_info['title']}")
    print(f"  구독자: {channel_info['subscriber_count']:,}명")
    print(f"  총 영상: {channel_info['video_count']:,}개")

    # 3. 영상 목록 가져오기
    print_header("영상 목록 수집")
    print(f"  최대 {args.max_videos}개 영상을 가져오는 중...")
    videos = fetch_all_videos(youtube, channel_info["uploads_playlist"], args.max_videos)
    print(f"  총 {len(videos)}개 영상을 가져왔습니다.")

    # 4. 키워드 검색
    print_header(f"키워드 검색: '{args.keyword}'")
    matched = search_videos(videos, args.keyword)
    print(f"  {len(matched)}개 관련 영상을 찾았습니다.\n")

    if not matched:
        print("  검색 결과가 없습니다. 다른 키워드를 시도해보세요.")
        sys.exit(0)

    # 상위 N개 선택
    target_videos = matched[: args.top]
    print(f"  상위 {len(target_videos)}개 영상:")
    print_video_list(target_videos)

    # 5. 자막 추출 및 요약
    languages = [lang.strip() for lang in args.lang.split(",")]
    results = []

    if need_summary:
        openai_client = create_openai_client(openai_api_key)
        print_header("자막 추출 및 LLM 요약")
    else:
        print_header("자막 추출")

    for i, video in enumerate(target_videos, 1):
        print(f"  [{i}/{len(target_videos)}] {video['title']}")
        print(f"        자막 추출 중...")

        transcript_data = get_transcript(video["video_id"], languages)

        result = {
            "video_id": video["video_id"],
            "title": video["title"],
            "url": f"https://youtu.be/{video['video_id']}",
            "published_at": video["published_at"],
            "transcript_language": transcript_data.get("language", ""),
            "transcript_available": bool(transcript_data["text"]),
        }

        if transcript_data.get("error"):
            print(f"        ⚠ {transcript_data['error']}")
            result["error"] = transcript_data["error"]
            result["summary"] = ""
        elif need_summary:
            print(f"        자막 ({transcript_data['language']}) - 요약 생성 중...")
            summary = summarize_transcript(
                openai_client, video["title"], transcript_data["text"], args.model
            )
            result["summary"] = summary
            print(f"        완료!")
        else:
            result["transcript_text"] = transcript_data["text"][:500] + "..."

        results.append(result)
        print()

    # 6. 결과 출력
    print_header("분석 결과")
    for r in results:
        print(f"  제목: {r['title']}")
        print(f"  URL:  {r['url']}")
        print(f"  날짜: {r['published_at'][:10]}")
        if r.get("error"):
            print(f"  상태: {r['error']}")
        elif r.get("summary"):
            print(f"\n{r['summary']}")
        elif r.get("transcript_text"):
            print(f"  자막 미리보기: {r['transcript_text'][:200]}...")
        print(f"\n{'-'*60}\n")

    # 7. 파일 저장
    if args.output:
        save_results(results, args.output)

    print("완료!")


if __name__ == "__main__":
    main()
