# 학습 기록 운영

TIL은 공개 레포지토리다. 원문 답변, 개인적인 평가 메모, 채팅 링크 및 민감한 정보는 비공개 학습 노트에 보관한다. 이곳에는 검토한 기술 내용과 공개 가능한 이해도·복습일·짧은 평가 근거만 반영한다. PR 브랜치와 PR 자체도 공개되므로 처음부터 개인 내용은 제외한다.

## 일반 학습 문서

- 기존 문서가 있는 개념은 중복 파일 대신 원문 작성일·URL을 유지한 채 날짜별 복습 내용을 추가한다.
- 새 주제는 기존 카테고리 또는 `_backend/`, `_ai/`의 Markdown 파일에 작성한다.
- `TEMPLATE.md`를 참고하여 기술적 검증, 개념 보완, 실무 사례(실제/가상 구분), 면접 질문, 추가 학습 방향 및 확인한 공식 자료를 기록한다.
- 평가하지 않은 기존 글은 변경하지 않는다. 새로운 주제도 실제 답변이 없으면 점수를 만들지 않는다.

## 데이터 계약 (schema_version 2)

`_data/learning.json`은 공개 대시보드의 단일 평가 데이터 원본이다. 문서 front matter의 고유 kebab-case `learning_id`와 JSON `topics` 키는 1:1 대응한다. 기존 ID·문서 작성일·URL을 유지한다.

다음은 **가상 부분 평가 예시**이며 실제 학습 데이터가 아니다.

```json
{
  "schema_version": 2,
  "topics": {
    "example-topic": {
      "next_review": "2026-12-26",
      "legacy_history": [],
      "history": [
        {
          "id": "2026-12-25-initial-v2",
          "date": "2026-12-25",
          "kind": "initial",
          "scores": {
            "definition": 14,
            "mechanism": null,
            "tradeoffs": 12,
            "application": null,
            "communication": null
          },
          "evidence": {
            "definition": "정의와 핵심 목적 설명, 조건 일부 누락.",
            "mechanism": null,
            "tradeoffs": "두 기술의 선택 기준 일부 비교.",
            "application": null,
            "communication": null
          },
          "earned": 26,
          "assessed_max": 40,
          "total": null,
          "note": "정의와 기술 선택 기준 일부 검증; 다른 항목은 미평가."
        }
      ]
    }
  }
}
```

| 항목 키 | 평가 항목 | 최대 점수 |
|---|---|---:|
| definition | 개념 정의의 정확성 | 20 |
| mechanism | 내부 동작 원리 이해 | 25 |
| tradeoffs | 기술 선택 기준 및 트레이드오프 | 20 |
| application | 실무 적용 및 예외 상황 이해 | 20 |
| communication | 면접 답변 전달력 | 15 |

