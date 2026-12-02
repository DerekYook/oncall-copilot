import json
from datetime import datetime, timezone
from mcp.server.mcpserver import MCPServer
from kubernetes import client, config
import anyio
from mcp.server.mcpserver.exceptions import ToolError
from urllib3.exceptions import MaxRetryError

mcp = MCPServer("oncall-copilot")
MAX_TAIL_LINES = 500
MAX_LOG_BYTES = 32_000

# kubeconfig 호출 함수 추가
def _core_v1() -> client.CoreV1Api:
    """kubeconfig를 읽어 CoreV1Api 클라이언트를 만든다."""
    try:
        # kubectl의 kube config를 찾는다.
        config.load_kube_config()
    except config.ConfigException as e:
        raise ToolError(
            "kubeconfig 를 찾지 못했습니다."
            " `kind export kubeconfig --name oncall-demo` 실행 후 다시 시도하세요."
        ) from e
    # API 묶음을 Return
    return client.CoreV1Api()


# 동기 함수
def _pod_summary(pod) -> dict:
    """V1Pod 하나를 Claude가 읽기 좋은 요약 dict로 바꾼다."""
    statuses = pod.status.container_statuses or []  # Pending이면 None
    ready = sum(1 for s in statuses if s.ready)  # ready값인 것을 미리 계산
    restarts = sum(s.restart_count for s in statuses)  # restart 횟수를 미리 계산
    age = datetime.now(timezone.utc) - pod.metadata.creation_timestamp  # utc기준으로 시간차를 구함

    return {
        "name": pod.metadata.name,
        "phase": pod.status.phase,
        "ready": f"{ready}/{len(statuses)}",
        "restarts": restarts,
        "node": pod.spec.node_name,
        "age_seconds": int(age.total_seconds()),
    }


# ns내의 pod목록 조회
def _list_pods(namespace: str) -> list[dict]:
    """(동기) 네임스페이스의 Pod목록을 조회한다."""
    api = _core_v1()
    pods = api.list_namespaced_pod(namespace)

    if not pods.items:
        api.read_namespace(namespace)

    return [_pod_summary(p) for p in pods.items]


# 비동기 pod list호출 함수
@mcp.tool()
async def k8s_list_pods(namespace: str = "default") -> list[dict]:
    # mcp연결에서 프롬포트(지시보다는 설명에 가까움)로 사용되는 자리
    """Kubernetes 네임스페이스의 Pod 목록과 상태를 조회한다.

    Pod이 떠 있는지, Ready인지, 재시작이 반복되는지 볼 때 사용한다.
    장애 조사를 시작할 때 가장 먼저 호출하는 도구.

    Args:
        namespace: 조회할 네임스페이스. 기본값 "default".
    """
    try:
        return await anyio.to_thread.run_sync(_list_pods, namespace)
    except client.ApiException as e:
        if e.status == 404:
            raise ToolError(f"네임스페이스 `{namespace}`가 없습니다.") from e
        if e.status == 403:
            raise ToolError(f"`{namespace}` Pod 조회 권한이 없습니다.") from e
        raise ToolError(f"Kubernetes API 오류 {e.status}: {e.reason}") from e
    except MaxRetryError as e:
        raise ToolError(
            "Kubernetes API 서버에 연결할 수 없습니다."
            " Docker Desktop과 kind 클러스터가 켜져 있는지 확인하세요."
        ) from e


def _get_pod_log(pod: str, namespace: str = "boutique", tail_lines: int = 100, previous: bool = False) -> str:
    tl = max(1,min(tail_lines, MAX_TAIL_LINES))
    pod_log = _core_v1().read_namespaced_pod_log(name=pod, namespace=namespace, tail_lines=tl, previous=previous, limit_bytes=MAX_LOG_BYTES)
    return pod_log


@mcp.tool()
async def k8s_get_pod_logs(pod: str, namespace: str = "boutique", tail_lines: int = 100, previous: bool = False) -> str:
    # claude에게 전달하는 설명문 이기 때문에 구체적으로 작성해야 한다.
    """Kubernetes 네임스페이스의 Pod의 로그를 조회한다.

    Pod이 에러를 내거나 재시작될 때 원인을 찾기 위해 호출한다.

    pod에는 정확한 Pod 이름(예: frontend-7d9c8b6f5-abcde)이 필요하다.
    이름을 모르면 먼저 k8s_list_pods로 찾는다.
    재시작이 반복되는 Pod은 previous=True로 직전 컨테이너 로그를 본다.

    Args:
        pod: 조회할 Pod의 전체 이름.
        namespace: 조회할 네임스페이스. 기본값 "boutique".
        tail_lines: 로그의 마지막 줄 수. 기본값 100.
        previous: 재시작 직전 컨테이너의 로그. 기본값 false."""
    try:
        logs = await anyio.to_thread.run_sync(_get_pod_log, pod, namespace, tail_lines, previous)
    except client.ApiException as e:
        if e.status == 404:
            raise ToolError(f"Pod {pod}가 없습니다. k8s_list_pods로 이름을 확인하세요.") from e
        if e.status == 400:
            reason = json.loads(e.body).get("message", e.reason)
            raise ToolError(f"로그를 가져올 수 없습니다. : `{reason}`") from e
        raise ToolError(f"Kubernetes API 오류 {e.status}: {e.reason}") from e

    except MaxRetryError as e:
        raise ToolError(
            "Kubernetes API 서버에 연결할 수 없습니다."
            " Docker Desktop과 kind 클러스터가 켜져 있는지 확인하세요."
        ) from e

    if not logs:
        return "최근 로그가 없습니다."

    return logs



@mcp.tool()
async def ping() -> str:
    """Health check."""
    return "pong"


if __name__ == "__main__":
    mcp.run()  # stdio
