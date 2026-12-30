---
title: "같은 결제 웹훅이 동시에 들어오면 중복 지급을 어떻게 막을까?"
date: 2026-12-30
tags: [Payment, Webhook, Idempotency, Concurrency, Transaction, Data Consistency]
learning_id: payment-webhook-idempotency
---

## Q. 같은 결제 웹훅 두 건이 동시에 들어오면 중복 지급을 어떻게 막겠어요?

## A. 핵심 답변

결제 한 건당 쿠폰 한 장을 지급한다고 가정한다. 동일한 결제를 대상으로 한 웹훅이 반복·동시 전달되어도 지급 결과가 한 번으로 유지되도록, 쿠폰(또는 지급 이력) 테이블의 결제 식별자에 유일성 제약을 설정하고 지급에 필요한 동일 DB 변경을 하나의 트랜잭션으로 처리한다. 이미 정상 지급된 동일 결제라면 검증 후 추가 지급 없이 성공 응답을 반환하고, 처리 결과가 불확실한 외부 작업은 멱등성 키와 상태 조회를 통해 재시도 안전성을 확보한다.

## 결제 요청과 웹훅은 어떻게 다른가?

- 중복 결제: 동일한 의도의 결제를 여러 번 수행하는 문제. 버튼 비활성화는 UX 개선에 도움이 되지만 서버 측 결제 요청의 멱등성을 대체하지 못한다.
- 중복 지급: 결제는 한 번 성공했어도 결제 결과 이벤트가 재전송되거나 동시에 수신되어 상품·쿠폰·포인트가 여러 번 지급되는 문제.
- 웹훅 수신 시 결제 제공자의 서명, 이벤트 유형, 결제 상태 및 서비스에 저장된 주문·금액·통화 등 지급에 필요한 정보를 검증한다. 이벤트 ID는 이벤트 전달의 중복을 식별하고, 결제 ID와 지급 유형 등 비즈니스 키는 동일 지급 작업을 식별한다. 결제 제공자별 ID 범위와 지급 정책에 따라 키를 설계한다.

## 내부 원리: 경쟁 상태와 원자성

두 트랜잭션이 일반 SELECT로 지급 내역을 읽고 모두 미지급이라고 판단한 뒤 각자 생성하면, 고유한 주문번호가 존재해도 새로운 쿠폰 행 두 개가 생성될 수 있다. 이는 확인과 변경 사이에 경쟁이 발생하는 Check-Then-Act 문제다. 단순한 조회 후 INSERT나 트랜잭션 적용 자체만으로는 중복 지급을 막지 못한다.

MySQL InnoDB의 기본 격리 수준은 REPEATABLE READ(별도로 설정하지 않은 경우)다. Dirty Read는 미커밋 데이터 읽기, Non-repeatable Read는 같은 행의 반복 읽기 결과 변화, Phantom Read는 동일 조건으로 반복 조회 시 행 집합의 변화와 관련된다. READ COMMITTED는 Dirty Read를 막지만, REPEATABLE READ 및 READ COMMITTED의 일반적인 일관된 읽기는 잠금을 획득하지 않으므로 동시에 미지급 상태를 읽는 경쟁을 막지 못한다. 격리 수준은 전역·세션·개별 트랜잭션 단위 등으로 설정할 수 있다.

## 해결 방법 및 선택 기준

| 방법 | 중복 방지 원리 | 장점 | 주의점 |
|---|---|---|---|
| 비관적 락 | 기존 결제 행을 SELECT ... FOR UPDATE로 잠그고 잠금 획득 후 상태 검증·변경 | 복합 상태 전이 및 여러 조건 검증에 유리 | 모든 지급 경로가 같은 잠금 규약을 따라야 하며 잠금 대기·데드락·처리 시간 증가 가능 |
| DB UNIQUE 제약 | 지급 키가 같은 INSERT를 DB 인덱스 제약으로 제한 | 비즈니스 유일성 규칙을 데이터 모델 자체로 보장하고 사전 조회를 줄일 수 있음 | 중복 키 충돌 처리 필요. 인덱스 내부 잠금과 경합이 있으므로 반드시 더 빠르다고 단정할 수 없음 |
| 조건부 UPDATE | 기존 결제 행의 미지급 상태를 조건으로 UPDATE하고 영향받은 행 수가 1인 트랜잭션만 지급 | 단일 상태 전이를 원자적으로 선점 | 상태 전이·지급 저장을 같은 트랜잭션으로 관리하고 재시도·롤백 조건을 정의해야 함 |

