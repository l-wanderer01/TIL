---
title: "Retry Storm이 발생하는 이유와 방지 방법"
date: 2026-12-25
tags: [Backend, Resilience, MSA, Retry]
learning_id: retry-storm
---

## Q. Retry Storm은 무엇이고 어떻게 방지하나요?

## A. 핵심 답변

Retry Storm은 장애나 일시적인 응답 지연으로 발생한 재시도가 하위 서비스의 부하를 증폭시키고, 다시 실패와 재시도를 일으키는 현상이다. 지수 백오프와 jitter로 요청을 분산하고, 전체 deadline, 최대 시도 횟수 및 retry budget으로 재시도량을 제한한다. 부작용이 있는 요청은 멱등성 또는 실행 상태를 확인한 뒤 재시도 여부를 판단해야 한다.

## 학습 검토 (2026-12-25)

- 정확한 이해: 서비스 특성에 따라 재시도 정책을 구분하고, jitter로 요청이 같은 시점에 몰리지 않게 한다.
- 보완: 외부 API 여부만으로 결정하지 않는다. 일시적인 실패인지, 재시도가 안전한지, 남은 시간이 있는지, 하위 서비스가 부하를 감당할 수 있는지 확인한다.
- 예: 3개 계층에서 각각 최초 호출을 포함하여 최대 3회씩 시도하면 최하위 서비스의 호출은 최대 27회가 될 수 있다. 한 계층에 재시도를 집중하는 방법도 고려한다.
- Jitter는 재시도 시점을 흩뜨리지만 재시도 예산 자체를 대체하지 않는다.

## 실무 적용 (설계 예시)

AI Agent가 MCP 도구로 복구 작업을 요청한 뒤 타임아웃을 받았다면, 작업 ID로 실행 결과를 조회해 이미 적용된 변경이 있는지 확인한다. 읽기 요청과 상태 변경 요청의 재시도 조건을 분리하고, 상태 변경은 멱등 처리와 재검증을 우선한다. 부하 시험에서 retry rate, 하위 서비스 오류율, p95 latency, saturation을 비교한다.

공개 사례: Amazon Builders' Library는 다계층 재시도 증폭을 지적하고 백오프·jitter, 제한된 재시도, 부작용이 있는 API의 멱등성을 함께 고려할 것을 설명한다.

## 면접 예상 질문

1. 지수 백오프와 jitter는 어떤 문제를 해결하는가? (대기 간격 증가와 동시 재시도 분산)
2. Retry budget과 최대 시도 횟수는 무엇이 다른가? (공유 부하 제한과 요청별 제한)
3. 상태를 변경하는 API가 타임아웃되면 어떻게 대응하는가? (실패 여부 불확실, 멱등성·상태 조회·deadline)

## 참고 자료

- [Amazon Builders' Library: Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) (확인: 2026-12-25)

## 더 알아볼 것

- 요청별 timeout과 end-to-end deadline
- Circuit Breaker, Bulkhead, retry budget
- Retry-After와 멱등성 키 설계

> 기존 학습의 정확한 학습일이 확인되지 않아 문서 날짜는 정리일로 기록했다.
