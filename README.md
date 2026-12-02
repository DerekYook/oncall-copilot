# oncall-copilot

장애 원인을 찾아주는 AI 온콜 어시스턴트.

## 진행 현황

- [x] 0단계 init (`ping`)
- [x] 1단계 클러스터 + `k8s_list_pods`
- [x] 2단계 데모 앱 + `k8s_get_pod_logs`
- [ ] 3단계 Prometheus + `prom_query`
- [ ] 4단계 Loki + `loki_query`
- [ ] 5단계 알림 + `prom_alerts`
- [ ] 6단계 장애 시나리오 + `k8s_get_events`

## 설치와 실행 (Windows PowerShell)

모든 명령은 **프로젝트 폴더**에서 실행합니다. 위에서부터 순서대로, **확인 명령**의 결과가 **정상 결과**와 같으면 다음 줄로 넘어가세요.
이미 해 둔 단계도 확인 명령은 실행해 보세요. 실행 명령의 성공 여부는 확인 명령으로만 판단합니다.

| # | 할 일 | 실행 명령 | 확인 명령 | 정상 결과 |
|---|---|---|---|---|
| 1 | uv 설치 | `winget install astral-sh.uv` | `uv --version` | 버전 출력 |
| 2 | kind 설치 | `winget install Kubernetes.kind` | `kind version` | 버전 출력 |
| 3 | kubectl 설치 | `winget install Kubernetes.kubectl` | `kubectl version --client` | 버전 출력 |
| 4 | Docker Desktop 설치·실행 | `winget install Docker.DockerDesktop` 후 시작 메뉴에서 **직접 실행** | `docker ps` | 표 형태 출력 (비어 있어도 됨) |
| 5 | 클러스터 생성 | `kind create cluster --name oncall-demo` | `kind get clusters` | `oncall-demo` |
| 6 | kubectl 연결 | (5번이 성공하면 자동) | `kubectl get nodes` | `oncall-demo-control-plane   Ready` |
| 7 | 테스트용 앱 배포 | `kubectl create deployment web --image=nginx -n default` | `kubectl get deploy web -n default` | `web   1/1` |
| 8 | Python 의존성 설치 | `uv sync` | `uv run python -c "import mcp"` | 아무 출력 없음 (에러 없으면 정상) |
| 9 | kubernetes 라이브러리 추가 | `uv add kubernetes` | `Select-String kubernetes pyproject.toml` | `"kubernetes>=..."` 줄 출력 |
| 10 | MCP 서버 등록 | `claude mcp add oncall -- uv run --directory "$PWD" server.py` | `claude mcp list` | `oncall` 이 보이고 경로가 프로젝트 폴더 |
| 11 | 연결 확인 | (Claude Code 실행) | Claude에게 "ping 도구 호출해 줘" | `pong` |

나중에 3단계(Prometheus)부터 필요한 Helm은 그때 설치합니다: `winget install Helm.Helm` → 확인 `helm version`

**정상 결과가 안 나올 때**
- 1~4번에서 "인식되지 않는 명령" 에러: 설치 직후에는 PATH가 반영되지 않습니다. PowerShell을 새로 열고 확인 명령을 다시 실행하세요.
- 4번 `docker ps` 에러: Docker Desktop이 실행 중이 아닙니다. 처음 실행할 때 약관 동의·WSL2 설정·재부팅을 요구할 수 있습니다. 메모리는 6GB 이상 권장 (3단계 이후 Online Boutique + Prometheus).
- 5번에서 "already exist" 에러: 클러스터가 이미 있다는 뜻이라 정상입니다. 확인 명령으로 넘어가세요. 7번의 "already exists"도 마찬가지입니다.
- 6번에서 `localhost:8080` 접속 에러: kubectl이 kubeconfig를 못 찾는 상태입니다. `kind export kubeconfig --name oncall-demo` 실행 후 다시 확인. (`docs/devlog.md` 첫 항목 참고)
- 10번 경로가 다르면: `claude mcp remove oncall` 후 프로젝트 폴더에서 다시 등록. `"$PWD"`는 명령을 실행한 폴더로 등록됩니다.