### 가상 설계: Spring Boot + MySQL

결제 ID가 서비스 내에서 유일하고 한 결제당 쿠폰 한 장이며, 쿠폰 저장 자체가 지급을 의미한다고 가정한다.

```sql
CREATE TABLE coupons (
    coupon_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    payment_id BIGINT NOT NULL UNIQUE,
    user_id BIGINT NOT NULL,
    FOREIGN KEY (payment_id) REFERENCES payments(id)
);
```

사용자 한 명은 서로 다른 결제를 여러 번 할 수 있으므로 지급 테이블의 user_id 자체를 UNIQUE로 제한하지 않는다. 결제당 여러 지급 유형이 가능하면 (payment_id, grant_type) 등 실제 비즈니스 요구에 맞는 유일성 키를 사용한다.

1. 검증된 결제 정보를 기준으로 지급 데이터를 INSERT한다.
2. 경쟁 트랜잭션 중 하나가 먼저 성공하고 커밋하면 다른 동일 키 INSERT는 중복 키로 실패한다. 선행 트랜잭션이 롤백하면 후행 요청은 성공할 수 있다. 잠금 대기 및 데드락도 고려한다.
3. 쿠폰·소유 관계·지급 상태가 별도 행에 저장된다면 같은 DB 트랜잭션에서 원자적으로 처리한다.
4. 중복 제약 오류 발생 시 실패한 트랜잭션을 적절히 종료하고 새로운 읽기 범위에서 동일 비즈니스 작업의 기존 지급 완료 여부를 확인한다. 다른 제약 위반이나 실제 처리 실패를 성공으로 오인하지 않는다.
5. 이미 정상 완료된 동일 요청은 추가 지급하지 않고 결제 제공자의 계약에 맞는 성공 응답을 반환한다. 비동기 처리라면 이벤트를 내구성 있게 수락한 뒤 응답하고 작업 소비 단계에서도 동일 지급 키의 멱등성을 확보한다.

## 장애 발생과 재시도

| 장애 시점 | 판단 및 대응 |
|---|---|
| 동일 DB 작업 중, 커밋 전 예외 | 트랜잭션 롤백 및 실패 원인에 맞춘 안전한 재시도 |
| DB 커밋 완료 후 HTTP 응답 유실 | 지급은 유지한다. 재수신 시 기존 완료 기록을 검증하고 추가 지급 없이 성공 응답 |
| DB 커밋 결과가 불확실 | 지급 키로 내구성 있는 실제 처리 상태를 재확인하고 재시도 여부 결정 |
| 외부 쿠폰 발급 API의 Read Timeout | 외부 작업 성공 여부를 단정할 수 없다. 같은 멱등성 키로 재시도하거나 처리 결과 조회 |
| 외부 API가 멱등성을 지원하지 않음 | 발급 완료면 기존 결과를 사용하고, 확정 실패면 재시도 검토. 처리 중·불명확·조회 결과 없음은 미발급 확정으로 간주하지 않고 재확인 및 정합성 복구 |

로컬 DB의 롤백은 이미 커밋된 DB 변경이나 외부 HTTP 호출의 부작용을 자동으로 되돌리지 못한다. 외부 지급 서비스가 멱등성 키를 지원하는 경우, 동일 지급 작업에 동일한 키(예: 서비스 내 결제 ID + 지급 유형)를 재사용한다. 키의 보존 기간, 동일 키의 요청 데이터 일치 조건 및 결과 조회 계약을 확인한다. 외부 작업 결과가 불확실한 경우 무조건적인 재시도나 사용자 재요청에 의존하지 않는다. 보상은 이미 완료된 작업의 비즈니스 취소/보완이 필요한 경우에 별도로 설계한다.

## 테스트 및 검증 (가상 시나리오)

| 시나리오 | 입력/조건 | 기대 결과 |
|---|---|---|
| 정상 지급 | 결제 완료 이벤트 1건 | 쿠폰 1장 및 올바른 사용자 소유 |
| 순차 재전송 | 동일 이벤트 반복 | 지급 1건 유지 |
| 동시 요청 | 동일 지급 키 요청을 동시 시작 | 지급 1건 유지, 실제 중복 쿠폰 없음 |
| 다중 서버 | 서로 다른 인스턴스에서 동일 결제 처리 | 동일 DB 기준 지급 1건 유지 |
| 별개 결제 | 한 사용자에 대해 서로 다른 정상 결제 2건 | 유효한 지급 2건 |
| 커밋 전 장애 주입 | 쿠폰 생성 후 사용자 할당 전 예외 | 전체 롤백, 재처리 시 지급 1건 |
| 커밋 후 응답 실패 | 지급 완료 후 응답을 유실시키고 재전송 | 기존 지급 유지, 성공 응답 |
| 외부 API 타임아웃 | 외부 발급 성공 후 응답 유실 | 같은 멱등성 키의 안전한 재호출 또는 확인을 통해 중복 지급 방지 |
| 잘못된 이벤트 | 서명 불일치, 미완료 결제, 주문·금액 불일치 | 지급하지 않음 |

