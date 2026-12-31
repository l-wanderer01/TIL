---
title: "배포 직후 HTTP 502와 부하 증가 시 504는 어떻게 분석할까?"
date: 2026-12-31
tags: [HTTP, Reverse Proxy, Load Balancer, Deployment, Timeout, Troubleshooting, Observability]
learning_id: http-502-504-troubleshooting
---

## Q. 배포 직후 일부 요청에서 502가 뜨고, 부하가 올라가면 504가 늘어납니다. 프록시와 백엔드 중 어디를 어떻게 확인하겠어요?

## A. 핵심 답변

프록시 로그와 백엔드의 요청 도달 여부를 확인해 연결 수립, 요청 전달, 응답 수신 중 어느 구간에서 실패했는지 좁힌다. 배포 직후 502라면 백엔드 준비 상태·upstream 주소와 포트·연결 상태를, 부하 증가 시 504라면 구간별 응답 시간·DB 및 외부 API 지연·스레드와 커넥션 풀의 포화 여부를 확인한다. 상태 코드만으로 근본 원인을 단정하지 않고 가설을 검증한 뒤 대응하고, 오류율과 응답 시간 등으로 복구를 재검증한다.

## HTTP 상태 코드와 내부 원리

| 코드 | 의미 | 구분 |
|---|---|---|
| 500 Internal Server Error | 서버 내부의 예상하지 못한 오류 | 유효한 HTTP 오류 응답일 수 있음 |
| 502 Bad Gateway | 게이트웨이 또는 프록시가 상위 서버로부터 유효하지 않은 응답을 받음 (RFC 9110) | Nginx 등 구현에서는 연결 거부, 응답 헤더 오류 등으로도 발생 가능 |
| 503 Service Unavailable | 서버가 일시적으로 요청을 처리할 수 없음 | 과부하·점검 등 |
| 504 Gateway Timeout | 게이트웨이 또는 프록시가 필요한 상위 서버의 적시 응답을 받지 못함 (RFC 9110) | 연결·요청 전달·응답 대기 지연 등 구현별 조건을 로그로 구분 |

일반적인 Reverse Proxy 환경에서는 클라이언트 요청 수신 → 백엔드와 TCP 연결 수립(또는 기존 연결 재사용) → HTTP 요청 전달 → 백엔드 처리 → HTTP 응답 수신 → 클라이언트 응답 순으로 진행된다. TLS를 사용하는 경우 핸드셰이크도 고려한다. 장애 코드를 반환한 프록시와 근본 원인을 제공한 주체는 동일하지 않을 수 있다.

백엔드가 정상 형식의 500 응답을 반환했다면 별도 재시도·오류 처리 설정이 없는 프록시는 그대로 전달할 수 있다. 또한 502가 발생해도 HTTP 요청이 항상 백엔드까지 도달한 것은 아니다. 예를 들어 Nginx 로그의 `connect() failed (111: Connection refused) while connecting to upstream`은 해당 연결 시도에서 TCP 연결 수립이 거부되었음을 나타낸다. 백엔드 미실행뿐 아니라 잘못된 주소·포트 또는 네트워크의 명시적 거부 등도 가설로 검증한다.

## 장애 원인 분석 및 검증 절차

1. 오류 발생 시점·비율·대상 API·특정 백엔드 집중 여부와 배포 변경 사항을 확인한다.
2. 프록시 access/error 로그에서 연결 실패, 요청 전송, 응답 대기 실패를 구분하고 upstream 주소·상태·시간을 확인한다.
3. 요청 ID 또는 trace ID로 백엔드 로그를 연결해 요청 도달 여부 및 처리 구간을 확인한다. 로그가 없다는 사실만으로 미도달을 확정하지는 않는다.
4. 가설을 세우고 연결 테스트, 애플리케이션 로그, 지표 등으로 검증한다.
5. 장애 범위와 영향에 맞춰 대응한 뒤 오류율, p95/p99 응답 시간, 처리량 및 자원 상태를 재확인한다.

### 배포 직후 502 (Nginx와 Spring Boot 가상 예시)

| 가설 | 검증 방법 |
|---|---|
| 백엔드가 시작되지 않았거나 초기화 중 | 프로세스·컨테이너 상태, 시작 로그, readiness |
| 잘못된 upstream 주소 또는 포트 | 프록시 설정과 실제 listen 주소 및 포트 비교; 백엔드에서 `ss -lntp` 등 확인 |
| 네트워크 연결 실패 | 프록시 실행 환경에서 실제 대상의 주소·포트 및 HTTP health endpoint에 대한 연결 시험 |
| 백엔드 비정상 응답·연결 종료 | 프록시 error log, 백엔드 예외·종료 로그, 응답 헤더 확인 |

Kubernetes의 일반적인 Service 기반 배포에서는 컨테이너의 `readinessProbe` 결과를 바탕으로 Pod 준비 상태가 관리된다. 준비되지 않은 Pod는 일반적인 Service 트래픽 전달 대상에서 제외된다. Running 상태와 Ready 상태는 다르며, Probe의 검사 조건이 실제 서비스 준비 여부를 반영해야 한다. Startup Probe는 초기화 시간이 긴 컨테이너에 유용하고 Liveness Probe는 재시작 판단에 쓰인다. 직접 Pod 주소로 라우팅하거나 별도 로드밸런서가 사용하는 환경에는 그 라우팅 정책도 확인한다.

### 부하 증가 시 504 (가상 예시)

