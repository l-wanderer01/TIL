---
title: "Spring Bean의 Scope는 무엇인가?"
date: 2026-12-28
tags: [Spring, Bean, Scope, IoC, DI, Bean Lifecycle]
learning_id: spring-bean-scope
---

## Q. Spring Bean의 Scope에 대해 설명해주세요.

## A. 핵심 답변

Bean Scope는 Spring 컨테이너가 Bean 정의로부터 인스턴스를 생성하고 공유하는 범위를 결정하는 설정이다. 기본 Singleton은 컨테이너 내 Bean 정의당 인스턴스 하나를 공유하며, Prototype은 컨테이너에 Bean을 요청할 때마다 새 인스턴스를 만들어 반환한다. 웹 환경에서는 Request, Session, Application, WebSocket Scope도 제공한다.

## Scope별 차이

| Scope | 공유 단위 |
| --- | --- |
| Singleton | Spring IoC 컨테이너의 Bean 정의 |
| Prototype | 컨테이너를 통한 Bean 조회 또는 의존성 해결 |
| Request | 개별 HTTP 요청 |
| Session | HTTP 세션 |
| Application | ServletContext |
| WebSocket | WebSocket 세션 |

- 일반적인 Service·Repository는 요청별 상태가 필요하지 않으므로 Singleton으로 재사용하면 반복적인 생성·DI·초기화 비용을 줄인다. 변경 가능한 공유 상태를 최소화해야 하며 Singleton 자체는 스레드 안전성을 보장하지 않는다.
- Prototype은 개별 상태가 필요한 객체에 적합하지만 반복 할당·초기화·GC 부담과 자원 해제 책임을 고려해야 한다. 생성된 인스턴스를 컨테이너가 계속 보관하는 것은 아니다.
- 일반적인 ApplicationContext는 기본적으로 Singleton을 초기화 시 생성하지만, 지연 초기화나 의존 관계에 따라 생성 시점이 달라질 수 있다.
- Prototype에도 초기화 콜백은 실행되지만 Spring은 소멸 콜백을 자동 호출하지 않는다. 필요한 자원 해제는 호출자가 수행한다.

## 학습 검토 (2026-12-28)

- Bean Scope와 Lifecycle을 구분한다. 전자는 인스턴스 생성·공유 범위이며 후자는 객체 관리 과정이다.
- Singleton에 Prototype을 직접 생성자 주입하면 Singleton 생성 시 해결된 인스턴스를 계속 참조한다. 일반 메서드 호출은 컨테이너 조회가 아니다. 매번 새 Prototype이 필요하면 `ObjectProvider.getObject()` 또는 컨테이너 조회 등을 사용한다.
- Singleton은 JVM 전체·클래스 전체가 아니라 Bean 정의 및 컨테이너 단위다. 공유 필드 자체를 금지하는 것이 아니라 요청별 변경 가능한 공유 상태를 피하거나 안전하게 제어해야 한다.
- Prototype과 Thread는 별개이며 Scope 변경만으로 외부 공유 데이터의 동시성이 해결되지 않는다.
- `@PreDestroy`는 소멸 콜백을 지정하며 객체 메모리 회수 자체를 수행하지 않는다. Prototype에서는 자동 호출되지 않는다.
- Request는 URL·요청 내용이 같더라도 별개의 HTTP 요청이면 인스턴스가 다르다. Session은 사용자 계정이 아니라 HTTP 세션 기준이다.
- 추가 확인: Singleton에 짧은 Scope를 가진 Bean을 주입할 때의 Scoped Proxy, Java 모니터 락과 스레드 안전성.

## 실무 적용 (설계 예시)

다수 사용자의 좌석 선점 요청은 Stateless Service의 매개변수와 지역 변수로 분리한다. 같은 좌석의 중복 선점은 Service의 Scope로 해결하지 않고 공통 저장소의 원자적 연산(예: Redis+Lua)이나 DB 제약·트랜잭션 등으로 제어한다. 하나의 Spring 애플리케이션을 실행하는 Pod가 3개이면 컨테이너마다 Singleton Bean이 존재한다. 인스턴스 메서드의 synchronized는 동일 모니터 락 범위에만 적용되므로 Pod 간 공유 데이터의 정합성을 보장하지 않는다.

## 면접 예상 질문 및 복습

1. Spring Bean Scope란 무엇이며 Singleton과 Prototype을 언제 선택하는가?
2. Singleton에 Prototype을 생성자 주입한 후 같은 getter를 두 번 호출하면 반환되는 객체는 같은가? 매번 새로운 객체를 얻으려면?
3. Singleton Bean의 인스턴스 필드에 요청별 상태를 저장하면 어떤 문제가 발생하는가?
4. Prototype에 @PreDestroy를 선언하면 컨테이너 종료 시 자동 호출되는가?
5. 같은 URL을 두 번 호출하거나 다른 세션에서 요청할 때 Request와 Session Bean은 어떻게 공유되는가?
6. Pod가 3개인 환경에서 synchronized로 전체 인스턴스 간 동시성을 보장할 수 있는가?

복습 예정: 2026-12-29 (첫 복습 후 실제 답변에 따라 간격 조정).

## 참고 자료

- [Spring Framework: Bean Scopes](https://docs.spring.io/spring-framework/reference/core/beans/factory-scopes.html) (확인: 2026-12-28)
- [Spring Framework: Lazy-initialized Beans](https://docs.spring.io/spring-framework/reference/core/beans/dependencies/factory-lazy-init.html) (확인: 2026-12-28)
- [Spring Framework: Lifecycle Callbacks](https://docs.spring.io/spring-framework/reference/core/beans/factory-nature.html) (확인: 2026-12-28)

## 더 알아볼 것

- 선행 개념: IoC·DI, Bean 정의와 생명주기, Java 객체 참조
- 후속 개념: Java Thread Safety·synchronized, Bean Lifecycle, ObjectProvider·Scoped Proxy, GoF Singleton Pattern
