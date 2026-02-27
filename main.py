#!/usr/bin/env python3
"""YouTube 채널 영상 분석기 - CLI 진입점 (analyzer.py의 thin wrapper)"""

import argparse
import json
import os
import sys

from dotenv import load_dotenv

from analyzer import analyze_channel


def main():
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="YouTube 채널 영상 분석기 - 관련 영상을 찾아 내용을 요약합니다.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
사용 예시:
  python main.py --channel @채널핸들 --keyword "파이썬"
  python main.py --channel UCxxxx --keyword "딥러닝" --top 5
  python main.py --channel @채널핸들 --keyword "AI" --no-summary
  python main.py --channel @채널핸들 --keyword "AI" --output results.json
""",
    )
    parser.add_argument("--channel", required=True, help="YouTube 채널 (@핸들, 채널ID, URL)")
    parser.add_argument("--keyword", required=True, help="검색할 키워드")
    parser.add_argument("--top", type=int, default=5, help="분석할 최대 영상 수 (기본값: 5)")
    parser.add_argument("--max-videos", type=int, default=500, help="채널에서 가져올 최대 영상 수")
    parser.add_argument("--no-summary", action="store_true", help="LLM 요약 없이 검색 결과만 출력")
    parser.add_argument("--output", type=str, help="결과를 JSON 파일로 저장")
    parser.add_argument("--model", type=str, default="gpt-4o-mini", help="OpenAI 모델")
    parser.add_argument("--lang", type=str, default="ko,en,ja", help="자막 우선 언어 (콤마 구분)")

    args = parser.parse_args()

    yt_key = os.getenv("YOUTUBE_API_KEY")
    if not yt_key:
        print("오류: YOUTUBE_API_KEY 환경변수를 설정해주세요.")
        sys.exit(1)

    openai_key = os.getenv("OPENAI_API_KEY") if not args.no_summary else None
    if not args.no_summary and not openai_key:
        print("오류: OPENAI_API_KEY 환경변수를 설정해주세요. (--no-summary로 생략 가능)")
        sys.exit(1)

    languages = [l.strip() for l in args.lang.split(",")]

    result = analyze_channel(
        channel=args.channel,
        keyword=args.keyword,
        youtube_api_key=yt_key,
        openai_api_key=openai_key,
        top=args.top,
        max_videos=args.max_videos,
        summarize=not args.no_summary,
        model=args.model,
        languages=languages,
    )

    # 출력
    ch = result["channel"]
    print(f"\n채널: {ch['title']} (구독자 {ch['subscriber_count']:,}명, 영상 {ch['video_count']:,}개)")
    print(f"키워드 '{result['keyword']}' → {result['total_matched']}개 매칭\n")

    for v in result["videos"]:
        print(f"{'='*60}")
        print(f"  {v['title']}")
        print(f"  {v['url']}  ({v['published_at'][:10]})")
        if v.get("error"):
            print(f"  [오류] {v['error']}")
        elif v.get("summary"):
            print(f"\n{v['summary']}")
        elif v.get("transcript_text"):
            print(f"\n  자막: {v['transcript_text'][:300]}...")
        print()

    # JSON 저장
    if args.output:
        os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"결과 저장됨: {args.output}")


if __name__ == "__main__":
    main()