동시 시작을 위해 Java ExecutorService와 CountDownLatch 등의 테스트 도구를 사용할 수 있다. HTTP 응답뿐 아니라 실제 쿠폰 행 수, 지급 상태, 소유 관계를 검증하며, 다중 인스턴스 통합 테스트와 장애 주입 테스트를 구분한다. 성능 비교는 동일한 요청 분포와 부하 조건에서 처리량, p95 지연, 잠금 대기 및 오류율을 측정한다. 위 시나리오는 설계 예시이며 실제 구현·검증 성과를 의미하지 않는다.

## 학습 검토

- 중복 결제와 중복 지급을 구분하고 결제 식별자에 유일성 제약을 적용하는 접근으로 발전했다.
- 보완: 트랜잭션을 적용하더라도 경쟁 상태를 자동으로 해결하지 않으며, 원자적 선점·제약 등의 근거가 필요하다.
- 보완: 격리 수준의 기본값·읽기 이상 현상, 커밋 전/후 장애, DB 롤백과 외부 작업의 보상, 재전송에 대한 성공 응답을 구분한다.
- 기술 선택 비교는 학습 중 다뤘지만 최종 독립 답변의 평가 범위에는 포함되지 않았다. 평가 이력 및 항목별 공개 근거는 schema v2 메타데이터에서 관리한다.

## 복습 질문 및 학습 방향

- 최초 질문: 같은 결제 웹훅 두 건이 동시에 들어오면 중복 지급을 어떻게 막겠어요?
- 심화: 두 트랜잭션이 모두 미지급으로 조회할 수 있는 이유는 무엇인가? UNIQUE 제약과 비관적 락의 선택 기준은?
- 상황형: 지급 커밋 후 응답이 유실되었다면? 외부 API 타임아웃 시 로컬 롤백만으로 충분한가?
- 검증: 정상·경쟁·재전송·장애·별개 결제 시나리오의 기대 결과를 어떻게 확인하는가?
- 다음 복습: 2026-12-31. 자료 없는 독립 답변으로 롤백과 보상, 장애 발생 시점, 기술 선택 근거를 우선 재검증한다. 이후 복습 간격은 이해도에 따라 조정한다.
- 선행 개념: RDBMS vs NoSQL, DB 트랜잭션 격리 수준, Retry Storm, DB 인덱스 및 유일성 제약.
- 후속 개념: 원자적 상태 전이, 트랜잭셔널 아웃박스/인박스, 메시지 재전달, 상태 머신, Saga 및 보상, 동시성·장애 주입 테스트.

## 참고 자료

- [Stripe: Webhooks — Handle duplicate events](https://docs.stripe.com/webhooks#handle-duplicate-events) (확인일: 2026-12-30)
- [Stripe: Manage webhook endpoints — Respond to automatic retries](https://docs.stripe.com/events/manage-webhook-endpoints) (확인일: 2026-12-30)
- [Stripe: Idempotent requests](https://docs.stripe.com/api/idempotent_requests) (확인일: 2026-12-30)
- [MySQL 8.4: Transaction isolation levels](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html) (확인일: 2026-12-30)
- [MySQL 8.4: Consistent nonlocking reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-consistent-read.html) (확인일: 2026-12-30)
- [MySQL 8.4: Locking reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html) (확인일: 2026-12-30)
- [MySQL 8.4: Locks set by different SQL statements](https://dev.mysql.com/doc/refman/8.4/en/innodb-locks-set.html) (확인일: 2026-12-30)
- [MySQL 8.4: autocommit, Commit and Rollback](https://dev.mysql.com/doc/refman/8.4/en/innodb-autocommit-commit-rollback.html) (확인일: 2026-12-30)
- [Spring Framework: Advantages of transaction support](https://docs.spring.io/spring-framework/reference/7.0/data-access/transaction/motivation.html) (확인일: 2026-12-30)
- [Amazon Builders' Library: Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) (확인일: 2026-12-30)
