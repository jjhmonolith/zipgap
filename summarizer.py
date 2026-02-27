"""OpenAI API를 사용한 영상 내용 요약 모듈"""

from openai import OpenAI


def create_openai_client(api_key: str) -> OpenAI:
    """OpenAI 클라이언트를 생성합니다."""
    return OpenAI(api_key=api_key)


def summarize_transcript(
    client: OpenAI,
    title: str,
    transcript_text: str,
    model: str = "gpt-4o-mini",
) -> str:
    """영상 자막을 요약합니다."""
    if not transcript_text.strip():
        return "자막이 없어 요약할 수 없습니다."

    # 토큰 제한을 위해 텍스트 잘라내기 (약 12000자 ≈ 4000토큰)
    max_chars = 12000
    text = transcript_text[:max_chars]
    if len(transcript_text) > max_chars:
        text += "\n...(이하 생략)"

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "당신은 YouTube 영상 내용을 분석하고 정리하는 전문가입니다. "
                    "주어진 자막을 바탕으로 핵심 내용을 한국어로 요약해주세요."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"다음은 '{title}' 영상의 자막입니다. "
                    "핵심 내용을 요약하고, 주요 포인트를 정리해주세요.\n\n"
                    "## 요약 형식:\n"
                    "1. **한줄 요약**: 영상의 핵심을 한 문장으로\n"
                    "2. **주요 내용**: 핵심 포인트 3~5개 (bullet points)\n"
                    "3. **상세 정리**: 중요한 내용을 구조화하여 정리\n\n"
                    f"---\n자막:\n{text}"
                ),
            },
        ],
        temperature=0.3,
    )

    return response.choices[0].message.content