`upstream timed out while reading response header from upstream`은 Nginx가 상위 서버로부터 응답 헤더를 읽다가 대기 제한을 초과했음을 의미한다. Nginx의 `proxy_read_timeout`은 전체 요청 처리 시간의 상한이 아니라 연속된 읽기 작업 사이의 제한 시간이다. 다른 프록시의 timeout 의미는 제품별로 확인한다.

| 가설 | 확인할 지표·로그 |
|---|---|
| 외부 API 지연 | API별 응답 시간, 타임아웃, trace |
| DB 쿼리·락 경합 | Slow Query Log, 실행 계획, 락 대기 |
| DB 커넥션 풀 고갈 | active, idle, pending, 획득 대기 시간 |
| 요청 처리 스레드 또는 대기열 포화 | busy thread, queue, 요청 지연 |
| 네트워크 및 연결 지연 | RTT, 패킷 손실, upstream 연결 수립 시간 |

CPU 및 메모리 사용률이 낮아도 동기 I/O 작업의 응답이나 DB 커넥션을 기다리는 스레드가 자원을 점유할 수 있다. 평균뿐 아니라 구간별 및 인스턴스별 지표, p95/p99 지연을 확인한다. 네트워크 RTT와 애플리케이션의 전체 처리 지연은 구분한다.

Nginx에서 수집 가능한 주요 변수는 `$upstream_addr`, `$upstream_status`, `$upstream_connect_time`, `$upstream_header_time`, `$upstream_response_time`이다. 재시도나 미수신 응답이 있는 경우 값의 구분과 의미를 제품 문서에서 확인한다. Spring Boot Actuator/Micrometer를 구성했다면 DataSource·HikariCP 관련 지표 등을 수집할 수 있다.

## 대응 방법 및 선택 기준

| 대응 | 기대 효과 | 주의점 |
|---|---|---|
| 준비되지 않은 대상 제외, 배포 롤백 | 배포 문제 확산 및 사용자 영향 감소 | 실제 건강 상태와 정상 용량 확인; 롤백 후 검증 |
| 쿼리 및 외부 API 처리 최적화 | 병목 해소 | 실제 지연 구간 근거 필요 |
| DB 커넥션 풀·스케일링 조정 | 용량 부족이 원인일 때 병목 완화 가능 | 하위 시스템 용량과 경합 증가 고려 |
| 요청량 제어, 타임아웃·재시도 정책 조정 | 과부하 확산과 자원 점유 감소 | 일시적 거부·짧은 타임아웃의 사용자 영향 고려 |
| 프록시 타임아웃 증가 | 정상적인 장시간 작업의 응답 성공 가능성 증가 | 근본 병목은 유지되며 대기 연결·스레드 점유가 늘어날 수 있음 |

504 응답은 백엔드 작업의 실패 또는 취소를 보장하지 않는다. 상태 변경 요청의 재시도는 멱등성 및 실행 결과 확인이 필요하고, retry budget과 전체 deadline을 고려해 재시도 폭주를 예방한다.

## 학습 검토

- 502·504를 반환한 주체와 실제 장애 원인 구분.
- 백엔드가 보낸 유효한 HTTP 500 응답과 비정상적인 upstream 응답 구분.
- 연결 실패와 실제 HTTP 요청 전달의 차이; 프록시 설정 및 백엔드 상태 모두 검증.
- Readiness Probe를 통한 배포 중 트래픽 제어, 의존성 지연·자원 포화에 따른 504 분석.
- 로그 기반 장애 가설과 검증 지표를 구체화하고, 단순 타임아웃 증가의 비용을 고려.

## 실무 적용 (가상 설계 사례)

멀티클러스터 Kubernetes AIOps의 장애 분석·복구 에이전트라면 배포 직후 5xx 발생률과 특정 upstream, Pod readiness, 시작 로그를 연계해 RCA 가설을 제시할 수 있다. 실제 복구는 권한·정책 확인 및 승인, 실행 전 상태 재검증 후 수행하고 오류율·지연·트래픽 대상 상태를 확인한다. 이는 설계 예시이며 실제 구현 또는 성과를 주장하지 않는다.

## 복습 질문

- 최초 질문: 배포 직후 일부 요청에서 502가 뜨고, 부하가 올라가면 504가 늘어납니다. 프록시와 백엔드 중 어디를 어떻게 확인하겠어요?
- `Connection refused` 로그는 어느 구간의 실패를 의미하며, 프록시 설정과 백엔드 상태 중 어떤 증거를 확인해야 하는가?
- CPU 사용률이 낮아도 504가 발생하는 원인은 무엇이며 어떤 지표로 검증하는가?
- DB 커넥션 풀 대기 요청이 증가할 때 프록시 타임아웃을 늘리는 대응의 장단점과 우선 대응은 무엇인가?

## 선행·후속 학습

- 선행: TCP 연결 수립, HTTP 상태 코드, Reverse Proxy, Kubernetes Probe, Retry Storm
- 후속: timeout/deadline 설계, HikariCP 및 요청 처리 스레드 풀, DB 락 경합, 분산 추적, overload protection·Circuit Breaker

## 참고 자료 (확인: 2026-12-31)

- [RFC 9110, 15.6 Server Error 5xx](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6)
- [Nginx HTTP Proxy Module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
- [Nginx HTTP Upstream Module](https://nginx.org/en/docs/http/ngx_http_upstream_module.html)
- [Linux connect(2)](https://man7.org/linux/man-pages/man2/connect.2.html)
- [Kubernetes Liveness, Readiness, and Startup Probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/)
- [Spring Boot Actuator Metrics](https://docs.spring.io/spring-boot/reference/actuator/metrics.html)
