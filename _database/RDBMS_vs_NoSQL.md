---
title: "RDBMS vs NoSQL"
date: 2026-08-26
tags: [Database, RDBMS, NoSQL]
learning_id: rdbms-nosql
---

## Q. RDBMS와 NoSQL의 차이에 대해 설명해주세요

## A. 핵심 답변
RDBMS와 NoSQL은 `데이터를 저장하고 관리`하는 방식에 차이가 있다.

RDBMS는 `테이블` 구조로 데이터를 관리하고, 테이블끼리 `관계`를 통해 데이터를 조회할 수 있다. 트랜잭션의 `ACID` 특성을 지원해 데이터 `일관성과 무결성`을 지원한다. 대표적으로 MySQL, Oracle 등이 있다.

반면 NoSQL은 `비관계형 DB`로 문서, 키-value 등 `다양한 형태로 데이터`를 저장할 수 있다. 따라서 유연한 데이터 구조를 가질 수 있고, `수평적 확장`이 용이하기에 큰 규모의 데이터나 트래픽이 발생하는 환경에서 사용할 수 있다. 대표적으로 Redis, MongoDB가 있다. (Kafka는 x)

RDBMS는 데이터의 구조와 일관성을 중시하는 경우 사용하고, NoSQL은 확장성이 필요한 경우 주로 사용합니다. 따라서 상황에 따라 적절한 것을 택해 사용해야 합니다.

## 복습 및 기술 검토 (2026-12-24)

- SQL은 관계형 데이터베이스에서 널리 쓰이는 질의 언어이고, NoSQL은 비관계형 데이터 저장소의 범주다. 따라서 비교할 때는 SQL과 NoSQL보다 관계형 DB와 비관계형 DB라는 구분이 정확하다.
- Redis는 키에 대응하는 다양한 데이터 구조를 제공하는 저장소이고, Kafka는 이벤트 스트리밍 플랫폼이다.
- 관계형 DB도 JSON 지원 및 수평 확장이 가능할 수 있고, NoSQL도 제품별 트랜잭션과 강한 일관성을 제공할 수 있다. 데이터 형태와 속도만으로 결정하지 않고 접근 패턴, 정합성, 트랜잭션 범위, 운영 비용을 비교한다.

### 실무 적용 (설계 예시)

티켓 예약의 최종 좌석·결제 데이터는 MySQL에서 제약조건과 트랜잭션으로 관리하고, Redis는 Lua를 이용한 임시 선점과 TTL에 활용할 수 있다. 두 저장소 사이 실패 상황에서의 중복 요청, 만료, 보상 및 정합성 검증을 설계해야 한다. 이벤트 전달이 필요하면 Kafka를 별도로 검토할 수 있다.

### 면접 예상 질문

1. SQL과 NoSQL의 차이점과 선택 기준은? (언어/저장 모델 구분, 접근 패턴, 정합성)
2. Redis와 Kafka는 어떻게 다른가? (데이터 구조 저장소와 이벤트 스트리밍)
3. 좌석 선점은 Redis, 결제는 RDB에 저장한다면 실패 시 어떻게 정합성을 복구할까? (멱등성, 유효성 재검증, 보상)

### 추가 학습

- ACID 및 제품별 일관성·트랜잭션 보장
- 데이터 모델과 접근 패턴에 따른 인덱스·파티셔닝 선택
- CAP의 네트워크 분할 조건

### 참고 자료

- [AWS: Relational vs. non-relational databases](https://aws.amazon.com/compare/the-difference-between-relational-and-non-relational-databases/)
- [Redis: Data types](https://redis.io/docs/latest/develop/data-types/)
- [Apache Kafka: Introduction](https://kafka.apache.org/intro/)

자료 확인: 2026-12-25. 기존 글의 작성일은 보존했다.
