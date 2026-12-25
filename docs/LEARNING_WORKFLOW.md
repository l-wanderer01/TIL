# 학습 기록 운영

TIL은 공개 레포지토리다. 원문 답변, 개인적인 평가 메모, 채팅 링크 및 민감한 정보는 비공개 학습 노트에 보관한다. 이곳에는 검토한 기술 내용과 공개 가능한 이해도·복습일·짧은 평가 근거만 반영한다. PR 브랜치와 PR 자체도 공개되므로 처음부터 개인 내용은 제외한다.

## 일반 학습 문서

- 기존 문서가 있는 개념은 중복 파일 대신 원문 작성일·URL을 유지한 채 날짜별 복습 내용을 추가한다.
- 새 주제는 기존 카테고리 또는 `_backend/`, `_ai/`의 Markdown 파일에 작성한다.
- `TEMPLATE.md`를 참고하여 기술적 검증, 개념 보완, 실무 사례(실제/가상 구분), 면접 질문, 추가 학습 방향 및 확인한 공식 자료를 기록한다.
- 평가하지 않은 기존 글은 변경하지 않는다. 새로운 주제도 실제 답변이 없으면 점수를 만들지 않는다.

## 데이터 계약

`_data/learning.json`은 공개 대시보드의 단일 평가 데이터 원본이다. 문서의 front matter에 `learning_id: retry-storm`처럼 고유한 kebab-case ID를 설정한다. ID는 한 문서에만 사용하며, JSON `topics`에도 같은 키가 있어야 한다.

```json
{
  "schema_version": 1,
  "topics": {
    "example-topic": {
      "next_review": "2026-12-26",
      "history": [
        {
          "id": "2026-12-25-initial",
          "date": "2026-12-25",
          "score": 2,
          "kind": "initial",
          "provisional": true,
          "note": "핵심 정의 일부 설명; 조건 보완 필요."
        }
      ]
    }
  }
}
```

예시이며 실제 평가 데이터가 아니다. 필드 규칙:

- `history`: 평가 순서대로 추가. 기록의 ID를 재사용해 동일 답변·평가를 중복 추가하지 않는다. 같은 날짜에 별도 답변이 있으면 고유한 ID를 사용한다. 날짜는 실제 평가일(KST)을 의미한다.
- `score`: 1–5 정수. 1 개념 혼동, 2 정의 일부 설명, 3 원리·조건, 4 실무 트레이드오프, 5 새 상황에 적용·검증.
- `kind`: 첫 평가 `initial`, 다음부터 `review`. 잠정 평가는 첫 평가에만 허용한다. 이후에는 실제 복습 답변 근거로 평가한다.
- `provisional`: 초기 잠정 평가 여부. 대시보드 평균은 주제별 최신 **확정** 평가만 집계한다. 미평가(빈 history)는 0점이 아니다.
- `note`: 최대 300자의 공개용 기술 판단 요약. 사실과 추정 구분, 원문 답변이나 신상 정보 금지.
- `next_review`: ISO 날짜 또는 복습 예정이 없으면 null. 1·3·7·14일 복습을 기본으로 하고 오답이면 다음날로 재설정한다. 미응답 상태에서는 점수·복습 완료를 기록하거나 예정일을 무의미하게 미루지 않는다.

## PR 기반 자동화

1. Daily 학습 검토 자동화는 비공개 학습 노트의 신규 답변을 검토하고 복습 표를 갱신한다.
2. GitHub에서 이 가이드와 최신 main 및 관리 중인 열린 학습 PR을 먼저 확인한다. 미반영 학습 내용만 기술 문서와 평가 JSON에 추가한다. 평가 데이터와 본문을 같은 PR로 유지한다.
3. 실제 변경이 있으면 main에서 새 `learning/YYYY-MM-DD-<unique>` 브랜치를 만들고 PR을 생성한다. 이미 동일한 변경이 열린 PR에 있으면 링크만 전달한다. 열린 학습 PR이 있는 동안에는 중복 또는 충돌을 피하기 위해 병렬 PR을 만들지 않고, 기존 PR이 정리된 후 새 변경을 반영한다. 다른 사람의 변경, 기존 평가 이력을 덮어쓰지 않는다.
4. 자동화는 PR을 자동 병합하거나 main에 직접 push하지 않는다. 체크 실패·접근 불가·충돌이면 사용자에게 알리고 멈춘다.
5. 검토자가 merge하면 기존 GitHub Actions가 README 인덱스를 갱신하고 사이트를 배포한다. [Actions](https://github.com/l-wanderer01/TIL/actions)에서 배포 결과 확인.

로컬 체크:

```sh
python3 scripts/validate_learning.py
python3 -m unittest discover -s tests -p 'test_*.py'
node --test tests/learning.test.cjs
bundle install
bundle exec jekyll build
python3 tests/check_built_site.py
```

평가 데이터는 점수 자체가 목표가 아니라 어떤 개념을 어떻게 설명할 수 있는지 확인하기 위한 자료다. 새 점수는 답변을 받은 후에만 갱신한다.