**서버 코드를 고친 뒤**: `server.py`를 고치면 서버 프로세스를 다시 띄워야 반영됩니다. Claude Code 세션을 새로 시작하거나 `/mcp` 메뉴에서 재연결하세요.

## 진행 방식

환경을 하나 추가할 때마다, 그걸 읽는 MCP 도구도 바로 하나 붙입니다.
각 단계는 **환경 완료 기준**과 **도구 완료 기준**을 둘 다 확인한 다음 넘어가세요.
막힌 것은 전부 `docs/devlog.md`에 적습니다.

| 단계 | 환경 | 채울 파일 | 환경 완료 기준 | 붙일 도구 | 도구 완료 기준 (Claude에게 질문) |
|---|---|---|---|---|---|
| 0 | init | (완성됨) | `uv sync` 성공 | `ping` (있음) | "ping 호출해 줘" → `pong` |
| 1 | 클러스터 + nginx | `infra/kind.yaml` (완성됨) | `.\tasks.ps1 cluster` 후 노드 2개 Ready, `kubectl get pods`에 `web-...` 보임 | `k8s_list_pods` | "default 네임스페이스 Pod 보여줘" → `web-...` |
| 2 | 데모 앱 | `tasks.ps1`의 `app` | 쇼핑몰이 `localhost:8080`에서 열림 | `k8s_get_pod_logs` | "frontend 최근 로그 보여줘" |
| 3 | Prometheus + Grafana | `infra/prometheus-values.yaml`, `tasks.ps1` | Prometheus에서 `kube_pod_container_status_restarts_total` 조회됨 | `prom_query` | "boutique에서 재시작 많은 Pod은?" |
| 4 | Loki + Alloy | `infra/loki-values.yaml`, `infra/alloy-values.yaml` | Grafana Explore에서 `{namespace="boutique"}` 로그가 보임 | `loki_query` | "최근 15분 boutique 에러 로그 찾아줘" |
| 5 | 알림 | `infra/alerts.yaml` | 장애를 넣으면 1~2분 안에 Prometheus Alerts에 뜸 | `prom_alerts` | "지금 울리는 알림 있어?" |
| 6 | 장애 시나리오 | `scenarios/scenarios.yaml`, `chaos/chaos.py` | 4개 시나리오 모두 inject → revert 후 정상 복구 | `k8s_get_events`, `k8s_list_pods` 개선 | 시나리오를 넣고 "boutique에 무슨 문제가 있어?" → `expected`와 같은 원인 |

### 1단계 상세 (init 때 "지금 할 일"이었던 내용)

1단계 환경(클러스터, nginx, kubernetes 라이브러리)은 위 "설치와 실행" 표의 5~9번입니다.
11번까지 정상이면 남은 일은 **`server.py`에 `k8s_list_pods` 도구 작성** 하나입니다. 힌트는 아래 "도구 힌트" 표 첫 줄.

참고: `infra/kind.yaml`을 쓰는 `.\tasks.ps1 cluster`는 워커 노드가 하나 더 있는 클러스터를 만듭니다. 5번으로 이미 만들었다면 1단계에서는 그대로 써도 됩니다.

### 도구 힌트

| 도구 | 추가할 의존성 | 힌트 |
|---|---|---|
| `k8s_list_pods` | `uv add kubernetes` | `config.load_kube_config()` → `CoreV1Api().list_namespaced_pod(ns)`. 동기 함수라 `anyio.to_thread.run_sync`로 감싸기 |
| `k8s_get_pod_logs` | | `read_namespaced_pod_log(name, ns, tail_lines=..., previous=...)`. 줄 수 상한 꼭 두기 |
| `prom_query` | `uv add httpx` | `GET /api/v1/query?query=...` → `data.result` |
| `loki_query` | | `GET /loki/api/v1/query_range` (시간은 나노초) |
| `prom_alerts` | | `GET /api/v1/alerts` |
| `k8s_get_events` | | `list_namespaced_event(ns, field_selector="type=Warning")`, 최신순 정렬 |
| `k8s_list_pods` 개선 | | `state.waiting.reason`, `last_state.terminated.reason` 표시 (OOMKilled, CrashLoopBackOff) |