- `history`: 실제 독립 답변에 대한 기록을 평가일(KST) 순으로 append-only 저장. 초기 평가(`initial`)는 한 번만 첫 위치에 허용하고, 최초 독립 답변이 없었다면 생략한다. 학습 직후(`post_learning`)와 자료 없이 복습(`review`)은 별도 기록한다. 같은 날 별도 평가도 고유 ID를 사용한다.
- `scores`: 모든 항목 키를 지정하고 실제 답변으로 검증한 항목은 0~항목별 배점의 정수, 확인하지 않은 항목은 null. 0은 실제 검증 결과이며 null과 구분한다. AI 설명이나 모범 답안은 사용자 답변이 아니다. 모든 항목이 null이라면 평가 이벤트를 만들지 않는다.
- `evidence`: 동일한 키별 공개 가능한 기술적 근거(1~300자), 미평가 항목은 null. `note`는 전체 평가의 공개용 요약(1~300자). 원문 답변·신상·개인 평가 메모는 비공개 저장소에만 보관한다.
- `earned`는 검증 항목의 획득점 합, `assessed_max`는 검증 항목 배점 합. `total`은 모든 5개 항목을 검증했을 때만 earned, 그렇지 않으면 null. 검증기가 계산 일치를 강제한다. 예시의 26/40은 65/100이 아니다.
- `legacy_history`: schema v1의 기록을 원본 그대로 보존하는 별도 아카이브. 새 평가를 이곳에 추가하거나 1~5점을 100점으로 변환하지 않는다. 초기 잠정 2/5는 독립 답변 확정 점수가 아니다. 기존 ID를 재사용하지 않는다.
- 조회 지표: initial_score = 첫 initial, post_learning_score = 최신 post_learning, review_score = 최신 review (각각 부분이면 범위와 획득점을 함께 표시); latest_verified_score = 가장 최근 total이 null이 아닌 완전 평가. 이력에 없는 항목은 미평가. 별도 가변 총점 필드를 주제에 중복 저장하지 않는다.
- 대시보드의 평균은 **가장 최근 평가가 완전한 주제**만 대상으로 집계한다. 최근 평가가 부분인 주제는 이전 확정 총점을 별도로 보여주더라도 평균에서 제외한다. 그래프는 완전 평가만 표시하며 미평가·부분·legacy 기록을 점으로 추가하지 않는다.
- 완전 평가 구간: 0~39 기초 필요, 40~59 기본 보완, 60~74 원리·활용 보완, 75~89 면접 대응 가능, 90~100 심화 판단 가능. 부분 평가에는 적용하지 않는다.
- `next_review`: ISO KST 날짜 또는 null. 1·3·7·14·30일 간격을 기본으로 하고 실제 이해도에 따라 조정한다. 오답은 다음날 재검증하도록 권장한다. 미응답 상태에서는 평가·복습 완료를 기록하거나 일자를 기계적으로 미루지 않는다. 예정일과 외부 알림 등록은 별개다.

### 기존 데이터 이관

schema v1의 각 topic.history 전체를 legacy_history로 옮기며 날짜, ID, 점수, 종류, 잠정 여부, 근거 및 복습 예정일을 보존한다. 새로운 history는 빈 배열로 시작한다. Retry Storm과 RDBMS vs NoSQL의 독립 답변 점수는 미평가 상태다.

## PR 기반 자동화

1. Daily 학습 검토 자동화가 설정된 경우 비공개 학습 노트의 신규 답변을 검토하고 복습 표를 갱신한다.
2. GitHub에서 이 가이드와 최신 main 및 관리 중인 열린 학습 PR을 먼저 확인한다. 미반영 학습 내용만 기술 문서와 평가 JSON에 추가한다. 평가 데이터와 본문을 같은 PR로 유지한다.
3. 실제 변경이 있으면 main에서 새 `learning/YYYY-MM-DD-<unique>` 브랜치를 만들고 PR을 생성한다. 이미 동일한 변경이 열린 PR에 있으면 링크만 전달한다. 열린 학습 PR이 있는 동안에는 중복 또는 충돌을 피하기 위해 병렬 PR을 만들지 않고, 기존 PR이 정리된 후 새 변경을 반영한다. 다른 사람의 변경, 기존 평가 이력을 덮어쓰지 않는다.
4. 자동화는 PR을 자동 병합하거나 main에 직접 push하지 않는다. 체크 실패·접근 불가·충돌이면 사용자에게 알리고 멈춘다.
5. 검토자가 merge하면 기존 GitHub Actions가 README 인덱스를 갱신하고 사이트를 배포한다. [Actions](https://github.com/l-wanderer01/TIL/actions)에서 배포 결과 확인.

로컬 체크 (CI에서는 실제 데이터 빌드 후 가상 부분·완전 평가 fixture도 별도 빌드하여 검사하며 가상 점수를 커밋하지 않는다):

```sh
python3 scripts/validate_learning.py
python3 -m unittest discover -s tests -p 'test_*.py'
node --test tests/learning.test.cjs
bundle install
bundle exec jekyll build
python3 tests/check_built_site.py
```

평가 데이터는 점수 자체가 목표가 아니라 어떤 개념을 어떻게 설명할 수 있는지 확인하기 위한 자료다. 새 점수는 답변을 받은 후에만 갱신한다.