공통 규칙:
- 예상 가능한 실패는 `ToolError`로 던지기. 다른 예외는 모델에게 "Error executing tool"로만 보입니다.
- `print()` 금지. stdout은 Claude와의 통신에 쓰여서, 출력하면 연결이 깨집니다. 디버깅은 stderr로.
- 도구 docstring은 Claude가 읽는 설명서입니다. "언제 쓰는 도구인지"를 적어 주세요.

### 자주 쓰는 명령

```powershell
.\tasks.ps1 cluster          # 클러스터 생성 (나머지 작업은 직접 채우기)
uv run chaos/chaos.py list   # 장애 시나리오 목록
```

## 블로그 소재가 될 만한 지점

- 1단계: AI가 내 클러스터를 처음 읽은 날 (MCP 도구가 동작하는 원리)
- 3단계: 컨트롤 플레인 수집을 끄지 않고 설치하면 어떤 알림이 뜨는가, 왜 kind에서는 수집이 안 되는가
- 4단계: `loki-values.yaml`을 비운 채로 설치하면 어떤 에러가 나는가
- 6단계: `badconfig-frontend`는 Pod이 전부 정상인데 어떻게 알아챌 수 있는가
- 6단계: chaos 스크립트에 context 확인을 왜 넣었는가
- 6단계: Claude가 원인을 맞힌 시나리오와 틀린 시나리오, 틀린 이유

## 변경 이력

새 항목은 위에 추가합니다. 내가 직접 한 작업은 `docs/devlog.md`, 프로젝트 구조나 계획이 바뀐 것은 여기에 적습니다.

### 2026-12-01 설치 절차를 "실행 → 확인" 표로 정리
- "설치와 실행" 섹션을 11단계 표로 변경: 단계마다 실행 명령, 확인 명령, 정상 결과
- 정상 결과가 안 나올 때 대처법 추가 (PATH 반영, Docker 미실행, already exists, localhost:8080, MCP 등록 경로)
- "MCP 서버 연결" 섹션 내용은 표의 10~11번과 "서버 코드를 고친 뒤" 안내로 옮김
- "1단계 상세"의 명령어는 표의 5~9번으로 옮기고, 남은 일(`k8s_list_pods` 작성)만 남김
- Helm 설치는 3단계에서 필요해질 때 하도록 분리

### 2026-12-01 README 복구 및 변경 이력 추가
- 이전 README 교체 때 지워졌던 내용 복구: Windows 설치 명령, `ping`으로 연결 확인하는 방법, 1단계 nginx 배포 절차
- "진행 현황" 체크리스트와 이 "변경 이력" 섹션 추가

### 2026-12-01 진행 방식 변경: 환경과 도구를 단계마다 같이 붙이기
- 이전 계획: 1~2주 차에 환경 전체 구축 → 3~4주 차에 MCP 도구 구현
- 변경 이유: 단계마다 Claude가 결과를 읽는 것을 바로 확인할 수 있고, 블로그 글도 한 편씩 완결됨
- 단계표에 "붙일 도구", "도구 완료 기준" 칸 추가, 도구 힌트 표 추가
- init의 `ping`은 유지 (도구가 응답하지 않을 때 연결 문제인지 코드 문제인지 가르는 용도)

### 2026-12-01 1~2주 차 환경 뼈대 추가
- 추가: `infra/` (kind, Prometheus, Loki, Alloy, 알림 규칙), `scenarios/scenarios.yaml`, `chaos/chaos.py`, `tasks.ps1`, `docs/devlog.md`
- 정답은 비우고 TODO와 힌트만 넣음. 예시로 채운 것은 kind 설정, 알림 규칙 1개, OOM 시나리오 1개, chaos CLI의 목록 출력
- 의존성 추가: `pyyaml` (chaos CLI용)

### 2026-11-26 init
- `server.py`: `ping` 도구 하나 있는 MCP 서버 (MCP Python SDK 2.x, `MCPServer`)
- `pyproject.toml`: 의존성은 `mcp` 하나